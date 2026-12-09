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
                        capture_distance, capture_perspective):
    """Interpolate four closest spherical capture tiles using ONE atlas.

    Adjacent captures are 10 degrees apart in azimuth and 22.5 in
    elevation, including exact pole images. Each candidate gets a separate
    UV reprojection into its capture camera's RIGHT and UP directions:
    this avoids reusing an unrotated 2D tile when the current viewer rotates.
    Continuous weights do not prove view-dependent geometry correctness;
    foreground edges may ghost and alpha can widen silhouettes.
    """
    if not math.isfinite(capture_span) or capture_span <= 0.0:
        raise ValueError('Capture span must be positive and finite')
    if capture_perspective and (not math.isfinite(capture_distance) or
                                capture_distance <= 0.001):
        raise ValueError('Perspective capture requires a valid positive camera distance')
    material = bpy.data.materials.new('Simplify Orbit %03d' % source_index)
    try:
        material.use_nodes = True
        # P0: a binary alpha cutoff makes silhouettes suddenly appear or
        # disappear despite continuous angular interpolation. EEVEE's
        # alpha blend preserves continuously varying atlas coverage.
        # Sorting/shadow trade-offs are P1, to be measured separately.
        material.blend_method = 'BLEND'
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
        rotate = nodes.new('ShaderNodeVectorRotate')
        rotate.rotation_type = 'EULER_XYZ'
        rotate.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        links.new(delta.outputs['Vector'], rotate.inputs['Vector'])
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

        elevation = f('ARCSINE', z)
        e_float = f('MULTIPLY', f('ADD', elevation, math.pi / 2.0),
                    (ELEVATION_COUNT - 1) / math.pi)
        e_floor = f('FLOOR', e_float)
        e_next = f('MINIMUM', float(ELEVATION_COUNT - 1),
                   f('MAXIMUM', 0.0, f('ADD', e_floor, 1.0)))
        e_floor_clamped = f('MINIMUM', float(ELEVATION_COUNT - 1),
                            f('MAXIMUM', 0.0, e_floor))
        e_fraction = f('MINIMUM', 1.0, f('MAXIMUM', 0.0,
                       f('SUBTRACT', e_float, e_floor)))
        a_inverse = f('SUBTRACT', 1.0, a_fraction)
        e_inverse = f('SUBTRACT', 1.0, e_fraction)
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
        relative = nodes.new('ShaderNodeVectorMath')
        relative.operation = 'SUBTRACT'
        links.new(geometry.outputs['Position'], relative.inputs[0])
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

        columns, rows = atlas_grid(VIEWS_PER_SOURCE * source_count, resolution)
        inset = .5 / float(resolution)
        usable = 1.0 - 2.0 * inset
        weighted_colors = []
        weighted_alphas = []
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
            # Captures are perspective views from source_center +
            # outward*capture_distance (except ORTHO cameras).
            # The old mapping used the orthographic projection of a
            # view-facing card onto every captured image. This is wrong for
            # any oblique neighbor where the card has nonzero depth relative
            # to that capture camera. Pinhole projection requires:
            #  u=.5+(dot(P,right)/span)/(1-dot(P,outward)/distance)
            # P here is a point in the ORIGINAL source coordinate frame.
            if capture_perspective:
                outward_dot = f('ADD', f('MULTIPLY', cose, horizontal),
                                f('MULTIPLY', sine, pz))
                depth_fraction = f('MULTIPLY', outward_dot,
                                   capture_span / capture_distance)
                denominator = f('MAXIMUM', .001,
                                f('SUBTRACT', 1.0, depth_fraction))
                perspective_factor = f('DIVIDE', 1.0, denominator)
                right_dot = f('MULTIPLY', right_dot, perspective_factor)
                up_dot = f('MULTIPLY', up_dot, perspective_factor)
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

        alpha = f('ADD', f('ADD', weighted_alphas[0], weighted_alphas[1]),
                  f('ADD', weighted_alphas[2], weighted_alphas[3]))
        color_left = nodes.new('ShaderNodeVectorMath')
        color_left.operation = 'ADD'
        links.new(weighted_colors[0], color_left.inputs[0])
        links.new(weighted_colors[1], color_left.inputs[1])
        color_right = nodes.new('ShaderNodeVectorMath')
        color_right.operation = 'ADD'
        links.new(weighted_colors[2], color_right.inputs[0])
        links.new(weighted_colors[3], color_right.inputs[1])
        color_total = nodes.new('ShaderNodeVectorMath')
        color_total.operation = 'ADD'
        links.new(color_left.outputs[0], color_total.inputs[0])
        links.new(color_right.outputs[0], color_total.inputs[1])
        unpremultiply = nodes.new('ShaderNodeVectorMath')
        unpremultiply.operation = 'SCALE'
        links.new(color_total.outputs[0], unpremultiply.inputs[0])
        inv_alpha = f('DIVIDE', 1.0, f('MAXIMUM', alpha, 1e-8))
        links.new(inv_alpha, unpremultiply.inputs[3])

        emission = nodes.new('ShaderNodeEmission')
        links.new(unpremultiply.outputs[0], emission.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emission.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_ORBIT_POC'
        material['simplify_projection_method'] = 'ORBIT'
        material['simplify_color_texture_nodes'] = 4
        material['simplify_orbit_views'] = VIEWS_PER_SOURCE
        material['simplify_projection_revision'] = 'PERSPECTIVE_REPROJECT_4'
        material['simplify_pole_captures_per_pole'] = 1
        material['simplify_capture_perspective'] = bool(capture_perspective)
        material['simplify_capture_distance'] = float(capture_distance)
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise
