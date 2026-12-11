"""Bforartists 3.5.1: original lighting and color management are copied, not altered."""

import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.capture import temporary_render_scene, capture_sources

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=-.25
scene.view_settings.gamma=1.2
scene.render.film_transparent=True
light_data=bpy.data.lights.new('Artist area key','AREA')
light_data.energy=913.0
light_data.color=(.5,.75,1.0)
light=bpy.data.objects.new('Artist area key',light_data)
scene.collection.objects.link(light)
light.location=(4,-3,6)
light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
light_before=light.matrix_world.copy()
energy=light_data.energy
color=tuple(light_data.color)
orig_scene_count=len(bpy.data.scenes)
orig_objects_count=len(bpy.data.objects)

with temporary_render_scene(scene,32,8) as (tmp,camera):
    assert tmp.render.engine=='BLENDER_EEVEE'
    assert set(o for o in tmp.objects if o.type=='LIGHT') == set(o for o in scene.objects if o.type=='LIGHT' and not o.hide_render)
    assert tuple(light_data.color)==color
    assert light_data.energy==energy
    assert tmp.view_settings.look==scene.view_settings.look
    assert tmp.view_settings.view_transform==scene.view_settings.view_transform
    assert tmp.view_settings.gamma==scene.view_settings.gamma
    assert tmp.view_settings.exposure==scene.view_settings.exposure
    assert camera.type=='CAMERA'
assert len(bpy.data.scenes)==orig_scene_count
assert len(bpy.data.objects)==orig_objects_count
assert all(abs(a-b)<1e-6 for row_a,row_b in zip(light.matrix_world,light_before) for a,b in zip(row_a,row_b))
assert scene.objects.get(light.name) == light
assert light_data.energy==energy and tuple(light_data.color)==color

bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='Capture_Source'
mat=bpy.data.materials.new('Capture_Material')
mat.use_nodes=True
source.data.materials.append(mat)
source_matrix=source.matrix_world.copy()
orig_scene_count=len(bpy.data.scenes)
tiles,frames=capture_sources(bpy.context,[source],32,8)
assert len(tiles)==6 and len(frames)==1
assert len(tiles[0])==32*32*4
assert scene.objects.get(light.name) == light and scene.objects.get(source.name)==source
assert len(bpy.data.scenes)==orig_scene_count
assert source.matrix_world==source_matrix
assert tuple(light_data.color)==color and light_data.energy==energy
print('SIMPLIFY_SCENE_LIGHT_CAPTURE_OK',len(tiles),flush=True)

# A source scene with no light must not receive invented fill lights.
lights=[o for o in scene.objects if o.type=='LIGHT']
flags=[o.hide_render for o in lights]
for o in lights: o.hide_render=True
try:
    with temporary_render_scene(scene,32,8) as (tmp,camera):
        assert not any(obj.type=='LIGHT' for obj in tmp.objects)
finally:
    for o,flag in zip(lights,flags): o.hide_render=flag
print('SIMPLIFY_NO_SYNTHETIC_LIGHTS_OK',flush=True)
