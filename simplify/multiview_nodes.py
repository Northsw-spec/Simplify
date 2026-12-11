"""Experimental EEVEE multi-view consistency correction after primary depth hit.

Fixed-cost optional post-pass: at the candidate ray hit, compare inward depth
against three orthographic first-hit depth fields and advance to the maximum
positive deficit. Camera-grazing axes and missing projection pixels are
ignored. This is NOT multilayer reprojection or exact surface fusion.
"""
from .layout import atlas_grid


def correct_multiview_depth(nodes, links, f, madd,
                            source_components, ray_components, camera_components,
                            depth_image, source_index, source_count, resolution,
                            first_t, leave, iterations, bias=0.007):
    """Return adjusted ray parameter and number of added texture nodes."""
    if not 1 <= iterations <= 4:
        raise ValueError('Experimental multiview iterations must be 1..4')
    columns, rows = atlas_grid(source_count * 6, resolution)
    inset = .5 / resolution
    spread = 1.0 - 2*inset
    axes = []
    p, d = source_components, ray_components
    for i in range(3):
        camera = camera_components[i]
        sign = f('SIGN', f('ADD', camera, 1e-7))
        active = f('GREATER_THAN', f('ABSOLUTE', camera), .30)
        if i == 0:
            u0 = f('SUBTRACT', .5, f('MULTIPLY', sign, p[2]))
            du = f('MULTIPLY', -1, f('MULTIPLY', sign, d[2]))
            v0 = f('ADD', .5, p[1])
            dv = d[1]
        elif i == 1:
            u0 = f('ADD', .5, p[0])
            du = d[0]
            v0 = f('SUBTRACT', .5, f('MULTIPLY', sign, p[2]))
            dv = f('MULTIPLY', -1, f('MULTIPLY', sign, d[2]))
        else:
            u0 = f('ADD', .5, f('MULTIPLY', sign, p[0]))
            du = f('MULTIPLY', sign, d[0])
            v0 = f('ADD', .5, p[1])
            dv = d[1]
        face = f('ADD', source_index * 6 + i * 2,
                 f('LESS_THAN', camera, 0))
        col = f('MODULO', face, float(columns))
        row = f('FLOOR', f('DIVIDE', face, float(columns)))
        au0 = f('DIVIDE', f('ADD', col,
                   f('ADD', inset, f('MULTIPLY', u0, spread))), float(columns))
        av0 = f('DIVIDE', f('ADD', row,
                   f('ADD', inset, f('MULTIPLY', v0, spread))), float(rows))
        aus = f('MULTIPLY', du, spread / float(columns))
        avs = f('MULTIPLY', dv, spread / float(rows))
        z0 = f('SUBTRACT', .5, f('MULTIPLY', sign, p[i]))
        zs = f('MULTIPLY', -1, f('MULTIPLY', sign, d[i]))
        speed = f('MAXIMUM', zs, .05)
        forward = f('GREATER_THAN', zs, .05)
        axes.append((active, forward, u0, du, v0, dv,
                     au0, aus, av0, avs, z0, zs, speed))

    count = 0
    for step in range(iterations):
        corrections = []
        for axis, (active, forward, u0, du, v0, dv, au0, aus,
                   av0, avs, z0, zs, speed) in enumerate(axes):
            u = madd(du, first_t, u0)
            v = madd(dv, first_t, v0)
            atlas_u = madd(aus, first_t, au0)
            atlas_v = madd(avs, first_t, av0)
            vector = nodes.new('ShaderNodeCombineXYZ')
            links.new(atlas_u, vector.inputs['X'])
            links.new(atlas_v, vector.inputs['Y'])
            sample = nodes.new('ShaderNodeTexImage')
            sample.image = depth_image
            sample.interpolation = 'Linear'
            sample.extension = 'CLIP'
            sample.label = 'Multiview %s iter %d' % ('XYZ'[axis], step)
            links.new(vector.outputs['Vector'], sample.inputs['Vector'])
            rgb = nodes.new('ShaderNodeSeparateRGB')
            links.new(sample.outputs['Color'], rgb.inputs['Image'])
            z = madd(zs, first_t, z0)
            deficit = f('MAXIMUM', 0.0,
                        f('SUBTRACT', f('SUBTRACT', rgb.outputs['R'], z), bias))
            in_uv = f('MULTIPLY',
                      f('MULTIPLY', f('GREATER_THAN', u, 0),
                                   f('LESS_THAN', u, 1)),
                      f('MULTIPLY', f('GREATER_THAN', v, 0),
                                   f('LESS_THAN', v, 1)))
            used = f('MULTIPLY', f('MULTIPLY', active, forward),
                     f('MULTIPLY',
                       f('GREATER_THAN', sample.outputs['Alpha'], .5), in_uv))
            correction = f('MULTIPLY', used, f('DIVIDE', deficit, speed))
            corrections.append(correction)
            count += 1
        dt = f('MAXIMUM', corrections[0],
               f('MAXIMUM', corrections[1], corrections[2]))
        first_t = f('MINIMUM', leave, f('ADD', first_t, dt))
    return first_t, count
