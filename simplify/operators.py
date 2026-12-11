"""User actions, undo safety and reversible source/proxy lifecycle."""

import json
import traceback

import bpy

from .atlas import make_atlas
from .depth import capture_depths
from .thin_preflight import analyze_source_depths
from .depth_math import can_use_box_projection
from .quality import resolve_depth_steps, validate_refinement_steps
from .capture import capture_sources
from .geometry import make_material, make_proxy
from .volumetric import make_volumetric_proxy
from .orbit import capture_orbit_sources, VIEWS_PER_SOURCE
from .layout import atlas_grid
from .baked_correspondence import bake_orbit_position_sources
from .identity import match_source, unique_source_id, SOURCE_UID

MAX_SOURCES = 8


def _get_sources(proxy):
    if 'simplify_sources_json' in proxy:
        try:
            return list(json.loads(proxy['simplify_sources_json']))
        except (ValueError, TypeError):
            return []
    source = proxy.get('simplify_source')
    return [source] if source else []


def _get_source_uids(proxy):
    if 'simplify_source_uids_json' in proxy:
        try:
            return list(json.loads(proxy['simplify_source_uids_json']))
        except (ValueError, TypeError):
            return []
    return [proxy.get('simplify_source_uid')] if proxy.get('simplify_source_uid') else []


def _resolve_sources(proxy):
    names = _get_sources(proxy)
    uids = _get_source_uids(proxy)
    if not uids:
        uids = [None] * len(names)
    if len(uids) != len(names):
        return None  # Corrupt source metadata: do not remove the proxy.
    resolved = []
    for uid, name in zip(uids, names):
        source = match_source(uid, name, bpy.data.objects)
        if source is None:
            return None
        resolved.append(source)
    return resolved


def _restore_source(source):
    source.hide_render = bool(source.get('simplify_prior_hide_render', False))
    source.hide_set(bool(source.get('simplify_prior_hide_viewport', False)))
    for key in ('simplify_prior_hide_render', 'simplify_prior_hide_viewport',
                'simplify_proxy'):
        if key in source:
            del source[key]


def _remove_proxy(proxy):
    """Remove an owned proxy, its unique anchor and orphaned mesh/material.

    Shared packed atlas images are deliberately kept if referenced anywhere.
    Other objects, including original user meshes, are never removed here.
    """
    anchor_name = proxy.get('simplify_anchor')
    owned_atlases = []
    for material in proxy.data.materials if proxy.type == 'MESH' else []:
        if material is not None and material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image is not None:
                    if node.image.get('simplify_owned_atlas'):
                        owned_atlases.append(node.image)
    mesh = proxy.data if proxy.type == 'MESH' else None
    mat = proxy.active_material if mesh is not None else None
    bpy.data.objects.remove(proxy, do_unlink=True)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    if mat is not None and mat.users == 0 and mat.get('simplify_mode'):
        bpy.data.materials.remove(mat)
    if anchor_name:
        anchor = bpy.data.objects.get(anchor_name)
        if anchor is not None and anchor.get('simplify_owned_anchor'):
            bpy.data.objects.remove(anchor, do_unlink=True)
    for image in set(owned_atlases):
        if image.users == 0:
            bpy.data.images.remove(image)


class SIMPLIFY_OT_generate(bpy.types.Operator):
    """Capture selected meshes from six sides and build atlas-backed cards"""

    bl_idname = 'simplify.generate'
    bl_label = 'Generate Impostors'
    bl_description = 'Six-view Eevee capture; selected experimental impostor material'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and any(
            obj.type == 'MESH' and not obj.get('simplify_kind')
            for obj in context.selected_objects)

    def execute(self, context):
        sources = [obj for obj in context.selected_objects
                   if obj.type == 'MESH' and not obj.get('simplify_kind')]
        if not sources or len(sources) > MAX_SOURCES:
            self.report({'ERROR'}, "Select between 1 and %d mesh objects" % MAX_SOURCES)
            return {'CANCELLED'}
        if any('simplify_proxy' in obj for obj in sources):
            self.report({'ERROR'}, 'One or more selected objects already has an impostor')
            return {'CANCELLED'}
        if any(obj.hide_render for obj in sources):
            self.report({'ERROR'}, 'Unhide source objects for rendering before generating')
            return {'CANCELLED'}
        settings = context.scene.simplify_settings
        single = settings.geometry_mode in {
            'SINGLE','VIRTUAL3','ORBIT','ORBIT_XYZ',
            'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}
        virtual3 = settings.geometry_mode == 'VIRTUAL3'
        orbit = settings.geometry_mode in {
            'ORBIT', 'ORBIT_XYZ','ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}
        xyz_orbit = settings.geometry_mode in {'ORBIT_XYZ','ORBIT_XYZ_ENVELOPE'}
        if single and context.scene.camera is None:
            self.report({'ERROR'}, 'Single plane requires an active scene camera')
            return {'CANCELLED'}
        resolution = int(settings.tile_resolution)
        if orbit:
            if xyz_orbit and resolution > 128:
                self.report({'ERROR'}, 'XYZ orbit supports at most 128 px tiles; select 32/64/128')
                return {'CANCELLED'}
            if len(sources) != 1:
                self.report({'ERROR'}, 'Research orbit mode currently supports one source at a time')
                return {'CANCELLED'}
            if context.scene.camera.data.type not in {'PERSP', 'ORTHO'}:
                self.report({'ERROR'}, 'Orbit mode requires a perspective or orthographic camera')
                return {'CANCELLED'}
            try:
                atlas_grid(VIEWS_PER_SOURCE, resolution)
            except ValueError as exc:
                self.report({'ERROR'}, 'Orbit atlas too large: %s; choose 128 or 256 px' % exc)
                return {'CANCELLED'}
        try:
            depth_steps = resolve_depth_steps(settings.depth_quality, settings.depth_steps)
            depth_refine_steps = validate_refinement_steps(settings.depth_refine_steps)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        image = None
        depth_image = None
        projection_methods = []
        depth_layer_count = 0
        preflight = []
        material = None
        proxies = []
        try:
            tiles, frames = (capture_orbit_sources if orbit else capture_sources)(
                context, sources, resolution, settings.render_samples)
            image = make_atlas(tiles, resolution)
            if xyz_orbit:
                position_tiles = bake_orbit_position_sources(
                    context, sources, frames, resolution)
                depth_image = make_atlas(position_tiles, resolution,
                                         data=True, position=True)
            if single and orbit:
                projection_methods = [settings.geometry_mode] * len(sources)
            elif single and virtual3:
                # The minimal shader uses only the beauty atlas, not depth or
                # heavyweight preflight. Existing depth modes remain opt-in.
                projection_methods = ['VIRTUAL3'] * len(sources)
            elif single:
                depth_layer_count = 2 if (settings.capture_secondary_depth or
                                          settings.use_layered_visibility) else 1
                depth_tiles = capture_depths(sources, frames, resolution,
                                             layers=depth_layer_count)
                projection_methods = [
                    'RAYBOX' if can_use_box_projection(depth_tiles[i*6:(i+1)*6])
                    else 'DEPTH_MARCH' for i in range(len(sources))]
                # Pure CPU preflight on depth tiles already captured. No extra
                # rays, shader nodes or runtime texture reads. It is an image-
                # space aliasing RISK warning, never a proof of visual quality.
                if settings.warn_thin_features or settings.abort_on_thin_risk:
                    preflight = [analyze_source_depths(
                        depth_tiles[i*6:(i+1)*6], resolution)
                        for i in range(len(sources))]
                    at_risk = [sources[i].name for i, report in enumerate(preflight)
                               if report['risk']]
                    if at_risk and settings.abort_on_thin_risk:
                        # Controlled cancellation, not an operator error: do
                        # not hide user meshes or leave owned atlas assets.
                        if image is not None:
                            bpy.data.images.remove(image)
                            image = None
                        self.report({'WARNING'},
                                    'Thin-detail risk: originals preserved; skipped impostors for '
                                    + ', '.join(at_risk[:3]))
                        return {'CANCELLED'}
                    if at_risk and settings.warn_thin_features:
                        self.report({'WARNING'},
                                    'Potential thin-detail loss (1-2 texel runs): '
                                    + ', '.join(at_risk[:3]) + '; inspect renders')
                if 'DEPTH_MARCH' in projection_methods:
                    depth_image = make_atlas(depth_tiles, resolution, data=True)
                    depth_image['simplify_depth_layers'] = depth_layer_count
            if not single:
                material = make_material(image)
            for index, source in enumerate(sources):
                if single:
                    proxy = make_volumetric_proxy(source, frames[index], image, depth_image,
                                                  index, len(sources), resolution,
                                                  context.scene.camera,
                                                  projection_methods[index],
                                                  depth_steps, depth_refine_steps, settings.multiview_steps,
                                                  settings.use_layered_visibility,
                                                  p0_angular_kernel=(
                                                      settings.p0_angular_kernel
                                                      if projection_methods[index]=='ORBIT_ENVELOPE'
                                                      else 'C1'),
                                                  p0_shell_face_policy=(
                                                      settings.p0_shell_face_policy
                                                      if projection_methods[index] in {
                                                          'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}
                                                      else 'LEGACY_SWITCH'))
                else:
                    proxy = make_proxy(source, frames[index], material,
                                       index, len(sources), resolution)
                if single:
                    # Data-only secondary layer; no additional shader lookups.
                    proxy['simplify_depth_layers'] = depth_layer_count if projection_methods[index] == 'DEPTH_MARCH' else 0
                    if preflight:
                        report = preflight[index]
                        proxy['simplify_thin_detail_risk'] = bool(report['risk'])
                        proxy['simplify_thin_detail_ratio'] = float(report['max_suspect_thin_ratio'])
                        proxy['simplify_thin_detail_faces_json'] = json.dumps(report['suspect_faces'])
                proxies.append(proxy)
            reserved_ids = set()
            for source, proxy in zip(sources, proxies):
                uid = unique_source_id(source, bpy.data.objects)
                # Handle two copied sources selected in one operation.
                while uid in reserved_ids:
                    import uuid
                    uid = uuid.uuid4().hex
                reserved_ids.add(uid)
                source[SOURCE_UID] = uid
                proxy['simplify_source_uid'] = uid
                source['simplify_prior_hide_render'] = bool(source.hide_render)
                source['simplify_prior_hide_viewport'] = bool(source.hide_get())
                source['simplify_proxy'] = proxy.name
                source.hide_render = True
                source.hide_set(True)
                source.select_set(False)
            for proxy in proxies:
                proxy.select_set(True)
            context.view_layer.objects.active = proxies[0]
            self.report({'INFO'}, 'Generated %d proxies / %d atlas tiles' %
                        (len(proxies), len(tiles)))
            return {'FINISHED'}
        except Exception as exc:
            print('Simplify capture failed:', traceback.format_exc())
            for proxy in proxies:
                if proxy.name in bpy.data.objects:
                    _remove_proxy(proxy)
            if material is not None and material.name in bpy.data.materials:
                bpy.data.materials.remove(material)
            if depth_image is not None and depth_image.name in bpy.data.images:
                bpy.data.images.remove(depth_image)
            if image is not None and image.name in bpy.data.images:
                bpy.data.images.remove(image)
            for source in sources:
                if 'simplify_prior_hide_render' in source:
                    _restore_source(source)
            self.report({'ERROR'}, 'Simplify failed: %s' % str(exc)[:180])
            return {'CANCELLED'}


class SIMPLIFY_OT_restore(bpy.types.Operator):
    """Restore original mesh visibility and remove selected impostors"""

    bl_idname = 'simplify.restore'
    bl_label = 'Restore Original Meshes'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and any(
            bool(obj.get('simplify_kind')) for obj in context.selected_objects)

    def execute(self, context):
        proxies = [obj for obj in context.selected_objects if obj.get('simplify_kind')]
        restored = []
        unresolved = 0
        for proxy in proxies:
            originals = _resolve_sources(proxy)
            if originals is None:
                unresolved += 1
                continue  # Fail closed: proxy remains for manual inspection.
            for source in originals:
                _restore_source(source)
                restored.append(source)
            _remove_proxy(proxy)
        for obj in restored:
            obj.select_set(True)
        if restored:
            context.view_layer.objects.active = restored[0]
        if unresolved:
            self.report({'WARNING'}, '%d impostor(s) kept: unresolved source ID(s)' % unresolved)
        else:
            self.report({'INFO'}, 'Restored %d source objects' % len(restored))
        return {'FINISHED'} if restored else {'CANCELLED'}


class SIMPLIFY_OT_join(bpy.types.Operator):
    """Combine selected same-atlas impostors into one mesh"""

    bl_idname = 'simplify.join'
    bl_label = 'Join Impostors'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and len([
            o for o in context.selected_objects if o.get('simplify_kind')]) >= 2

    def execute(self, context):
        proxies = list(context.selected_objects)
        if len(proxies) < 2 or any(not obj.get('simplify_kind') for obj in proxies):
            self.report({'ERROR'}, 'Select only Simplify impostors to join')
            return {'CANCELLED'}
        if any(obj.get('simplify_kind') != 'TRIPLANAR_PROTOTYPE' for obj in proxies):
            self.report({'ERROR'}, 'Joining single-plane proxies requires per-object coordinate support (not implemented)')
            return {'CANCELLED'}
        if any(len(obj.data.materials) != 1 for obj in proxies):
            self.report({'ERROR'}, 'All proxies must use a single material')
            return {'CANCELLED'}
        material = proxies[0].data.materials[0]
        if any(obj.data.materials[0] != material for obj in proxies):
            self.report({'ERROR'}, 'Join requires a shared atlas from the same batch')
            return {'CANCELLED'}
        sources = []
        source_uids = []
        for proxy in proxies:
            originals = _resolve_sources(proxy)
            if originals is None:
                self.report({'ERROR'}, 'Unresolved or ambiguous source ID; cannot join')
                return {'CANCELLED'}
            sources.extend(obj.name for obj in originals)
            source_uids.extend(obj.get(SOURCE_UID, '') for obj in originals)
        # bpy.ops.object.join can leave zero-user source meshes behind.
        # Their material slots keep a shared atlas alive after restore.
        original_proxy_meshes = [obj.data for obj in proxies]
        context.view_layer.objects.active = proxies[0]
        try:
            bpy.ops.object.join()
        except RuntimeError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        joined = context.view_layer.objects.active
        for old_mesh in original_proxy_meshes:
            if old_mesh != joined.data and old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
        joined['simplify_sources_json'] = json.dumps(sources)
        joined['simplify_source_uids_json'] = json.dumps(source_uids)
        for name in sources:
            source = bpy.data.objects.get(name)
            if source is not None:
                source['simplify_proxy'] = joined.name
        self.report({'INFO'}, 'Joined %d impostors into one mesh' % len(sources))
        return {'FINISHED'}
