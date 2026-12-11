"""Multi-view single-card orbit impostor, Bforartists 3.5.1 ONLY.

This is a deliberately different opt-in algorithm from Murphy's six-view
virtual planes: capture 36 azimuths x 9 elevation bands including both POLES.
Use continuous angular weights AND per-view UV orientation reprojection.
The result uses one physical billboard and ONE color atlas. Camera-facing
viewport alignment is handled separately by view_tracking.py.
Surface correspondence, parallax, baked lighting and arbitrary camera
distances remain unverified limitations. This is NOT a proven snap-free P0.
"""

from array import array
import math
import os
import tempfile

import bpy
from mathutils import Matrix, Vector

from .capture import object_frame, temporary_render_scene
from .layout import atlas_grid
from .shader_math import MathGraph
from .orbit_confidence_math import XYZ_ERROR_FADE_PIXELS, XYZ_EDGE_FEATHER_PIXELS

AZIMUTH_COUNT = 36
ELEVATION_COUNT = 9
VIEWS_PER_SOURCE = AZIMUTH_COUNT * ELEVATION_COUNT


def orbit_basis(source_rotation, azimuth_index, elevation_index):
    # Azimuth is undefined at a pole: all 36 captures describe the SAME
    # viewpoint, but distinct camera rolls would create direction-dependent
    # images at exactly +/-90 degrees. Force one canonical roll per pole.
    if elevation_index in (0, ELEVATION_COUNT - 1):
        azimuth_index = 0
    az = 2.0 * math.pi * azimuth_index / AZIMUTH_COUNT
    # Include the exact north/south poles. The previous +/-80 degree
    # captures could produce path-dependent, discontinuous images at +/-90.
    el = -math.pi / 2.0 + math.pi * elevation_index / (ELEVATION_COUNT - 1)
    outward_local = Vector((math.cos(el) * math.cos(az),
                            math.cos(el) * math.sin(az), math.sin(el)))
    right_local = Vector((-math.sin(az), math.cos(az), 0.0))
    up_local = outward_local.cross(right_local)
    return (source_rotation @ right_local,
            source_rotation @ up_local,
            source_rotation @ outward_local)


def capture_orbit_sources(context, sources, resolution, samples):
    """Produce packed orbit tiles, source-major then elevation-major then azimuth."""
    images = []
    frames = []
    with tempfile.TemporaryDirectory(prefix='simplify_orbit_') as workdir:
        with temporary_render_scene(context.scene, resolution, samples) as (scene, camera):
            for src_idx, source in enumerate(sources):
                center, side, rotation = object_frame(source)
                original_camera = context.scene.camera
                if original_camera is None or original_camera.data.type not in {'PERSP', 'ORTHO'}:
                    raise ValueError('Orbit mode requires an active perspective/orthographic camera')
                source_camera = original_camera.data
                if source_camera.type == 'PERSP':
                    if abs(source_camera.shift_x) > 1e-8 or abs(source_camera.shift_y) > 1e-8:
                        raise ValueError('Orbit perspective capture does not support lens shift')
                    distance = (original_camera.matrix_world.translation - center).length
                    if distance <= .001:
                        raise ValueError('Orbit camera must be outside source center')
                    camera.data.type = 'PERSP'
                    camera.data.lens = source_camera.lens
                    camera.data.sensor_fit = source_camera.sensor_fit
                    camera.data.sensor_width = source_camera.sensor_width
                    camera.data.sensor_height = source_camera.sensor_height
                    # At camera range, this is the WORLD width of a full
                    # perspective frame. The card must reproduce exactly
                    # this projected width, not the AABB's ortho width.
                    capture_span = 2.0 * distance * math.tan(source_camera.angle_x * .5)
                else:
                    camera.data.type = 'ORTHO'
                    distance = max(side * 3.0,
                                   (original_camera.matrix_world.translation-center).length)
                    capture_span = source_camera.ortho_scale
                if capture_span <= 0.0:
                    raise ValueError('Invalid orbit capture span')
                frames.append((center, capture_span, rotation))
                scene.collection.objects.link(source)
                try:
                    if camera.data.type == 'ORTHO':
                        camera.data.ortho_scale = capture_span
                    camera.data.clip_start = max(.0001, min(side * .001, distance * .001))
                    camera.data.clip_end = max(100.0, distance + side * 20.0)
                    for elevation in range(ELEVATION_COUNT):
                        for azimuth in range(AZIMUTH_COUNT):
                            if elevation in (0, ELEVATION_COUNT - 1) and azimuth:
                                # Keep the fixed 36x9 atlas schema compatible
                                # while avoiding 70 redundant EEVEE renders.
                                # Each pole uses ONE capture orientation.
                                images.append(images[-1])
                                continue
                            right, up, outward = orbit_basis(rotation, azimuth, elevation)
                            camera.location = center + outward * distance
                            camera.rotation_euler = Matrix(
                                (right, up, outward)).transposed().to_quaternion().to_euler()
                            path = os.path.join(workdir,
                                '%03d_%02d_%02d.png' % (src_idx, elevation, azimuth))
                            scene.render.filepath = path
                            bpy.ops.render.render(scene=scene.name, write_still=True)
                            if not os.path.isfile(path):
                                raise RuntimeError('Orbit capture missing frame '+path)
                            image = bpy.data.images.load(path, check_existing=False)
                            try:
                                if tuple(image.size) != (resolution, resolution):
                                    raise RuntimeError('Orbit capture frame size mismatch')
                                pixels = array('f', [0.0]) * (resolution * resolution * 4)
                                image.pixels.foreach_get(pixels)
                                images.append(pixels)
                            finally:
                                bpy.data.images.remove(image)
                finally:
                    scene.collection.objects.unlink(source)
    return images, frames


def make_orbit_material(image, center, source_rotation,
                        source_index, source_count, resolution, capture_span,
                        position_image=None, camera_distance=None,
                        capture_perspective=True, static_envelope=False,
                        envelope_half_extent=None,
                        angular_kernel='C1', shell_face_policy='LEGACY_SWITCH',
                        capture_camera_clip_start=.1):
    """Interpolate four closest spherical capture tiles using ONE atlas.

    Adjacent captures are 10 degrees apart in azimuth and 22.5 in
    elevation, including exact pole images. Each candidate gets a separate
    UV reprojection into its capture camera's RIGHT and UP directions:
    this avoids reusing an unrotated 2D tile when the current viewer rotates.
    Continuous weights do not prove view-dependent geometry correctness;
    foreground edges may ghost and alpha can widen silhouettes.
    """
    if shell_face_policy not in {'LEGACY_SWITCH','BACKFACE_ONLY','SOFT_SWITCH'}:
        raise ValueError('Unknown static shell face policy')
    if shell_face_policy in {'BACKFACE_ONLY','SOFT_SWITCH'} and not static_envelope:
        raise ValueError('Backface-only policy requires a static shell')
    if not math.isfinite(capture_camera_clip_start) or capture_camera_clip_start <= 0.:
        raise ValueError('Camera near clipping distance must be positive')
    # A two-face transfer cannot rely on its near/front contributor until
    # that physical face is outside the camera clip_start. The previous
    # SOFT_SWITCH blended directly at the shell surface, and real EEVEE
    # dropped alpha at camera x=2.8 because the front was near-clipped.
    # Margin is conservative for the active SCENE camera only; an
    # independently configured free VIEW_3D clip_start still needs QA.
    soft_clip_guard=max(.15,1.5*capture_camera_clip_start)
    soft_transfer_start=(
        envelope_half_extent + soft_clip_guard
        if static_envelope and shell_face_policy=='SOFT_SWITCH' else 0.)
    if angular_kernel not in {'C1', 'BSPLINE_AZ'}:
        raise ValueError('Unknown orbit angular kernel')
    if angular_kernel == 'BSPLINE_AZ' and (not static_envelope or
                                            position_image is not None):
        raise ValueError('Spline P0 research requires a static color shell')
    if not math.isfinite(capture_span) or capture_span <= 0.0:
        raise ValueError('Capture span must be positive and finite')
    if position_image is not None:
        if camera_distance is None or not math.isfinite(camera_distance) or camera_distance <= .001:
            raise ValueError('XYZ orbit requires a valid capture camera distance')
        if not position_image.is_float:
            raise ValueError('XYZ atlas must be a floating point image')
    if static_envelope and (envelope_half_extent is None or
                            not math.isfinite(envelope_half_extent) or
                            envelope_half_extent <= 0.0):
        raise ValueError('Static envelope requires a positive half extent')
    material = bpy.data.materials.new('Simplify Orbit %03d' % source_index)
    try:
        material.use_nodes = True
        # P0: a binary alpha cutoff makes silhouettes suddenly appear or
        # disappear despite continuous angular interpolation. EEVEE's
        # alpha blend preserves continuously varying atlas coverage.
        # Sorting/shadow trade-offs are P1, to be measured separately.
        material.blend_method = 'BLEND'
        # Static shells must draw FRONT surfaces outside and BACK surfaces
        # inside. Blind backface culling made the impostor disappear when
        # the viewer crossed the shell during zoom. A shader-side gate
        # below prevents the alpha-doubling of rendering both surfaces.
        material.use_backface_culling = False
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        nodes.clear()
        f = MathGraph(nodes, links).operation

        camera_origin = nodes.new('ShaderNodeVectorTransform')
        camera_origin.vector_type = 'POINT'
        camera_origin.convert_from = 'CAMERA'
        camera_origin.convert_to = 'WORLD'
        camera_origin.inputs['Vector'].default_value = (0.0, 0.0, 0.0)

        delta = nodes.new('ShaderNodeVectorMath')
        delta.operation = 'SUBTRACT'
        links.new(camera_origin.outputs['Vector'], delta.inputs[0])
        delta.inputs[1].default_value = tuple(center)
        view_back = nodes.new('ShaderNodeVectorTransform')
        view_back.vector_type = 'VECTOR'
        view_back.convert_from = 'CAMERA'
        view_back.convert_to = 'WORLD'
        # Bforartists 3.5.1 EEVEE maps CAMERA (0,0,+1) to
        # the camera FORWARD world axis (measured in target renderer).
        # Camera BACK / outward is therefore local -Z for this shader node.
        # This also fixes the earlier ORTHO atlas choosing the reverse side.
        view_back.inputs['Vector'].default_value = (0., 0., -1.)
        rotate = nodes.new('ShaderNodeVectorRotate')
        rotate.rotation_type = 'EULER_XYZ'
        rotate.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        # Perspective captures depend on the viewer-to-object position.
        # Orthographic capture rays are parallel: the viewing ORIENTATION
        # selects the visible source direction, even if position is fixed.
        # This also follows free orthographic VIEW_3D rotations without a
        # Python tracker or camera translation.
        # A camera passing through the object center has delta == 0.
        # Normalizing delta becomes undefined there: atlas selection can
        # jump, and the virtual billboard plane collapses onto the eye.
        # Blend toward actual camera orientation WITH a C1-smooth fade
        # inside the shell, while leaving every normal-distance view
        # mathematically identical to the existing measured shader.
        near_center_offset = 0.0
        selection_direction = delta.outputs['Vector']
        if capture_perspective and static_envelope:
            safe_radius = envelope_half_extent * .65
            camera_range = nodes.new('ShaderNodeVectorMath')
            camera_range.operation = 'LENGTH'
            links.new(delta.outputs['Vector'], camera_range.inputs[0])
            near_t = f('MAXIMUM', 0., f('MINIMUM', 1.,
                f('SUBTRACT', 1., f('DIVIDE', camera_range.outputs['Value'],
                                                   safe_radius))))
            near_t2 = f('MULTIPLY', near_t, near_t)
            near_fade = f('MULTIPLY', near_t2, f('SUBTRACT', 3.,
                                             f('MULTIPLY', 2., near_t)))
            safe_extension = f('MULTIPLY', safe_radius, near_fade)
            # When the eye reaches center, select the camera's OUTWARD
            # direction and put the virtual plane in front of the eye.
            near_center_offset = f('MULTIPLY', -1., safe_extension)
            near_axis = nodes.new('ShaderNodeVectorMath')
            near_axis.operation = 'SCALE'
            links.new(view_back.outputs['Vector'], near_axis.inputs[0])
            links.new(safe_extension, near_axis.inputs[3])
            selection = nodes.new('ShaderNodeVectorMath')
            selection.operation = 'ADD'
            links.new(delta.outputs['Vector'], selection.inputs[0])
            links.new(near_axis.outputs['Vector'], selection.inputs[1])
            # Alpha masking alone does not make Normalize(0) well-defined
            # when an opposed eye cancels the near-center correction.
            # Clamp the signed camera-back component rather than adding a
            # constant bias (which would simply move the singularity).
            # The protected opposite-side branch is already alpha-masked;
            # ordinary visible and outside-near-field views are unchanged.
            selector_along = nodes.new('ShaderNodeVectorMath')
            selector_along.operation = 'DOT_PRODUCT'
            links.new(selection.outputs['Vector'],selector_along.inputs[0])
            links.new(view_back.outputs['Vector'],selector_along.inputs[1])
            guard_inside = f('GREATER_THAN',safe_extension,0.)
            guard_size = f('MULTIPLY',guard_inside,
                f('MAXIMUM',0.,f('SUBTRACT',
                    f('MULTIPLY',safe_extension,0.0001),
                    selector_along.outputs['Value'])))
            guard_axis = nodes.new('ShaderNodeVectorMath')
            guard_axis.operation = 'SCALE'
            links.new(view_back.outputs['Vector'],guard_axis.inputs[0])
            links.new(guard_size,guard_axis.inputs[3])
            safe_selection = nodes.new('ShaderNodeVectorMath')
            safe_selection.operation = 'ADD'
            links.new(selection.outputs['Vector'],safe_selection.inputs[0])
            links.new(guard_axis.outputs['Vector'],safe_selection.inputs[1])
            selection_direction = safe_selection.outputs['Vector']
        links.new((selection_direction if capture_perspective
                   else view_back.outputs['Vector']), rotate.inputs['Vector'])
        norm = nodes.new('ShaderNodeVectorMath')
        norm.operation = 'NORMALIZE'
        links.new(rotate.outputs['Vector'], norm.inputs[0])
        separate = nodes.new('ShaderNodeSeparateXYZ')
        links.new(norm.outputs[0], separate.inputs['Vector'])
        x, y, z = (separate.outputs[a] for a in 'XYZ')

        angle = f('ARCTAN2', y, x)
        wrapped = f('MODULO', f('ADD', angle, 2.0 * math.pi),
                    2.0 * math.pi)
        a_float = f('MULTIPLY', wrapped, AZIMUTH_COUNT / (2.0 * math.pi))
        a_floor = f('FLOOR', a_float)
        a_next = f('MODULO', f('ADD', a_floor, 1.0),
                   float(AZIMUTH_COUNT))
        a_fraction = f('SUBTRACT', a_float, a_floor)

        # Normalize is only exact to GPU floating-point precision.
        # ARCSINE outside [-1,+1] can produce NaN in EEVEE at the
        # exact +/-90 degree camera poses. Saturate BEFORE arcsine,
        # without perturbing any valid view direction.
        bounded_z = f('MAXIMUM', -1., f('MINIMUM', 1., z))
        elevation = f('ARCSINE', bounded_z)
        e_float = f('MULTIPLY', f('ADD', elevation, math.pi / 2.0),
                    (ELEVATION_COUNT - 1) / math.pi)
        e_floor = f('FLOOR', e_float)
        e_next = f('MINIMUM', float(ELEVATION_COUNT - 1),
                   f('MAXIMUM', 0.0, f('ADD', e_floor, 1.0)))
        e_floor_clamped = f('MINIMUM', float(ELEVATION_COUNT - 1),
                            f('MAXIMUM', 0.0, e_floor))
        e_fraction = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('SUBTRACT', e_float, e_floor)))
        if static_envelope:
            # Cubic Hermite easing makes angular frame weights C1 across
            # every 10-degree azimuth and 22.5-degree elevation boundary.
            # Without it bilinear weights are merely C0: their slopes jump
            # even if consecutive frame colors happen to match. Crucially
            # the polar-row derivatives approach zero when e->+/-90 deg,
            # while the canonical polar capture is azimuth-independent.
            # Only experimental STATIC modes use eased weights. Retain the
            # previously measured ORBIT single-quad modes as A/B baselines.
            def angular_smoothstep(v):
                return f('MULTIPLY', f('MULTIPLY', v, v),
                    f('SUBTRACT', 3., f('MULTIPLY', 2., v)))
            if angular_kernel == 'C1':
                a_fraction = angular_smoothstep(a_fraction)
            e_fraction = angular_smoothstep(e_fraction)
        e_inverse = f('SUBTRACT', 1.0, e_fraction)
        if angular_kernel == 'BSPLINE_AZ':
            # Periodic C2 cubic B-spline, 4 non-negative azimuth taps.
            # Unlike 2-tap smoothstep, it need not stall at capture bins.
            t = a_fraction
            t2 = f('MULTIPLY', t, t)
            t3 = f('MULTIPLY', t2, t)
            u = f('SUBTRACT', 1., t)
            u3 = f('MULTIPLY', f('MULTIPLY', u, u), u)
            az_weights = (
                f('DIVIDE', u3, 6.),
                f('DIVIDE', f('ADD', 4.,
                    f('SUBTRACT', f('MULTIPLY', 3., t3),
                                   f('MULTIPLY', 6., t2))), 6.),
                f('DIVIDE', f('ADD', 1.,
                    f('ADD', f('MULTIPLY', 3., t),
                        f('SUBTRACT', f('MULTIPLY', 3., t2),
                                       f('MULTIPLY', 3., t3)))), 6.),
                f('DIVIDE', t3, 6.),
            )
            az_taps = (
                f('MODULO', f('ADD', a_floor,
                   float(AZIMUTH_COUNT-1)),float(AZIMUTH_COUNT)),
                a_floor, a_next,
                f('MODULO',f('ADD',a_floor,2.),float(AZIMUTH_COUNT)),
            )
            candidates = tuple(
                (az, elev, f('MULTIPLY', weight, elev_weight))
                for az, weight in zip(az_taps, az_weights)
                for elev, elev_weight in (
                    (e_floor_clamped, e_inverse),(e_next, e_fraction)))
        else:
            a_inverse = f('SUBTRACT', 1.0, a_fraction)
            candidates = (
                (a_floor, e_floor_clamped, f('MULTIPLY', a_inverse, e_inverse)),
                (a_next, e_floor_clamped, f('MULTIPLY', a_fraction, e_inverse)),
                (a_floor, e_next, f('MULTIPLY', a_inverse, e_fraction)),
                (a_next, e_next, f('MULTIPLY', a_fraction, e_fraction)),
            )

        # The physical quad is aligned to the VIEW, not to the captured
        # tiles. Reproject each world-space fragment onto each capture's
        # image plane. The older shared UV ignored capture roll, especially
        # at pole transitions, producing stretched/rotating Suzanne features.
        geometry = nodes.new('ShaderNodeNewGeometry')
        shader_position = geometry.outputs['Position']
        if static_envelope:
            # EEVEE-only ray-envelope: physical geometry can NEVER become
            # edge-on since every viewing ray intersects a CLOSED shell.
            # For each fragment P, the real view ray through P intersects a
            # virtual plane through the source center with normal equal
            # to the current VIEW's +Z (its backwards direction).
            # Q = P - dot(P-center,n) / dot(Incoming,n) * Incoming
            #
            # Geometry.Incoming in EEVEE points from P TOWARD the viewer,
            # even in orthographic mode. Camera->World vector transforms
            # follow the viewport when it is freely orbited.
            # Unlike a CPU-tracked quad, Q is computed per shading pixel
            # for the current actual render view and requires NO timer.
            # Reuse the camera-backwards WORLD direction already used for
            # orthographic view selection. This is a true VECTOR transform,
            # not Camera->World POINT(0,0,0) used by perspective capture.
            envelope_rel = nodes.new('ShaderNodeVectorMath')
            envelope_rel.operation = 'SUBTRACT'
            links.new(geometry.outputs['Position'], envelope_rel.inputs[0])
            envelope_rel.inputs[1].default_value = tuple(center)

            def envelope_dot(lhs, rhs):
                dot_node = nodes.new('ShaderNodeVectorMath')
                dot_node.operation = 'DOT_PRODUCT'
                links.new(lhs, dot_node.inputs[0])
                links.new(rhs, dot_node.inputs[1])
                return dot_node.outputs['Value']

            # Shift the virtual billboard plane toward the source's
            # forward half-space when the camera is inside the source.
            # Q now stays a finite distance in front of the eye at
            # delta=0; unlike a plane exactly through the eye, it cannot
            # reduce all image pixels to the same point or vanish.
            numerator = f('SUBTRACT', near_center_offset,
                envelope_dot(envelope_rel.outputs['Vector'],
                             view_back.outputs['Vector']))
            denominator = envelope_dot(geometry.outputs['Incoming'],
                                       view_back.outputs['Vector'])
            # Preserve the SIGN of the incoming-ray dot product.
            # In actual BFA/EEVEE, Geometry.Incoming and Camera->World
            # vector transforms can produce a valid negative denominator.
            # Clamping it with MAXIMUM(positive epsilon) sent Q far beyond
            # the atlas and rendered the whole envelope transparent.
            # Blender's DIVIDE node already handles exact zero safely.
            travel = f('DIVIDE', numerator, denominator)
            step = nodes.new('ShaderNodeVectorMath')
            step.operation = 'SCALE'
            links.new(geometry.outputs['Incoming'], step.inputs[0])
            links.new(travel, step.inputs[3])
            virtual_hit = nodes.new('ShaderNodeVectorMath')
            virtual_hit.operation = 'ADD'
            links.new(geometry.outputs['Position'], virtual_hit.inputs[0])
            links.new(step.outputs['Vector'], virtual_hit.inputs[1])
            shader_position = virtual_hit.outputs['Vector']

        relative = nodes.new('ShaderNodeVectorMath')
        relative.operation = 'SUBTRACT'
        links.new(shader_position, relative.inputs[0])
        relative.inputs[1].default_value = tuple(center)
        in_source = nodes.new('ShaderNodeVectorRotate')
        in_source.rotation_type = 'EULER_XYZ'
        in_source.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        links.new(relative.outputs['Vector'], in_source.inputs['Vector'])
        normalized_position = nodes.new('ShaderNodeVectorMath')
        normalized_position.operation = 'SCALE'
        links.new(in_source.outputs['Vector'], normalized_position.inputs[0])
        normalized_position.inputs[3].default_value = 1.0 / capture_span
        point = nodes.new('ShaderNodeSeparateXYZ')
        links.new(normalized_position.outputs['Vector'], point.inputs['Vector'])
        px, py, pz = (point.outputs[axis] for axis in 'XYZ')

        def dot3(a, b):
            return f('ADD',
                f('ADD', f('MULTIPLY', a[0], b[0]),
                         f('MULTIPLY', a[1], b[1])),
                         f('MULTIPLY', a[2], b[2]))

        viewer_right = viewer_up = None
        target_u = target_v = None
        ratio = None
        if position_image is not None:
            # Camera-space basis works in both the EEVEE render camera and
            # free viewport. Projection uses the same camera as the texture
            # material, not the original source mesh at display time.
            def camera_axis_local(axis):
                axis_world = nodes.new('ShaderNodeVectorTransform')
                axis_world.vector_type = 'VECTOR'
                axis_world.convert_from = 'CAMERA'
                axis_world.convert_to = 'WORLD'
                axis_world.inputs['Vector'].default_value = axis
                axis_local = nodes.new('ShaderNodeVectorRotate')
                axis_local.rotation_type = 'EULER_XYZ'
                axis_local.inputs['Rotation'].default_value = (
                    source_rotation.inverted().to_euler())
                links.new(axis_world.outputs['Vector'], axis_local.inputs['Vector'])
                split = nodes.new('ShaderNodeSeparateXYZ')
                links.new(axis_local.outputs['Vector'], split.inputs[0])
                return tuple(split.outputs[a] for a in 'XYZ')
            viewer_right = camera_axis_local((1.0, 0.0, 0.0))
            viewer_up = camera_axis_local((0.0, 1.0, 0.0))
            target_u = f('ADD', .5, dot3((px,py,pz), viewer_right))
            target_v = f('ADD', .5, dot3((px,py,pz), viewer_up))
            if capture_perspective:
                # The physical quad is centered on the source; a screen ray
                # through a 3D hit intersects the quad plane at x/(1-z/D).
                distance = nodes.new('ShaderNodeVectorMath')
                distance.operation = 'LENGTH'
                links.new(delta.outputs['Vector'], distance.inputs[0])
                ratio = f('DIVIDE', capture_span,
                          f('MAXIMUM', .001, distance.outputs['Value']))

        columns, rows = atlas_grid(VIEWS_PER_SOURCE * source_count, resolution)
        inset = .5 / float(resolution)
        usable = 1.0 - 2.0 * inset
        weighted_colors = []
        weighted_alphas = []
        corrected_colors = []
        corrected_alphas = []
        for azimuth, elev_index, weight in candidates:
            # Capture basis: right=(-sin(a),cos(a),0);
            # up=(-sin(e)*cos(a),-sin(e)*sin(a),cos(e)).
            # ShaderNodeNewGeometry.Position is in world space.
            # Match the canonical pole basis used during capture: at e=0/8,
            # all longitudes have IDENTICAL UV orientation and sample image.
            # Otherwise a rotated polar tile can make the face twist at
            # +90/-90 even when all capture directions coincide.
            non_polar = f('MULTIPLY',
                          f('GREATER_THAN', elev_index, 0.0),
                          f('LESS_THAN', elev_index,
                            float(ELEVATION_COUNT - 1)))
            view_azimuth = f('MULTIPLY', azimuth, non_polar)
            az_radians = f('MULTIPLY', view_azimuth, 2.0 * math.pi / AZIMUTH_COUNT)
            el_radians = f('ADD', -math.pi / 2.0,
                           f('MULTIPLY', elev_index,
                             math.pi / (ELEVATION_COUNT - 1)))
            sina, cosa = f('SINE', az_radians), f('COSINE', az_radians)
            sine, cose = f('SINE', el_radians), f('COSINE', el_radians)
            right_dot = f('ADD', f('MULTIPLY', f('MULTIPLY', -1.0, sina), px),
                          f('MULTIPLY', cosa, py))
            horizontal = f('ADD', f('MULTIPLY', cosa, px),
                            f('MULTIPLY', sina, py))
            up_dot = f('SUBTRACT', f('MULTIPLY', cose, pz),
                       f('MULTIPLY', sine, horizontal))
            # Empirical BFA EEVEE A/B: perspective-correct projection of the
            # *card's hypothetical point* makes Suzanne worse without real
            # 3D correspondence (40 deg: IoU .98957 vs .99174).
            # Keep the more accurate measured screen-plane approximation
            # until baked surface positions permit depth-aware reprojection.
            raw_u = f('ADD', .5, right_dot)
            raw_v = f('ADD', .5, up_dot)
            # Feather the physical edges of the captured image instead
            # of abrupt binary in/out comparisons. One-to-two texel fade
            # prevents angle-dependent tile truncation from snapping.
            fade_width = float(resolution) / 1.5
            edge_l = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('MULTIPLY', raw_u, fade_width)))
            edge_r = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('MULTIPLY', f('SUBTRACT', 1.0, raw_u), fade_width)))
            edge_b = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('MULTIPLY', raw_v, fade_width)))
            edge_t = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('MULTIPLY', f('SUBTRACT', 1.0, raw_v), fade_width)))
            valid = f('MULTIPLY', f('MULTIPLY', edge_l, edge_r),
                      f('MULTIPLY', edge_b, edge_t))
            u = f('MAXIMUM', 0.0, f('MINIMUM', 1.0, raw_u))
            v = f('MAXIMUM', 0.0, f('MINIMUM', 1.0, raw_v))
            tile = f('ADD', float(source_index * VIEWS_PER_SOURCE),
                     f('ADD', azimuth,
                       f('MULTIPLY', elev_index, float(AZIMUTH_COUNT))))
            col = f('MODULO', tile, float(columns))
            row = f('FLOOR', f('DIVIDE', tile, float(columns)))
            pu = f('DIVIDE', f('ADD', col,
                   f('ADD', inset, f('MULTIPLY', u, usable))),
                   float(columns))
            pv = f('DIVIDE', f('ADD', row,
                   f('ADD', inset, f('MULTIPLY', v, usable))),
                   float(rows))
            uv = nodes.new('ShaderNodeCombineXYZ')
            links.new(pu, uv.inputs['X'])
            links.new(pv, uv.inputs['Y'])
            sample = nodes.new('ShaderNodeTexImage')
            sample.image = image
            sample.interpolation = 'Linear'
            sample.extension = 'CLIP'
            links.new(uv.outputs[0], sample.inputs['Vector'])
            weighted_alpha = f('MULTIPLY', weight,
                               f('MULTIPLY', valid, sample.outputs['Alpha']))
            weighted_alphas.append(weighted_alpha)
            weighted_color = nodes.new('ShaderNodeVectorMath')
            weighted_color.operation = 'SCALE'
            links.new(sample.outputs['Color'], weighted_color.inputs[0])
            links.new(weighted_alpha, weighted_color.inputs[3])
            weighted_colors.append(weighted_color.outputs[0])

            if position_image is not None:
                # Per-capture *baked source 3D hit* inverse image warp.
                # This differs from the rejected attempt to treat the flat
                # billboard itself as the 3D surface. Four independent
                # neighboring source captures supply the correspondence.
                capture_right = (f('MULTIPLY', -1., sina), cosa, 0.)
                capture_up = (
                    f('MULTIPLY', -1., f('MULTIPLY', sine, cosa)),
                    f('MULTIPLY', -1., f('MULTIPLY', sine, sina)),
                    cose)
                cross_ru = dot3(viewer_right, capture_right)
                cross_uv = dot3(viewer_up, capture_right)
                cross_vu = dot3(viewer_right, capture_up)
                cross_vv = dot3(viewer_up, capture_up)

                def sample_tile(atlas, raw_x, raw_y, label):
                    # Ensure every sample stays strictly within its own tile.
                    cu = f('MAXIMUM', 0., f('MINIMUM', 1., raw_x))
                    cv = f('MAXIMUM', 0., f('MINIMUM', 1., raw_y))
                    ux = f('DIVIDE', f('ADD', col,
                         f('ADD', inset, f('MULTIPLY', cu, usable))),
                         float(columns))
                    vy = f('DIVIDE', f('ADD', row,
                         f('ADD', inset, f('MULTIPLY', cv, usable))),
                         float(rows))
                    uv_node = nodes.new('ShaderNodeCombineXYZ')
                    links.new(ux, uv_node.inputs['X'])
                    links.new(vy, uv_node.inputs['Y'])
                    tex = nodes.new('ShaderNodeTexImage')
                    tex.image = atlas
                    tex.interpolation = 'Linear'
                    tex.extension = 'CLIP'
                    tex.label = label
                    links.new(uv_node.outputs[0], tex.inputs['Vector'])
                    return tex

                gu, gv = raw_u, raw_v
                last_position = None
                for it in range(3):
                    xyz_sample = sample_tile(
                        position_image, gu, gv, 'XYZ correspondence %d' % it)
                    rel_xyz = nodes.new('ShaderNodeVectorMath')
                    rel_xyz.operation = 'SUBTRACT'
                    links.new(xyz_sample.outputs['Color'], rel_xyz.inputs[0])
                    rel_xyz.inputs[1].default_value = (.5, .5, .5)
                    split_xyz = nodes.new('ShaderNodeSeparateXYZ')
                    links.new(rel_xyz.outputs[0], split_xyz.inputs['Vector'])
                    hit = tuple(split_xyz.outputs[a] for a in 'XYZ')
                    pred_fac = 1.0
                    if capture_perspective:
                        along_camera = dot3(hit, (x, y, z))
                        denom = f('MAXIMUM', .01,
                            f('SUBTRACT', 1.,
                              f('MULTIPLY', ratio, along_camera)))
                        pred_fac = f('DIVIDE', 1., denom)
                    pred_u = f('ADD', .5,
                        f('MULTIPLY', dot3(hit, viewer_right), pred_fac))
                    pred_v = f('ADD', .5,
                        f('MULTIPLY', dot3(hit, viewer_up), pred_fac))
                    du = f('SUBTRACT', target_u, pred_u)
                    dv = f('SUBTRACT', target_v, pred_v)
                    update_u = f('ADD', f('MULTIPLY', cross_ru, du),
                                      f('MULTIPLY', cross_uv, dv))
                    update_v = f('ADD', f('MULTIPLY', cross_vu, du),
                                      f('MULTIPLY', cross_vv, dv))
                    # An invalid XYZ sample contributes ZERO correction,
                    # so holes never switch to arbitrary unbounded UVs.
                    gu = f('ADD', gu, f('MULTIPLY',
                                      xyz_sample.outputs['Alpha'], update_u))
                    gv = f('ADD', gv, f('MULTIPLY',
                                      xyz_sample.outputs['Alpha'], update_v))
                    last_position = xyz_sample
                # A position sample from BEFORE the last UV correction is
                # not proof that the FINAL lookup refers to the same surface.
                # Resample XYZ at final UV, and compare its forward-projected
                # screen position with the requested fragment. A smoothly
                # decaying confidence prevents unreliable correspondence
                # from suddenly replacing the continuous fallback color.
                final_xyz = sample_tile(position_image, gu, gv,
                                        'XYZ final correspondence validation')
                rel_final = nodes.new('ShaderNodeVectorMath')
                rel_final.operation = 'SUBTRACT'
                links.new(final_xyz.outputs['Color'], rel_final.inputs[0])
                rel_final.inputs[1].default_value = (.5, .5, .5)
                final_split = nodes.new('ShaderNodeSeparateXYZ')
                links.new(rel_final.outputs[0], final_split.inputs['Vector'])
                final_hit = tuple(final_split.outputs[a] for a in 'XYZ')
                final_factor = 1.0
                if capture_perspective:
                    final_along = dot3(final_hit, (x, y, z))
                    final_denom = f('MAXIMUM', .01,
                        f('SUBTRACT', 1.,
                            f('MULTIPLY', ratio, final_along)))
                    final_factor = f('DIVIDE', 1., final_denom)
                final_screen_u = f('ADD', .5, f('MULTIPLY',
                    dot3(final_hit, viewer_right), final_factor))
                final_screen_v = f('ADD', .5, f('MULTIPLY',
                    dot3(final_hit, viewer_up), final_factor))
                error_u = f('SUBTRACT', target_u, final_screen_u)
                error_v = f('SUBTRACT', target_v, final_screen_v)
                squared_error = f('ADD',
                    f('MULTIPLY', error_u, error_u),
                    f('MULTIPLY', error_v, error_v))
                error = f('SQRT', squared_error)

                def smooth_unit(v):
                    clamped = f('MINIMUM', 1., f('MAXIMUM', 0., v))
                    # smoothstep(t)=t*t*(3-2*t), continuous at both limits.
                    return f('MULTIPLY', f('MULTIPLY', clamped, clamped),
                        f('SUBTRACT', 3., f('MULTIPLY', 2., clamped)))

                # At 4 source pixels of reprojection error, use zero XYZ
                # confidence, rather than an unrelated or occluded sample.
                residual_weight = smooth_unit(f('SUBTRACT', 1.,
                    f('MULTIPLY', error, float(resolution)/XYZ_ERROR_FADE_PIXELS)))
                # The final inverse-warp result must remain INSIDE its tile,
                # not just the initial UV. Fade over 2 source pixels so
                # a boundary crossing cannot produce a hard color switch.
                edge_weight = f('MULTIPLY',
                    f('MULTIPLY',
                        smooth_unit(f('MULTIPLY', gu, float(resolution)/XYZ_EDGE_FEATHER_PIXELS)),
                        smooth_unit(f('MULTIPLY', f('SUBTRACT', 1., gu),
                                                float(resolution)/XYZ_EDGE_FEATHER_PIXELS))),
                    f('MULTIPLY',
                        smooth_unit(f('MULTIPLY', gv, float(resolution)/XYZ_EDGE_FEATHER_PIXELS)),
                        smooth_unit(f('MULTIPLY', f('SUBTRACT', 1., gv),
                                                float(resolution)/XYZ_EDGE_FEATHER_PIXELS))))
                corrected = sample_tile(image, gu, gv,
                                        'Position-corrected color')
                corrected_alpha = f('MULTIPLY', weight,
                    f('MULTIPLY', valid,
                        f('MULTIPLY', final_xyz.outputs['Alpha'],
                            f('MULTIPLY', corrected.outputs['Alpha'],
                                f('MULTIPLY', residual_weight, edge_weight)))))
                corrected_alphas.append(corrected_alpha)
                corrected_scale = nodes.new('ShaderNodeVectorMath')
                corrected_scale.operation = 'SCALE'
                links.new(corrected.outputs['Color'], corrected_scale.inputs[0])
                links.new(corrected_alpha, corrected_scale.inputs[3])
                corrected_colors.append(corrected_scale.outputs[0])

        # Balanced pairwise reduction retains the old 4-tap operation
        # grouping and also handles the opt-in 8-tap shader.
        def sum_scalars(values):
            values=list(values)
            while len(values)>1:
                values=[f('ADD',values[i],values[i+1])
                        for i in range(0,len(values),2)]
            return values[0]

        def sum_vectors(values):
            values=list(values)
            while len(values)>1:
                merged=[]
                for i in range(0,len(values),2):
                    add=nodes.new('ShaderNodeVectorMath')
                    add.operation='ADD'
                    links.new(values[i],add.inputs[0])
                    links.new(values[i+1],add.inputs[1])
                    merged.append(add.outputs[0])
                values=merged
            return values[0]

        alpha=sum_scalars(weighted_alphas)
        color_result=sum_vectors(weighted_colors)
        unpremultiply = nodes.new('ShaderNodeVectorMath')
        unpremultiply.operation = 'SCALE'
        links.new(color_result, unpremultiply.inputs[0])
        inv_alpha = f('DIVIDE', 1.0, f('MAXIMUM', alpha, 1e-8))
        links.new(inv_alpha, unpremultiply.inputs[3])

        output_color = unpremultiply.outputs[0]
        if position_image is not None:
            # Do NOT use XYZ sample validity to cut silhouette alpha: it
            # produces holes. Preserve baseline alpha continuously, and fade
            # geometry-corrected COLOR into the original where uncertain.
            corr_alpha=sum_scalars(corrected_alphas)
            corr_result=sum_vectors(corrected_colors)
            corr_rgb = nodes.new('ShaderNodeVectorMath')
            corr_rgb.operation = 'SCALE'
            links.new(corr_result, corr_rgb.inputs[0])
            links.new(f('DIVIDE', 1., f('MAXIMUM', corr_alpha, 1e-8)),
                      corr_rgb.inputs[3])
            confidence = f('MINIMUM', 1.,
                f('MAXIMUM', 0., f('DIVIDE',
                    corr_alpha, f('MAXIMUM', alpha, .001))))
            mix_rgb = nodes.new('ShaderNodeMixRGB')
            mix_rgb.blend_type = 'MIX'
            links.new(confidence, mix_rgb.inputs['Fac'])
            links.new(output_color, mix_rgb.inputs['Color1'])
            links.new(corr_rgb.outputs[0], mix_rgb.inputs['Color2'])
            output_color = mix_rgb.outputs['Color']

        if static_envelope and capture_perspective:
            # A camera inside the shell may face AWAY from the source:
            # delta=-d*N while the C1 near-center extension=+w*R*N.
            # At d=R/2 these cancel exactly. More importantly the
            # virtual plane also passes through the eye at that pose.
            # Outside that pose the selected atlas can flip by 180deg.
            #
            # A plane behind the eye is not a visible impostor. Fade its
            # opacity smoothly to zero as the virtual plane approaches
            # the eye from in front. This masks the singular transition
            # without changing normal object-facing views or adding a
            # geometry card, timer or hard cut.
            camera_along = nodes.new('ShaderNodeVectorMath')
            camera_along.operation = 'DOT_PRODUCT'
            links.new(delta.outputs['Vector'], camera_along.inputs[0])
            links.new(view_back.outputs['Vector'], camera_along.inputs[1])
            front_separation = f('SUBTRACT', camera_along.outputs['Value'],
                                 near_center_offset)
            scaled_separation = f('DIVIDE', front_separation,
                                  .15 * envelope_half_extent * .65)
            front_t = f('MAXIMUM', 0.,
                        f('MINIMUM', 1., scaled_separation))
            front_t2 = f('MULTIPLY', front_t, front_t)
            front_confidence = f('MULTIPLY', front_t2,
                               f('SUBTRACT', 3., f('MULTIPLY', 2., front_t)))
            alpha = f('MULTIPLY', alpha, front_confidence)

        if static_envelope:
            # One selected shell intersection per view ray. Outside:
            # forward-facing near shell. Inside (or when the near face
            # would be clipped by the view near plane): rear shell face.
            # Both lie on the same virtual ray Q, so this selection
            # preserves the same image and avoids double alpha blending.
            local_camera = nodes.new('ShaderNodeVectorRotate')
            local_camera.rotation_type = 'EULER_XYZ'
            local_camera.inputs['Rotation'].default_value = (
                source_rotation.inverted().to_euler())
            links.new(delta.outputs['Vector'], local_camera.inputs['Vector'])
            split_camera = nodes.new('ShaderNodeSeparateXYZ')
            links.new(local_camera.outputs['Vector'], split_camera.inputs['Vector'])
            inside_or_near = 1.0
            for axis in 'XYZ':
                axis_distance = f('ABSOLUTE', split_camera.outputs[axis])
                if shell_face_policy=='SOFT_SWITCH':
                    # Camera clip_start may remove the near face when its
                    # distance is only .05 world units from the eye. Use
                    # back alpha ALONE until the near face is safely beyond
                    # the scene-camera clipping plane. Then transfer C1
                    # smoothly over another .25 world units.
                    t=f('MAXIMUM',0.,f('MINIMUM',1.,
                        f('DIVIDE',f('SUBTRACT',axis_distance,
                                              soft_transfer_start),.25)))
                    t2=f('MULTIPLY',t,t)
                    smooth=f('MULTIPLY',t2,
                        f('SUBTRACT',3.,f('MULTIPLY',2.,t)))
                    axis_inside=f('SUBTRACT',1.,smooth)
                else:
                    axis_inside=f('LESS_THAN',axis_distance,
                                  envelope_half_extent + .25)
                inside_or_near=f('MULTIPLY',inside_or_near,axis_inside)
            backfacing = geometry.outputs['Backfacing']
            if shell_face_policy=='SOFT_SWITCH':
                # If both transparent surfaces sample identical virtual-ray
                # colors, layering alphas preserves the original opacity:
                # A_back=A*w and A_front=A*(1-w)/(1-A*w), so
                # 1-(1-A_back)*(1-A_front) = A at every transition.
                # This avoids a 0.5 -> 0.4375 -> 0.5 opacity dip from
                # naively using A*w on BOTH surfaces. Actual EEVEE blend
                # ordering and scene occlusion remain separate P0 risks.
                back_alpha=f('MULTIPLY',alpha,inside_or_near)
                front_alpha=f('DIVIDE',
                    f('MULTIPLY',alpha,
                        f('SUBTRACT',1.,inside_or_near)),
                    f('MAXIMUM',1e-8,f('SUBTRACT',1.,back_alpha)))
                alpha=f('ADD',
                    f('MULTIPLY',backfacing,back_alpha),
                    f('MULTIPLY',f('SUBTRACT',1.,backfacing),
                                 front_alpha))
            else:
                show_back=f('MULTIPLY',inside_or_near,backfacing)
                show_front=f('MULTIPLY',
                    f('SUBTRACT',1.,inside_or_near),
                    f('SUBTRACT',1.,backfacing))
                face_weight=f('ADD',show_front,show_back)
                if shell_face_policy=='BACKFACE_ONLY':
                    # Real EEVEE far-clip counterexample: this simpler
                    # policy goes transparent when the exit face is clipped.
                    face_weight=backfacing
                alpha=f('MULTIPLY',alpha,face_weight)

        emission = nodes.new('ShaderNodeEmission')
        links.new(output_color, emission.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emission.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_ORBIT_POC'
        material['simplify_projection_method'] = (
            ('ORBIT_XYZ_ENVELOPE' if position_image is not None
             else 'ORBIT_ENVELOPE') if static_envelope
            else ('ORBIT_XYZ' if position_image is not None else 'ORBIT'))
        material['simplify_static_ray_envelope'] = bool(static_envelope)
        material['simplify_envelope_camera_side_gate'] = bool(
            static_envelope and shell_face_policy!='BACKFACE_ONLY')
        material['simplify_envelope_soft_width'] = (
            .25 if static_envelope and shell_face_policy=='SOFT_SWITCH' else 0.)
        material['simplify_envelope_soft_alpha_preserved'] = bool(
            static_envelope and shell_face_policy=='SOFT_SWITCH')
        material['simplify_envelope_soft_transfer_start'] = (
            soft_transfer_start if static_envelope else 0.)
        material['simplify_envelope_capture_near_clip'] = (
            capture_camera_clip_start if static_envelope else 0.)
        material['simplify_envelope_face_policy'] = (
            shell_face_policy if static_envelope else 'NOT_APPLICABLE')
        material['simplify_envelope_near_clip_margin'] = (
            .25 if static_envelope else 0.0)
        material['simplify_near_center_fallback'] = bool(
            static_envelope and capture_perspective)
        material['simplify_near_center_radius'] = (
            envelope_half_extent * .65 if
            static_envelope and capture_perspective else 0.0)
        material['simplify_eye_plane_visibility_fade'] = bool(
            static_envelope and capture_perspective)
        material['simplify_eye_plane_fade_fraction'] = (
            .15 if static_envelope and capture_perspective else 0.0)
        material['simplify_angular_interpolation'] = (
            'AZ_BSPLINE_C2_ELEV_C1' if angular_kernel=='BSPLINE_AZ'
            else 'C1_SMOOTHSTEP' if static_envelope else 'LINEAR')
        material['simplify_angular_weight_derivative_zero_at_bins'] = bool(
            static_envelope and angular_kernel=='C1')
        material['simplify_color_texture_nodes'] = (
            24 if position_image is not None else
            8 if angular_kernel=='BSPLINE_AZ' else 4)
        material['simplify_position_map'] = position_image is not None
        material['simplify_xyz_iterations'] = (
            3 if position_image is not None else 0)
        material['simplify_xyz_residual_confidence'] = position_image is not None
        material['simplify_xyz_error_fade_pixels'] = (
            XYZ_ERROR_FADE_PIXELS if position_image is not None else 0.0)
        material['simplify_xyz_edge_fade_pixels'] = (
            XYZ_EDGE_FEATHER_PIXELS if position_image is not None else 0.0)
        material['simplify_orbit_views'] = VIEWS_PER_SOURCE
        material['simplify_projection_revision'] = (
            'XYZ_STATIC_RAY_ENVELOPE_6' if static_envelope and position_image is not None
            else 'STATIC_RAY_ENVELOPE_6' if static_envelope
            else 'XYZ_RESIDUAL_CONFIDENCE_2' if position_image is not None
            else 'POLE_CANONICAL_REPROJECT_3')
        material['simplify_pole_captures_per_pole'] = 1
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise
