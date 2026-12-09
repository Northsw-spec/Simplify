"""Experimental ONE physical card / six-face perspective ray-box shader.

This independently derived node construction is deliberately a proof of
concept, not a reconstruction of Thomas Murphy's undisclosed full material.
The material implements a camera ray vs. virtual cube with a single Image
Texture node, changing face and per-pixel UV as the camera moves.

The proxy uses a TRACK_TO camera constraint, while a separate persistent
empty is the source-space frame.  This decouples capture coordinates from
billboard rotation.  A separate material is required for each source at this
stage; materials all reference the SAME shared atlas image.  Joining these
single-card objects is intentionally unsupported until per-object shader
metadata and space transforms work on joined meshes.
"""

import bpy
from mathutils import Matrix, Vector

from .layout import atlas_grid


def _matmul(a, b):
    return a @ b


def _operation(nodes, links, operation, a, b=None, label=None):
    node = nodes.new('ShaderNodeMath')
    node.operation = operation
    if label:
        node.label = label
    for index, value in enumerate((a, b)):
        if value is None:
            continue
        if isinstance(value, (int, float)):
            node.inputs[index].default_value = float(value)
        else:
            links.new(value, node.inputs[index])
    return node.outputs[0]


def _voperation(nodes, links, operation, a, b=None):
    node = nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    for index, val in enumerate((a, b)):
        if val is None:
            continue
        if isinstance(val, (tuple, list, Vector)):
            node.inputs[index].default_value = val
        else:
            links.new(val, node.inputs[index])
    return node.outputs[0]


def make_volumetric_material(image, anchor, source_rotation, source_index,
                             source_count, resolution):
    """Produce six-face virtual box intersection and single color/alpha lookup.

    P := source-frame fragment position (Object from anchor); incoming :=
    camera-to-fragment direction rotated back to source axes; entry side is
    the near slab along that incoming line.  In contrast to ordinary flipbooks,
    each fragment has its own perspective-correct intersection/UV position.
    """
    material = bpy.data.materials.new('Simplify Volumetric %03d' % source_index)
    material.use_nodes = True
    material.blend_method = 'CLIP'
    material.alpha_threshold = 0.12
    material.use_backface_culling = False
    try:
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        nodes.clear()

        def f(op, a, b=None, label=None):
            return _operation(nodes, links, op, a, b, label)

        texcoords = nodes.new('ShaderNodeTexCoord')
        texcoords.object = anchor
        texcoords.label = 'Stable source frame; never rotates with billboard'
        geom = nodes.new('ShaderNodeNewGeometry')
        geom.label = 'Camera to pixel incoming ray (world space)'
        rotate = nodes.new('ShaderNodeVectorRotate')
        rotate.rotation_type = 'EULER_XYZ'
        rotate.inputs['Rotation'].default_value = source_rotation.inverted().to_euler()
        # Geometry Incoming points towards the viewer in this Bforartists AppImage.
        # The slab intersection expects a camera-to-surface ray, so reverse it.
        incoming_ray = nodes.new('ShaderNodeVectorMath')
        incoming_ray.operation = 'SCALE'
        links.new(geom.outputs['Incoming'], incoming_ray.inputs[0])
        incoming_ray.inputs[3].default_value = -1.0
        links.new(incoming_ray.outputs[0], rotate.inputs['Vector'])
        direction = nodes.new('ShaderNodeVectorMath')
        direction.operation = 'NORMALIZE'
        links.new(rotate.outputs['Vector'], direction.inputs[0])

        p = nodes.new('ShaderNodeSeparateXYZ')
        d = nodes.new('ShaderNodeSeparateXYZ')
        links.new(texcoords.outputs['Object'], p.inputs['Vector'])
        links.new(direction.outputs['Vector'], d.inputs['Vector'])

        near, far, signed_positive, signed_dir = [], [], [], []
        for axis in 'XYZ':
            pp = p.outputs[axis]
            dd = d.outputs[axis]
            positive = f('GREATER_THAN', dd, 0.0)
            signed_positive.append(positive)
            sign = f('SIGN', f('ADD', dd, 1e-8))
            signed_dir.append(sign)
            safe = f('MULTIPLY', sign, f('MAXIMUM', f('ABSOLUTE', dd), 1e-5))
            lo = f('DIVIDE', f('SUBTRACT', -0.5, pp), safe)
            hi = f('DIVIDE', f('SUBTRACT', +0.5, pp), safe)
            near.append(f('MINIMUM', lo, hi))
            far.append(f('MAXIMUM', lo, hi))

        enter = f('MAXIMUM', f('MAXIMUM', near[0], near[1]), near[2])
        leave = f('MINIMUM', f('MINIMUM', far[0], far[1]), far[2])
        # Tangential contact at a pixel is clipped to avoid numerical flicker.
        valid = f('GREATER_THAN', leave, f('ADD', enter, 1e-6),
                  label='Cube slab interval not empty')

        # First face is the axis with the largest near t. On ties, X then Y.
        choose_x = f('MULTIPLY',
                     f('GREATER_THAN', near[0], f('SUBTRACT', near[1], 1e-6)),
                     f('GREATER_THAN', near[0], f('SUBTRACT', near[2], 1e-6)))
        choose_y = f('MULTIPLY', f('SUBTRACT', 1.0, choose_x),
                     f('GREATER_THAN', near[1], f('SUBTRACT', near[2], 1e-6)))
        choose_z = f('SUBTRACT', f('SUBTRACT', 1.0, choose_x), choose_y)

        # Hit = P + enter * direction in source-space normalized cube units.
        scaled = nodes.new('ShaderNodeVectorMath')
        scaled.operation = 'SCALE'
        links.new(direction.outputs['Vector'], scaled.inputs[0])
        links.new(enter, scaled.inputs[3])
        hit = _voperation(nodes, links, 'ADD', texcoords.outputs['Object'],
                          scaled.outputs[0])
        h = nodes.new('ShaderNodeSeparateXYZ')
        links.new(hit, h.inputs['Vector'])
        x, y, z = (h.outputs[axis] for axis in 'XYZ')

        # Coordinates consistent with projection.FACE_BASIS and capture axes:
        # X: u=.5+sign(dx)*z, v=.5+y
        # Y: u=.5+x, v=.5+sign(dy)*z
        # Z: u=.5-sign(dz)*x, v=.5+y
        projected_u = f('ADD', 0.5,
            f('ADD',
                f('MULTIPLY', choose_x, f('MULTIPLY', signed_dir[0], z)),
                f('SUBTRACT',
                    f('MULTIPLY', choose_y, x),
                    f('MULTIPLY', choose_z, f('MULTIPLY', signed_dir[2], x)))))
        projected_v = f('ADD', 0.5,
            f('ADD',
                f('MULTIPLY', f('ADD', choose_x, choose_z), y),
                f('MULTIPLY', choose_y, f('MULTIPLY', signed_dir[1], z))))

        # Face indices fixed: POS_X 0, NEG_X 1, POS_Y 2, NEG_Y 3,
        #                     POS_Z 4, NEG_Z 5.
        chosen_face = f('ADD',
            f('ADD',
                f('MULTIPLY', choose_x, signed_positive[0]),
                f('MULTIPLY', choose_y, f('ADD', 2, signed_positive[1]))),
            f('MULTIPLY', choose_z, f('ADD', 4, signed_positive[2])))
        tile = f('ADD', source_index * 6, chosen_face)
        columns, rows = atlas_grid(source_count * 6, resolution)
        tile_col = f('MODULO', tile, float(columns))
        tile_row = f('FLOOR', f('DIVIDE', tile, float(columns)))
        inset = 0.5 / resolution
        width = 1.0 - 2.0 * inset
        atlas_u = f('DIVIDE', f('ADD', tile_col,
                           f('ADD', inset, f('MULTIPLY', projected_u, width))),
                    float(columns))
        atlas_v = f('DIVIDE', f('ADD', tile_row,
                           f('ADD', inset, f('MULTIPLY', projected_v, width))),
                    float(rows))
        uv = nodes.new('ShaderNodeCombineXYZ')
        links.new(atlas_u, uv.inputs['X'])
        links.new(atlas_v, uv.inputs['Y'])

        image_node = nodes.new('ShaderNodeTexImage')
        image_node.image = image
        image_node.interpolation = 'Linear'
        image_node.extension = 'CLIP'
        image_node.label = 'ONE color/alpha atlas lookup for six candidate faces'
        links.new(uv.outputs['Vector'], image_node.inputs['Vector'])

        # Captures currently store illuminated EEVEE beauty colors, not separate
        # albedo/PBR channels. Re-lighting through Principled double-darkens.
        # Use unlit emission until semantic PBR capture is implemented.
        emissive = nodes.new('ShaderNodeEmission')
        emissive.label = 'Display captured beauty colors without re-lighting'
        links.new(image_node.outputs['Color'], emissive.inputs['Color'])
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        alpha = f('MULTIPLY', image_node.outputs['Alpha'], valid)
        mixed = nodes.new('ShaderNodeMixShader')
        links.new(alpha, mixed.inputs[0])
        links.new(transparent.outputs['BSDF'], mixed.inputs[1])
        links.new(emissive.outputs['Emission'], mixed.inputs[2])
        output = nodes.new('ShaderNodeOutputMaterial')
        links.new(mixed.outputs[0], output.inputs['Surface'])
        material['simplify_mode'] = 'SINGLE_RAYBOX_POC'
        return material
    except Exception:
        bpy.data.materials.remove(material)
        raise


def make_volumetric_proxy(source, frame, image, source_index, source_count,
                          resolution, camera):
    """Return a camera-facing single quad with independent capture-frame empty."""
    center, side, rotation = frame
    matrix = Matrix.Translation(center) @ rotation.to_matrix().to_4x4()
    uniform = Matrix.Diagonal((side, side, side, 1.0))
    anchor = None
    mesh = None
    material = None
    proxy = None
    try:
        anchor = bpy.data.objects.new('Simplify_Reference_' + source.name, None)
        source_collection = source.users_collection[0] if source.users_collection else bpy.context.collection
        source_collection.objects.link(anchor)
        anchor.matrix_world = matrix @ uniform
        anchor['simplify_owned_anchor'] = True
        anchor.empty_display_size = 0.05
        anchor.hide_render = True
        anchor.hide_set(True)

        material = make_volumetric_material(image, anchor, rotation,
                                            source_index, source_count, resolution)
        mesh = bpy.data.meshes.new('Simplify_SinglePlane_' + source.name)
        # Full side >= sqrt(3)*cuboid width so all corner rays may intersect.
        mesh.from_pydata([(-1, -1, 0), (1, -1, 0),
                          (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        mesh.materials.append(material)
        proxy = bpy.data.objects.new('Simplify_' + source.name, mesh)
        source_collection.objects.link(proxy)
        proxy.matrix_world = matrix @ uniform
        track = proxy.constraints.new('TRACK_TO')
        track.name = 'Simplify: face bake camera'
        track.target = camera
        track.track_axis = 'TRACK_Z'
        track.up_axis = 'UP_Y'
        proxy['simplify_anchor'] = anchor.name
        proxy['simplify_source'] = source.name
        proxy['simplify_kind'] = 'SINGLE_RAYBOX_POC'
        proxy['simplify_version'] = '0.2.0'
        return proxy
    except Exception:
        if proxy is not None:
            bpy.data.objects.remove(proxy, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        if material is not None and material.users == 0:
            bpy.data.materials.remove(material)
        if anchor is not None:
            bpy.data.objects.remove(anchor, do_unlink=True)
        raise
