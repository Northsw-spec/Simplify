"""Continuous three-axis impostor projection for Bforartists 3.5.1 EEVEE.

Research candidate, NOT Thomas Murphy's unpublished material. A previous
nearest-cube-face shader visibly rendered three box walls around Suzanne.
Here all three candidate captures are projected through the SAME center
plane in source space and mixed smoothly by the camera-ray direction.
No cube-face geometry is drawn. This sacrifices depth/occlusion accuracy:
six orthographic views cannot reconstruct all intermediate silhouettes.
The candidate must pass real orbit image-quality tests before release.
"""

import bpy

from .layout import atlas_grid
from .shader_math import MathGraph


def make_virtual_planes_material(image, anchor, source_rotation, source_index,
                                 source_count, resolution):
    """Project three axis views through origin, blend color by premultiplied alpha."""
    material = bpy.data.materials.new('Simplify Virtual3 %03d' % source_index)
    try:
        material.use_nodes = True
        material.blend_method = 'CLIP'
        material.alpha_threshold = 0.12
        material.use_backface_culling = False
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        nodes.clear()
        f = MathGraph(nodes, links).operation

        coords = nodes.new('ShaderNodeTexCoord')
        coords.object = anchor
        geom = nodes.new('ShaderNodeNewGeometry')
        reverse = nodes.new('ShaderNodeVectorMath')
        reverse.operation = 'SCALE'
        links.new(geom.outputs['Incoming'], reverse.inputs[0])
        reverse.inputs[3].default_value = -1.0
        rotate = nodes.new('ShaderNodeVectorRotate')
        rotate.rotation_type = 'EULER_XYZ'
        rotate.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        links.new(reverse.outputs[0], rotate.inputs['Vector'])
        norm = nodes.new('ShaderNodeVectorMath')
        norm.operation = 'NORMALIZE'
        links.new(rotate.outputs['Vector'], norm.inputs[0])
        position = nodes.new('ShaderNodeSeparateXYZ')
        direction = nodes.new('ShaderNodeSeparateXYZ')
        links.new(coords.outputs['Object'], position.inputs['Vector'])
        links.new(norm.outputs[0], direction.inputs['Vector'])
        p = [position.outputs[axis] for axis in 'XYZ']
        d = [direction.outputs[axis] for axis in 'XYZ']

        columns, rows = atlas_grid(6 * source_count, resolution)
        inset = .5 / float(resolution)
        usable = 1.0 - 2.0 * inset
        weighted_colors = []
        weighted_alphas = []
        raw_weights = []

        for axis in range(3):
            dd = d[axis]
            negative_face = f('GREATER_THAN', dd, 0.0)
            outward = f('SUBTRACT', 1.0, f('MULTIPLY', 2.0, negative_face))
            absolute = f('ABSOLUTE', dd)
            # At 45 degrees two views contribute equally; near each axis,
            # the correct view dominates. Crucially, no nearest-face switch.
            weight = f('POWER', absolute, 8.0)
            raw_weights.append(weight)
            safe = f('MULTIPLY', f('SIGN', f('ADD', dd, 1e-8)),
                              f('MAXIMUM', absolute, 1e-5))
            # The capture is centered on the source. Align the three images
            # to the SAME view ray at their central planes, not at the cube's
            # outer faces (which produced visible box edges).
            t = f('DIVIDE', f('MULTIPLY', -1.0, p[axis]), safe)
            hit = [f('ADD', p[i], f('MULTIPLY', t, d[i]))
                   for i in range(3)]
            if axis == 0:
                u = f('SUBTRACT', .5, f('MULTIPLY', outward, hit[2]))
                v = f('ADD', .5, hit[1])
            elif axis == 1:
                u = f('ADD', .5, hit[0])
                v = f('SUBTRACT', .5, f('MULTIPLY', outward, hit[2]))
            else:
                u = f('ADD', .5, f('MULTIPLY', outward, hit[0]))
                v = f('ADD', .5, hit[1])

            # CLIP is only applied at the WHOLE-atlas border. Therefore we
            # must mask each tile individually to avoid neighboring face
            # colors bleeding into a different projection.
            in_u = f('MULTIPLY', f('GREATER_THAN', u, 0.0),
                     f('LESS_THAN', u, 1.0))
            in_v = f('MULTIPLY', f('GREATER_THAN', v, 0.0),
                     f('LESS_THAN', v, 1.0))
            valid = f('MULTIPLY', f('MULTIPLY', in_u, in_v),
                      f('GREATER_THAN', absolute, 1e-5))
            clamped_u = f('MINIMUM', 1.0, f('MAXIMUM', 0.0, u))
            clamped_v = f('MINIMUM', 1.0, f('MAXIMUM', 0.0, v))
            tile = f('ADD', 6 * source_index,
                     f('ADD', 2.0 * axis, negative_face))
            col = f('MODULO', tile, float(columns))
            row = f('FLOOR', f('DIVIDE', tile, float(columns)))
            atlas_u = f('DIVIDE', f('ADD', col,
                       f('ADD', inset, f('MULTIPLY', clamped_u, usable))),
                       float(columns))
            atlas_v = f('DIVIDE', f('ADD', row,
                       f('ADD', inset, f('MULTIPLY', clamped_v, usable))),
                       float(rows))
            uv = nodes.new('ShaderNodeCombineXYZ')
            links.new(atlas_u, uv.inputs['X'])
            links.new(atlas_v, uv.inputs['Y'])
            sample = nodes.new('ShaderNodeTexImage')
            sample.image = image
            sample.interpolation = 'Linear'
            sample.extension = 'CLIP'
            sample.label = 'Source atlas: axis %s, shared image' % 'XYZ'[axis]
            links.new(uv.outputs[0], sample.inputs['Vector'])
            weighted_alpha = f('MULTIPLY', weight,
                               f('MULTIPLY', valid, sample.outputs['Alpha']))
            weighted_alphas.append(weighted_alpha)
            rgb = nodes.new('ShaderNodeVectorMath')
            rgb.operation = 'SCALE'
            links.new(sample.outputs['Color'], rgb.inputs[0])
            links.new(weighted_alpha, rgb.inputs[3])
            weighted_colors.append(rgb.outputs[0])

        sum_alpha = f('ADD', weighted_alphas[0],
                      f('ADD', weighted_alphas[1], weighted_alphas[2]))
        sum_weight = f('ADD', raw_weights[0],
                       f('ADD', raw_weights[1], raw_weights[2]))
        alpha = f('DIVIDE', sum_alpha, f('MAXIMUM', sum_weight, 1e-8))
        add_color_01 = nodes.new('ShaderNodeVectorMath')
        add_color_01.operation = 'ADD'
        links.new(weighted_colors[0], add_color_01.inputs[0])
        links.new(weighted_colors[1], add_color_01.inputs[1])
        add_color_012 = nodes.new('ShaderNodeVectorMath')
        add_color_012.operation = 'ADD'
        links.new(add_color_01.outputs[0], add_color_012.inputs[0])
        links.new(weighted_colors[2], add_color_012.inputs[1])
        unpremultiply = nodes.new('ShaderNodeVectorMath')
        unpremultiply.operation = 'SCALE'
        links.new(add_color_012.outputs[0], unpremultiply.inputs[0])
        inverse_alpha = f('DIVIDE', 1.0, f('MAXIMUM', sum_alpha, 1e-8))
        links.new(inverse_alpha, unpremultiply.inputs[3])

        emission = nodes.new('ShaderNodeEmission')
        links.new(unpremultiply.outputs[0], emission.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emission.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_VIRTUAL3_POC'
        material['simplify_projection_method'] = 'VIRTUAL3'
        material['simplify_color_texture_nodes'] = 3
        material['simplify_projection_revision'] = 'CENTER_BLEND_1'
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise
