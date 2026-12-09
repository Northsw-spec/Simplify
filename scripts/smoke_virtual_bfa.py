"""Target Bforartists 3.5.1 node-graph / minimal EEVEE creation smoke.

Run only with the actual Bforartists binary:
  bforartists -b --factory-startup --python-exit-code 1 --python scripts/smoke_virtual_bfa.py
This is structural T1, NOT a pixel-fidelity or full-orbit test.
"""
import pathlib
import sys
import tempfile

import bpy
from mathutils import Matrix

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from simplify.virtual_planes_nodes import make_virtual_planes_material
from simplify.layout import atlas_grid, FACES
from simplify.capture import face_camera_rotation
from simplify.projection import FACE_BASIS

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
resolution = 16  # atlas_grid's minimum supported tile size
columns, rows = atlas_grid(6, resolution)
image = bpy.data.images.new('Virtual3 Fixture',
                            width=columns * resolution,
                            height=rows * resolution, alpha=True)

# Distinct RGB fingerprint per face; each atlas tile has a constant color.
face_colors = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.),
               (1., 1., 0.), (0., 1., 1.), (1., 0., 1.))
width, height = image.size
pixel_data = [0.0] * (width * height * 4)
for face_index, color in enumerate(face_colors):
    x0 = (face_index % columns) * resolution
    y0 = (face_index // columns) * resolution
    for y in range(y0, y0 + resolution):
        for x in range(x0, x0 + resolution):
            at = 4 * (y * width + x)
            pixel_data[at:at+4] = (*color, 1.0)
image.pixels = pixel_data
anchor = bpy.data.objects.new('Virtual3 Reference', None)
scene.collection.objects.link(anchor)
mat = make_virtual_planes_material(image, anchor, Matrix.Identity(4).to_quaternion(), 0, 1, resolution)
textures = [node for node in mat.node_tree.nodes if node.type == 'TEX_IMAGE']
assert len(textures) == 3, 'Expected three color samplers of one shared atlas image'
assert all(node.image == image for node in textures)
assert mat['simplify_projection_method'] == 'VIRTUAL3'
assert len(mat.node_tree.links) > 0
mesh = bpy.data.meshes.new('Fixture Quad')
mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)],
                 [], [(0, 1, 2, 3)])
mesh.materials.append(mat)
quad = bpy.data.objects.new('Fixture Card', mesh)
scene.collection.objects.link(quad)
camera_data = bpy.data.cameras.new('Fixture Camera')
camera = bpy.data.objects.new('Fixture Camera', camera_data)
scene.collection.objects.link(camera)
camera.location = (0, 0, 4)
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 2
scene.camera = camera
track = quad.constraints.new('TRACK_TO')
track.target = camera
track.track_axis = 'TRACK_Z'
track.up_axis = 'UP_Y'
scene.render.resolution_x = 32
scene.render.resolution_y = 32
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

scene.render.film_transparent = True
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
identity = Matrix.Identity(4).to_quaternion()
with tempfile.TemporaryDirectory(prefix='simplify_virtual3_') as output:
    for index, face in enumerate(FACES):
        outward = FACE_BASIS[face][0]
        camera.location = tuple(4.0 * v for v in outward)
        camera.rotation_euler = face_camera_rotation(identity, face).to_euler()
        scene.render.filepath = str(pathlib.Path(output) / (face + '.png'))
        bpy.ops.render.render(write_still=True)
        result = bpy.data.images.load(scene.render.filepath, check_existing=False)
        try:
            w, h = result.size
            center = 4 * ((h//2) * w + (w//2))
            rgba = tuple(result.pixels[center + k] for k in range(4))
            assert rgba[3] > .5, (face, 'opaque center expected', rgba)
            assert all(abs(a-b) < .30 for a,b in zip(rgba[:3], face_colors[index])), (
                face, 'wrong virtual face / atlas color', rgba, face_colors[index])
        finally:
            bpy.data.images.remove(result)

# Integration exercise: full public Generate/Restore path and asset ownership.
import simplify
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.mesh.primitive_cube_add()
source = bpy.context.object
source.name = 'Virtual3 Generate Restore Fixture'
source.hide_render = False
source.hide_set(False)
simplify.register()
try:
    settings = scene.simplify_settings
    settings.geometry_mode = 'VIRTUAL3'
    settings.tile_resolution = '128'
    settings.render_samples = 8
    settings.warn_thin_features = False
    settings.abort_on_thin_risk = False
    camera.location = (4, -5, 3)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    assert bpy.ops.simplify.generate() == {'FINISHED'}
    proxy = bpy.context.view_layer.objects.active
    assert proxy.get('simplify_kind') == 'SINGLE_VIRTUAL3_POC'
    assert proxy.get('simplify_projection_method') == 'VIRTUAL3'
    assert source.hide_render and source.hide_get()
    assert len([node for node in proxy.active_material.node_tree.nodes
                if node.type == 'TEX_IMAGE']) == 3
    assert proxy.get('simplify_depth_layers', -1) == 0
    assert bpy.ops.simplify.restore() == {'FINISHED'}
    assert not source.hide_render and not source.hide_get()
    assert not any(obj.get('simplify_owned_anchor') for obj in bpy.data.objects)
    assert not any(img.get('simplify_owned_atlas') for img in bpy.data.images)
finally:
    simplify.unregister()

print('SIMPLIFY_VIRTUAL3_SMOKE_OK — six EEVEE colors + Generate/Restore')
