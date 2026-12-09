"""Lightweight three-virtual-plane EEVEE research material.

Independent BCON26-inspired derivation, NOT Murphy's proprietary shader.
Three virtual projections precede ONE beauty-atlas lookup. No depth
marching, alpha-hole fallback, relighting/PBR or shader-driven billboard.
"""

import bpy

from .layout import atlas_grid
from .shader_math import MathGraph


def make_virtual_planes_material(image, anchor, source_rotation, source_index,
                                 source_count, resolution):
    """Select the nearest in-bounds virtual face in a source-normalized cube."""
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

        candidates = []
        for axis in range(3):
            dd = d[axis]
            negative_face = f('GREATER_THAN', dd, 0.0)
            outward = f('SUBTRACT', 1.0, f('MULTIPLY', 2.0, negative_face))
            safe = f('MULTIPLY', f('SIGN', f('ADD', dd, 1e-8)),
                              f('MAXIMUM', f('ABSOLUTE', dd), 1e-5))
            t = f('DIVIDE', f('SUBTRACT', f('MULTIPLY', .5, outward), p[axis]), safe)
            hit = [f('ADD', p[i], f('MULTIPLY', t, d[i])) for i in range(3)]
            if axis == 0:
                u = f('SUBTRACT', .5, f('MULTIPLY', outward, hit[2]))
                v = f('ADD', .5, hit[1])
            elif axis == 1:
                u = f('ADD', .5, hit[0])
                v = f('SUBTRACT', .5, f('MULTIPLY', outward, hit[2]))
            else:
                u = f('ADD', .5, f('MULTIPLY', outward, hit[0]))
                v = f('ADD', .5, hit[1])
            within_u = f('MULTIPLY', f('GREATER_THAN', u, -1e-6),
                        f('LESS_THAN', u, 1.000001))
            within_v = f('MULTIPLY', f('GREATER_THAN', v, -1e-6),
                        f('LESS_THAN', v, 1.000001))
            valid = f('MULTIPLY', f('GREATER_THAN', f('ABSOLUTE', dd), 1e-5),
                      f('MULTIPLY', within_u, within_v))
            masked_t = f('ADD', f('MULTIPLY', valid, t),
                         f('MULTIPLY', f('SUBTRACT', 1.0, valid), 1e6))
            face_index = f('ADD', 2.0 * axis, negative_face)
            candidates.append((u, v, masked_t, valid, face_index))

        (_, _, tx, vx, _), (_, _, ty, vy, _), (_, _, tz, vz, _) = candidates
        choose_x = f('MULTIPLY', vx,
            f('MULTIPLY', f('LESS_THAN', tx, f('ADD', ty, 1e-7)),
                            f('LESS_THAN', tx, f('ADD', tz, 1e-7))))
        choose_y = f('MULTIPLY', vy,
            f('MULTIPLY', f('SUBTRACT', 1.0, choose_x),
                            f('LESS_THAN', ty, f('ADD', tz, 1e-7))))
        choose_z = f('MULTIPLY', vz,
            f('SUBTRACT', f('SUBTRACT', 1.0, choose_x), choose_y))
        weights = (choose_x, choose_y, choose_z)

        def selected(index):
            parts = [f('MULTIPLY', w, candidate[index])
                     for w, candidate in zip(weights, candidates)]
            return f('ADD', parts[0], f('ADD', parts[1], parts[2]))

        source_u, source_v, face_index = selected(0), selected(1), selected(4)
        tile = f('ADD', 6 * source_index, face_index)
        columns, rows = atlas_grid(6 * source_count, resolution)
        col = f('MODULO', tile, float(columns))
        row = f('FLOOR', f('DIVIDE', tile, float(columns)))
        inset, usable = .5 / resolution, 1.0 - 1.0 / resolution
        atlas_u = f('DIVIDE', f('ADD', col,
                       f('ADD', inset, f('MULTIPLY', source_u, usable))),
                       float(columns))
        atlas_v = f('DIVIDE', f('ADD', row,
                       f('ADD', inset, f('MULTIPLY', source_v, usable))),
                       float(rows))
        uv = nodes.new('ShaderNodeCombineXYZ')
        links.new(atlas_u, uv.inputs['X'])
        links.new(atlas_v, uv.inputs['Y'])
        sample = nodes.new('ShaderNodeTexImage')
        sample.image = image
        sample.interpolation = 'Linear'
        sample.extension = 'CLIP'
        sample.label = 'One atlas lookup AFTER choosing virtual face'
        links.new(uv.outputs[0], sample.inputs['Vector'])

        visible = f('MAXIMUM', choose_x, f('MAXIMUM', choose_y, choose_z))
        alpha = f('MULTIPLY', visible, sample.outputs['Alpha'])
        emission = nodes.new('ShaderNodeEmission')
        links.new(sample.outputs['Color'], emission.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emission.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_VIRTUAL3_POC'
        material['simplify_projection_method'] = 'VIRTUAL3'
        material['simplify_color_texture_nodes'] = 1
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise
