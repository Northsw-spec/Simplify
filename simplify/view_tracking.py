"""View-aligned single physical quad for experimental ORBIT proxies.

The tracked quaternion is the actual viewport orientation, including roll.
Unlike a fixed world-up TRACK_TO it has no polar singularity, and unlike a
scene-camera constraint it can follow free (non-camera) viewport orbit.

Viewport updates use Blender RNA notifications with a 60 Hz timer fallback.
Neither mechanism is a GPU per-view billboard or proof of zero-latency redraw.
Multi-viewport simultaneous alignment is not solved; do not claim absolute
P0 acceptance on this basis alone.
"""
import bpy
from bpy.app.handlers import persistent

_INTERVAL = 1.0 / 60.0
_rendering = False
_MSGBUS_OWNER = object()  # Tracks precisely this add-on's RNA subscriptions.


def _proxies(scene):
    return [obj for obj in scene.objects
            if obj.type == 'MESH'
            and obj.get('simplify_projection_method') in {'ORBIT','ORBIT_XYZ'}
            and obj.get('simplify_kind') == 'SINGLE_ORBIT_POC']


def _align(scene, rotation):
    if rotation is None:
        return
    for proxy in _proxies(scene):
        if proxy.constraints.get('Simplify: face bake camera') is not None:
            # Do not silently fight an obsolete camera-only constraint.
            continue
        proxy.rotation_mode = 'QUATERNION'
        if proxy.rotation_quaternion.rotation_difference(rotation).angle > 1e-7:
            proxy.rotation_quaternion = rotation.copy()


def _view_rotation(scene):
    # Background rendering must use the actual render camera, not an arbitrary
    # area left in a saved file.
    if bpy.app.background:
        return scene.camera.matrix_world.to_quaternion() if scene.camera else None
    ctx = bpy.context
    windows = list(getattr(ctx.window_manager, 'windows', ()))
    # Prefer the currently active window/area when available.
    area = getattr(ctx, 'area', None)
    if area is not None and area.type == 'VIEW_3D':
        candidates = [area]
    else:
        candidates = []
    for window in windows:
        if window.screen is not None:
            candidates.extend(a for a in window.screen.areas if a.type == 'VIEW_3D')
    for candidate in candidates:
        try:
            space = candidate.spaces.active
            region = space.region_3d
            if region is None:
                continue
            if region.view_perspective == 'CAMERA':
                if scene.camera is not None:
                    return scene.camera.matrix_world.to_quaternion()
                continue
            return region.view_rotation.copy()
        except (AttributeError, ReferenceError):
            continue
    return scene.camera.matrix_world.to_quaternion() if scene.camera else None


def _viewport_tick():
    if _rendering:
        return _INTERVAL
    try:
        scene = bpy.context.scene
        if scene is None or not _proxies(scene):
            return None
        _align(scene, _view_rotation(scene))
        return _INTERVAL
    except (AttributeError, ReferenceError, RuntimeError):
        return _INTERVAL


def ensure_view_tracking():
    if not bpy.app.timers.is_registered(_viewport_tick):
        bpy.app.timers.register(_viewport_tick, first_interval=_INTERVAL)


def _on_view_rna_change():
    """Update immediately on a View3D rotation change, not only after timer.

    Blender's msgbus does not guarantee callbacks for every modal navigation
    update on every platform; the timer remains a fallback. It also cannot
    independently orient one mesh for simultaneous different viewports.
    """
    if _rendering or bpy.app.background:
        return
    try:
        scene = bpy.context.scene
        if scene is None or not _proxies(scene):
            return
        _align(scene, _view_rotation(scene))
        # Request redraw of affected viewport areas after alignment.
        manager = bpy.context.window_manager
        for window in list(getattr(manager, 'windows', ())):
            if window.screen is None:
                continue
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    except (AttributeError, ReferenceError, RuntimeError):
        return


def _subscribe_view_changes():
    """Subscribe on register and again after file loading (never duplicate)."""
    if bpy.app.background:
        return
    bpy.msgbus.clear_by_owner(_MSGBUS_OWNER)
    for prop in ('view_rotation', 'view_perspective'):
        bpy.msgbus.subscribe_rna(
            key=(bpy.types.RegionView3D, prop),
            owner=_MSGBUS_OWNER,
            args=(),
            notify=_on_view_rna_change,
        )


@persistent
def _on_render_pre(scene):
    global _rendering
    _rendering = True
    if scene.camera:
        _align(scene, scene.camera.matrix_world.to_quaternion())


@persistent
def _on_render_end(scene):
    global _rendering
    _rendering = False
    if _proxies(scene):
        ensure_view_tracking()


@persistent
def _on_frame_change(scene, depsgraph=None):
    if _rendering and scene.camera:
        _align(scene, scene.camera.matrix_world.to_quaternion())


@persistent
def _on_load(_dummy):
    try:
        _subscribe_view_changes()
        if any(obj.get('simplify_projection_method') in {'ORBIT','ORBIT_XYZ'}
               for obj in bpy.data.objects):
            ensure_view_tracking()
    except (AttributeError, ReferenceError):
        pass


_HANDLERS = (
    (bpy.app.handlers.render_pre, _on_render_pre),
    (bpy.app.handlers.render_complete, _on_render_end),
    (bpy.app.handlers.render_cancel, _on_render_end),
    (bpy.app.handlers.frame_change_post, _on_frame_change),
    (bpy.app.handlers.load_post, _on_load),
)


def register():
    for handler_list, callback in _HANDLERS:
        if callback not in handler_list:
            handler_list.append(callback)
    _on_load(None)


def unregister():
    bpy.msgbus.clear_by_owner(_MSGBUS_OWNER)
    if bpy.app.timers.is_registered(_viewport_tick):
        bpy.app.timers.unregister(_viewport_tick)
    for handler_list, callback in _HANDLERS:
        if callback in handler_list:
            handler_list.remove(callback)
