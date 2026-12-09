"""Multi-view single-card orbit impostor, Bforartists 3.5.1 ONLY.

This is a deliberately different opt-in algorithm from Murphy's six-view
virtual planes: capture 36 azimuths x 9 elevation bands and select the nearest
camera direction. The result uses one physical billboard and ONE color atlas.
Nearest-frame changes may pop; baked lighting, parallax, user-perspective
viewport tracking and arbitrary camera distances remain limitations.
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
    az = 2.0 * math.pi * azimuth_index / AZIMUTH_COUNT
    el = -math.pi / 2.0 + math.pi * (elevation_index + .5) / ELEVATION_COUNT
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
                        source_index, source_count, resolution):
    """Choose one image using CAMERA WORLD origin, not per-pixel incoming.

    A constant object-center-to-camera vector avoids tile seams across
    individual fragments when the camera is near a view-bin boundary.
    """
    material = bpy.data.materials.new('Simplify Orbit %03d' % source_index)
    try:
        material.use_nodes = True
        material.blend_method = 'CLIP'
        material.alpha_threshold = .12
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
        sep = nodes.new('ShaderNodeSeparateXYZ')
        links.new(norm.outputs[0], sep.inputs['Vector'])
        x, y, z = (sep.outputs[a] for a in 'XYZ')

        # Nearest spherical lattice; all fragments of a card select one tile.
        az = f('ARCTAN2', y, x)
        az_shifted = f('MODULO',
                       f('ADD', az, 2.0 * math.pi + math.pi / AZIMUTH_COUNT),
                       2.0 * math.pi)
        az_idx = f('FLOOR', f('DIVIDE', az_shifted,
                              2.0 * math.pi / AZIMUTH_COUNT))
        elevation = f('ARCSINE', z)
        el_idx = f('MINIMUM', float(ELEVATION_COUNT - 1),
                   f('MAXIMUM', 0.0,
                       f('FLOOR', f('DIVIDE',
                         f('ADD', elevation, math.pi / 2.0),
                         math.pi / ELEVATION_COUNT))))
        tile = f('ADD', float(source_index * VIEWS_PER_SOURCE),
                 f('ADD', az_idx, f('MULTIPLY', el_idx, float(AZIMUTH_COUNT))))
        columns, rows = atlas_grid(VIEWS_PER_SOURCE * source_count, resolution)

        tex = nodes.new('ShaderNodeTexCoord')
        coord = nodes.new('ShaderNodeSeparateXYZ')
        links.new(tex.outputs['UV'], coord.inputs['Vector'])
        # Quad is 2*side wide (for any angle), captured images are side wide.
        # Only the central half of the physical quad is texture-bearing.
        local_u = f('SUBTRACT', f('MULTIPLY', 2.0, coord.outputs['X']), .5)
        local_v = f('SUBTRACT', f('MULTIPLY', 2.0, coord.outputs['Y']), .5)
        mask_u = f('MULTIPLY', f('GREATER_THAN', local_u, 0.0),
                   f('LESS_THAN', local_u, 1.0))
        mask_v = f('MULTIPLY', f('GREATER_THAN', local_v, 0.0),
                   f('LESS_THAN', local_v, 1.0))
        valid = f('MULTIPLY', mask_u, mask_v)
        u = f('MAXIMUM', 0.0, f('MINIMUM', 1.0, local_u))
        v = f('MAXIMUM', 0.0, f('MINIMUM', 1.0, local_v))
        col = f('MODULO', tile, float(columns))
        row = f('FLOOR', f('DIVIDE', tile, float(columns)))
        inset = .5 / float(resolution)
        usable = 1.0 - 2.0 * inset
        pu = f('DIVIDE',
                f('ADD', col, f('ADD', inset, f('MULTIPLY', u, usable))),
                float(columns))
        pv = f('DIVIDE',
                f('ADD', row, f('ADD', inset, f('MULTIPLY', v, usable))),
                float(rows))
        uv = nodes.new('ShaderNodeCombineXYZ')
        links.new(pu, uv.inputs['X'])
        links.new(pv, uv.inputs['Y'])
        sample = nodes.new('ShaderNodeTexImage')
        sample.image = image
        sample.interpolation = 'Linear'
        sample.extension = 'CLIP'
        links.new(uv.outputs[0], sample.inputs['Vector'])

        alpha = f('MULTIPLY', valid, sample.outputs['Alpha'])
        emission = nodes.new('ShaderNodeEmission')
        links.new(sample.outputs['Color'], emission.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emission.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_ORBIT_POC'
        material['simplify_projection_method'] = 'ORBIT'
        material['simplify_color_texture_nodes'] = 1
        material['simplify_orbit_views'] = VIEWS_PER_SOURCE
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise
