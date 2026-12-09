"""Four-view, six-color, rotated nonuniform sphere (known failing case).

Run with Bforartists AppImage (after extracting), from repository root:
  SIMPLIFY_VISUAL_OUTPUT=/tmp/simplify_visual \
  /path/to/AppRun -b --factory-startup --python-exit-code 1 \
  --python scripts/visual_bfa.py

Saves original_*.png, single_*.png and single_saved.blend in output dir.
This fixture currently exhibits duplicate/disconnected face silhouettes in Single mode. Inspect/compare rather than treating a script exit zero as visual PASS.
"""
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import simplify

out = Path(os.environ.get('SIMPLIFY_VISUAL_OUTPUT', str(REPO / 'visual_output')))
out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 360
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'Medium High Contrast'
scene.camera = None

colors = {
    'X+': (.9, .07, .04, 1),
    'X-': (.06, .8, .07, 1),
    'Y+': (.04, .2, .9, 1),
    'Y-': (.95, .8, .03, 1),
    'Z+': (.9, .13, .7, 1),
    'Z-': (.04, .8, .8, 1),
}
material_by_label = {}
for label, color in colors.items():
    material = bpy.data.materials.new('SimplifyTest ' + label)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = color
    output = nodes.new('ShaderNodeOutputMaterial')
    material.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
    material_by_label[label] = material

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12)
source = bpy.context.object
source.scale = (1.0, 0.65, 1.3)
source.rotation_euler = (0.2, 0.4, 0.3)
source.name = 'OriginalSphere'
for label in colors:
    source.data.materials.append(material_by_label[label])
for face in source.data.polygons:
    normal = face.normal
    index = max(range(3), key=lambda axis: abs(normal[axis]))
    sign = '+' if normal[index] > 0 else '-'
    face.material_index = list(colors).index('XYZ'[index] + sign)

camera_data = bpy.data.cameras.new('GoldenCamera')
camera = bpy.data.objects.new('GoldenCamera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = 'PERSP'
camera.data.lens = 48

angles = {
    'diagonal': (5, -6, 4),
    'reverse': (-5, 5, 4),
    'above': (0, 0, 7),
    'side': (0, -7, .7),
}

def set_camera(coords):
    camera.location = coords
    camera.rotation_euler = (-Vector(coords)).to_track_quat('-Z', 'Y').to_euler()

def render(name):
    scene.render.filepath = str(out / (name + '.png'))
    bpy.ops.render.render(write_still=True)
    assert (out / (name + '.png')).exists()

simplify.register()
try:
    for label, coords in angles.items():
        set_camera(coords)
        render('original_' + label)

    bpy.ops.object.select_all(action='DESELECT')
    source.select_set(True)
    bpy.context.view_layer.objects.active = source
    settings = scene.simplify_settings
    settings.geometry_mode = 'SINGLE'
    settings.tile_resolution = '128'
    settings.render_samples = 8
    settings.depth_quality = 'CUSTOM'
    settings.depth_steps = int(os.environ.get('SIMPLIFY_DEPTH_STEPS', '32'))
    settings.depth_refine_steps = int(os.environ.get('SIMPLIFY_REFINE_STEPS', '3'))
    settings.multiview_steps = int(os.environ.get('SIMPLIFY_MULTIVIEW_STEPS', '0'))
    settings.capture_secondary_depth = os.environ.get('SIMPLIFY_CAPTURE_SECONDARY_DEPTH', '0') == '1'
    settings.use_layered_visibility = os.environ.get('SIMPLIFY_LAYER_VISIBILITY', '0') == '1'
    set_camera(angles['diagonal'])
    assert bpy.ops.simplify.generate() == {'FINISHED'}
    proxy = bpy.context.view_layer.objects.active
    assert proxy.get('simplify_kind') == 'SINGLE_RAYBOX_POC'
    assert len(proxy.data.polygons) == 1
    for label, coords in angles.items():
        set_camera(coords)
        render('single_' + label)

    blend = out / 'single_saved.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    assert blend.exists()
    print('SIMPLIFY_VISUAL_RENDER_OK', out)
finally:
    simplify.unregister()
