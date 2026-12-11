"""Real Suzanne EEVEE A/B: C1 capture-bin freeze vs periodic C2 azimuth.

Five genuine 128px capture views at 290, 300, 310, 320, 330 degrees. Compare
the EXACT same stationary color-only shell's three-frame motion around
310 degrees against the original scene mesh, on Bforartists 3.5.1 EEVEE.
This is a P0 local motion measurement, NOT full 360 or any P1 acceptance.
"""
from array import array
from pathlib import Path
import json
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame,temporary_render_scene
from simplify.orbit import orbit_basis,AZIMUTH_COUNT,VIEWS_PER_SOURCE
from simplify.atlas import make_atlas
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import (midpoint_visible_rgba_mae,
                                      motion_retention)

OUT=ROOT/'qa_orbit_bspline_suzanne'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=4
scene.render.resolution_x=64
scene.render.resolution_y=64
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='P0 motion Suzanne'
surface=bpy.data.materials.new('P0 source surface')
surface.use_nodes=True
surface.node_tree.nodes.get('Principled BSDF').inputs[
    'Base Color'].default_value=(.85,.78,.70,1.)
source.data.materials.append(surface)
for name,place,energy in (
        ('Key',(3,-4,5),650),('Fill',(-4,1,3),320)):
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.shape='DISK'
    light.size=2.
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=place
    obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
center,_,rotation=object_frame(source)
camdata=bpy.data.cameras.new('P0 spline Suzanne camera')
camdata.lens=55
camera=bpy.data.objects.new('P0 spline Suzanne camera',camdata)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
DISTANCE=8.
CAPTURE_RES=128
ELEV_INDEX=5  # +22.5 degrees; exact elevation atlas row
CAPTURE_AZ=(29,30,31,32,33)
angles=(309.5,310.,310.5)

def aim(angle):
    a=math.radians(angle)
    e=math.radians(22.5)
    right=Vector((-math.sin(a),math.cos(a),0.))
    out=Vector((math.cos(e)*math.cos(a),
                math.cos(e)*math.sin(a),math.sin(e)))
    up=out.cross(right)
    camera.location=center+out*DISTANCE
    camera.rotation_quaternion=Matrix(
        (right,up,out)).transposed().to_quaternion()
    bpy.context.view_layer.update()

def render(path):
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

def read_pixels(path):
    img=bpy.data.images.load(str(path),check_existing=False)
    try:
        values=array('f',[0.0])*(img.size[0]*img.size[1]*4)
        img.pixels.foreach_get(values)
        return values
    finally:
        bpy.data.images.remove(img)

def rgba8(values):
    return bytes(max(0,min(255,round(value*255))) for value in values)

aim(310.)
ref=[]
for angle in angles:
    aim(angle)
    path=OUT/('original_%.1f.png'%angle)
    render(path)
    ref.append(rgba8(read_pixels(path)))

# Genuine source beauty captures covering BOTH sides of the bin. Capture
# distance and FOV match the actual render camera, no fake RGB tiles.
span=2.*DISTANCE*math.tan(camdata.angle_x*.5)
captures={}
with tempfile.TemporaryDirectory(prefix='simplify_c2_suzanne_') as output:
    with temporary_render_scene(scene,CAPTURE_RES,4) as (capscene,capcam):
        capcam.data.type='PERSP'
        capcam.data.lens=camdata.lens
        capcam.data.sensor_fit=camdata.sensor_fit
        capcam.data.sensor_width=camdata.sensor_width
        capcam.data.sensor_height=camdata.sensor_height
        capcam.data.clip_start=.01
        capcam.data.clip_end=100.
        capscene.collection.objects.link(source)
        try:
            for index in CAPTURE_AZ:
                right,up,out=orbit_basis(rotation,index,ELEV_INDEX)
                capcam.location=center+out*DISTANCE
                capcam.rotation_euler=Matrix(
                    (right,up,out)).transposed().to_quaternion().to_euler()
                path=Path(output)/('capture_%d.png'%index)
                capscene.render.filepath=str(path)
                bpy.ops.render.render(scene=capscene.name,write_still=True)
                captures[index]=read_pixels(path)
        finally:
            capscene.collection.objects.unlink(source)

# Each triplet step uses four captures; the UNION across 310 is five.
# all other atlas tiles repeat nearest captured data as neutral placeholders
# and have zero weight at this exact elevation row.
tiles=[captures[31]]*VIEWS_PER_SOURCE
for index in CAPTURE_AZ:
    tiles[ELEV_INDEX*AZIMUTH_COUNT+index]=captures[index]
atlas=make_atlas(tiles,CAPTURE_RES)
source.hide_render=True
source.hide_set(True)
result={}
for kernel in ('C1','BSPLINE_AZ'):
    aim(310.)
    proxy=make_volumetric_proxy(
        source,(center,span,rotation),atlas,None,
        0,1,CAPTURE_RES,camera,'ORBIT_ENVELOPE',16,
        p0_angular_kernel=kernel)
    assert proxy.active_material['simplify_color_texture_nodes']==(
        4 if kernel=='C1' else 8)
    assert not proxy.constraints
    transform=tuple(tuple(row) for row in proxy.matrix_world)
    frames=[]
    for angle in angles:
        aim(angle)
        assert tuple(tuple(row) for row in proxy.matrix_world)==transform
        path=OUT/('%s_%.1f.png'%(kernel,angle))
        render(path)
        frames.append(rgba8(read_pixels(path)))
    motion_left=motion_retention(ref[0],ref[1],frames[0],frames[1])
    motion_right=motion_retention(ref[1],ref[2],frames[1],frames[2])
    score=midpoint_visible_rgba_mae(*frames)
    result[kernel]={
        'first_order_left':motion_left,
        'first_order_right':motion_right,
        'premultiplied_midpoint':score,
    }
    proxy.hide_render=True
    proxy.hide_set(True)

report={
    'test':'real Suzanne five-capture stationary-shell C2 vs C1',
    'engine':'BLENDER_EEVEE',
    'source_hidden_during_proxy':True,
    'capture_azimuth_indices':list(CAPTURE_AZ),
    'target_angles':list(angles),
    'original_midpoint':midpoint_visible_rgba_mae(*ref),
    'reference_trusted_motion':True,
    'p0_full_sphere_verified':False,
    'view_timing_verified':False,
    'results':result,
}
(OUT/'metrics.json').write_text(
    json.dumps(report,indent=2),encoding='utf-8')
print('P0_REAL_SUZANNE_C2_VS_C1',json.dumps(report,sort_keys=True),flush=True)
for record in result.values():
    for side in ('first_order_left','first_order_right'):
        assert record[side]['enough_reference_motion'],(
            'Real source barely changed; cannot evaluate candidate',record)
        assert record[side]['motion_ratio'] is not None
        assert math.isfinite(record[side]['motion_ratio'])
