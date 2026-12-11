"""Three intersecting cards, each with a front and rear atlas projection.

This explicit three-card geometry is a deliberately bounded prototype of the
conference add-on's *physical* tri-planar mode. It is not yet a volumetric
single-plane shader, ray-marched depth impostor or pixel-exact recreation.
"""

import bpy
from mathutils import Vector

from .capture import face_orientation
from .layout import FACES, atlas_uv

UV_FRONT = "SIM_UV_FRONT"
UV_BACK = "SIM_UV_BACK"


def make_material(image):
    material = bpy.data.materials.new("Simplify Shared Atlas")
    material.use_nodes = True
    material.blend_method = 'CLIP'
    material.alpha_threshold = 0.12
    material.use_backface_culling = False
    material['simplify_mode'] = 'TRIPLANAR_PROTOTYPE'
    nodes = material.node_tree.nodes
    nodes.clear()
    links = material.node_tree.links

    front = nodes.new('ShaderNodeUVMap')
    front.uv_map = UV_FRONT
    front.label = 'Atlas UV: front side of each card'
    front.location = (-700, 160)
    back = nodes.new('ShaderNodeUVMap')
    back.uv_map = UV_BACK
    back.label = 'Atlas UV: reverse side of each card'
    back.location = (-700, -20)
    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-700, -230)
    mux = nodes.new('ShaderNodeMixRGB')
    mux.blend_type = 'MIX'
    mux.label = 'Switch atlas UV on backfacing card'
    mux.location = (-420, 80)
    links.new(geom.outputs['Backfacing'], mux.inputs[0])
    links.new(front.outputs['UV'], mux.inputs[1])
    links.new(back.outputs['UV'], mux.inputs[2])

    image_node = nodes.new('ShaderNodeTexImage')
    image_node.image = image
    image_node.extension = 'CLIP'
    image_node.interpolation = 'Linear'
    image_node.label = 'Six-view packed color/alpha atlas'
    image_node.location = (-150, 100)
    links.new(mux.outputs['Color'], image_node.inputs['Vector'])

    # Captures already contain EEVEE beauty lighting. Principled doubles the
    # lighting and darkens / specularly distorts crossing atlas cards.
    emission = nodes.new('ShaderNodeEmission')
    emission.location = (140, 80)
    links.new(image_node.outputs['Color'], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(image_node.outputs['Alpha'], mix.inputs[0])
    links.new(transparent.outputs['BSDF'], mix.inputs[1])
    links.new(emission.outputs['Emission'], mix.inputs[2])
    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (500, 80)
    links.new(mix.outputs[0], output.inputs['Surface'])
    return material


def make_proxy(source, frame, material, source_index, source_count, resolution):
    """Create three quads, with individual front/back UV mappings into one atlas."""
    center, side, rotation = frame
    matrix = source.matrix_world.copy()
    inverse_matrix = matrix.inverted_safe()
    verts = []
    faces = []
    uv_faces_front = []
    uv_faces_back = []

    # Each quad has two views, giving all six capture directions with 3 polygons.
    for pos_name, neg_name in (("POS_X", "NEG_X"),
                               ("POS_Y", "NEG_Y"),
                               ("POS_Z", "NEG_Z")):
        right, up, _ = face_orientation(rotation, pos_name)
        back_right, back_up, _ = face_orientation(rotation, neg_name)
        local_quad = []
        front_uv = []
        back_uv = []
        for x, y in ((-0.5, -0.5), (0.5, -0.5),
                     (0.5, 0.5), (-0.5, 0.5)):
            world = center + side * (x * right + y * up)
            local_quad.append(inverse_matrix @ world)
            rel = world - center
            uf = 0.5 + rel.dot(right) / side
            vf = 0.5 + rel.dot(up) / side
            ub = 0.5 + rel.dot(back_right) / side
            vb = 0.5 + rel.dot(back_up) / side
            front_index = source_index * 6 + FACES.index(pos_name)
            back_index = source_index * 6 + FACES.index(neg_name)
            front_uv.append(atlas_uv(uf, vf, front_index, source_count * 6, resolution))
            back_uv.append(atlas_uv(ub, vb, back_index, source_count * 6, resolution))
        offset = len(verts)
        verts.extend(tuple(v) for v in local_quad)
        faces.append((offset, offset + 1, offset + 2, offset + 3))
        uv_faces_front.append(front_uv)
        uv_faces_back.append(back_uv)

    mesh = bpy.data.meshes.new("Simplify Cards " + source.name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv_front = mesh.uv_layers.new(name=UV_FRONT)
    uv_back = mesh.uv_layers.new(name=UV_BACK)
    for face_number, polygon in enumerate(mesh.polygons):
        for vertex_number, loop_index in enumerate(polygon.loop_indices):
            uv_front.data[loop_index].uv = uv_faces_front[face_number][vertex_number]
            uv_back.data[loop_index].uv = uv_faces_back[face_number][vertex_number]

    mesh.materials.append(material)
    proxy = bpy.data.objects.new("Simplify_" + source.name, mesh)
    target_collection = source.users_collection[0] if source.users_collection else bpy.context.collection
    target_collection.objects.link(proxy)
    proxy.matrix_world = matrix
    proxy['simplify_source'] = source.name
    proxy['simplify_kind'] = 'TRIPLANAR_PROTOTYPE'
    proxy['simplify_version'] = '0.1.0'
    return proxy
