"""MANUAL exhaustive P0 angular falsification against genuine Suzanne EEVEE.

Unlike the earlier full-p0 card test, the target here is the STATIC shell
with 324 real-view atlas entries (254 unique captures, 70 reused polar
tiles) and optional real BVH-baked XYZ correspondence. This tests *render
camera* angular/zoom paths, NOT interactive VIEW_3D redraw timing.
No automatic release acceptance is implied by any numeric score.

Run only by explicit opt-in in Bforartists 3.5.1:
  bforartists -b --factory-startup --python-exit-code 1 \
    --python scripts/qa_orbit_fullsphere_suzanne_bfa.py
Environment knobs:
  SIMPLIFY_FULLSPHERE_DENSE=1        all 36 bins at 7 nonpolar elevations
  SIMPLIFY_FULLSPHERE_MODE=ORBIT_XYZ_ENVELOPE or ORBIT_ENVELOPE
  SIMPLIFY_FULLSPHERE_CAPTURE_RES=16..128
  SIMPLIFY_FULLSPHERE_OUTPUT_RES=32..256
  SIMPLIFY_FULLSPHERE_MAX_RENDERED_FRAMES=600 (raise explicitly for dense)
Output: qa_orbit_fullsphere/metrics.json.
"""
from array import array
from pathlib import Path
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame
from simplify.orbit import (capture_orbit_sources, AZIMUTH_COUNT,
                            ELEVATION_COUNT)
from simplify.baked_correspondence import bake_orbit_position_sources
from simplify.atlas import make_atlas
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import (midpoint_visible_rgba_mae,
                                      motion_retention)

def env_int(name,default,lo,hi):
    value=int(os.environ.get(name,str(default)))
    if not lo<=value<=hi:
        raise ValueError('%s outside %d..%d'%(name,lo,hi))
    return value

DENSE=os.environ.get('SIMPLIFY_FULLSPHERE_DENSE','0')=='1'
MODE=os.environ.get('SIMPLIFY_FULLSPHERE_MODE','ORBIT_XYZ_ENVELOPE')
if MODE not in {'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}:
    raise ValueError('Only static ray-envelope P0 variants may be tested')
CAPTURE_RES=env_int('SIMPLIFY_FULLSPHERE_CAPTURE_RES',16,16,128)
OUTPUT_RES=env_int('SIMPLIFY_FULLSPHERE_OUTPUT_RES',64,32,256)
SAMPLES=env_int('SIMPLIFY_FULLSPHERE_SAMPLES',4,1,32)
MAX_FRAMES=env_int('SIMPLIFY_FULLSPHERE_MAX_RENDERED_FRAMES',600,50,10000)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=SAMPLES
scene.render.resolution_x=OUTPUT_RES
scene.render.resolution_y=OUTPUT_RES
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='P0 full-sphere original Suzanne'
material=bpy.data.materials.new('P0 original matte')
material.use_nodes=True
material.node_tree.nodes.get('Principled BSDF').inputs[
    'Base Color'].default_value=(.85,.78,.70,1.)
source.data.materials.append(material)
for name,location,energy in (
    ('Key',(3,-4,5),650),('Fill',(-4,1,3),320)):
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.shape='DISK'
    light.size=2.
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=location
    obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
center,_,rotation=object_frame(source)
camera_data=bpy.data.cameras.new('P0 full-sphere render camera')
camera_data.lens=55.
camera_data.clip_start=.01
camera_data.clip_end=100.
camera=bpy.data.objects.new('P0 full-sphere render camera',camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
DISTANCE=8.

def sphere(a,e,d=DISTANCE):
    a,e=math.radians(a),math.radians(e)
    outward=Vector((math.cos(e)*math.cos(a),
                    math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    return (outward*d,outward,right)

def pole_cross(a,t,sign):
    az=math.radians(a)
    angle=math.radians(t)
    tangent=Vector((math.cos(az),math.sin(az),0.))
    right=Vector((-math.sin(az),math.cos(az),0.))
    outward=tangent*math.sin(angle)+Vector((0.,0.,sign))*math.cos(angle)
    return (outward*DISTANCE,outward,right)

def pole_roll(t,sign):
    angle=math.radians(t)
    outward=Vector((0.,0.,sign))
    right=Vector((math.cos(angle),sign*math.sin(angle),0.))
    return (outward*DISTANCE,outward,right)

def axial_distance(d):
    return ((d,0.,0.),(1.,0.,0.),(0.,1.,0.))

def aimed(position):
    camera.location=center+Vector(position[0])
    out=Vector(position[1]).normalized()
    right=Vector(position[2]).normalized()
    up=out.cross(right).normalized()
    camera.rotation_quaternion=Matrix((right,up,out)).transposed().to_quaternion()
    bpy.context.view_layer.update()

tracks={}
azimuth_bins=range(36) if DENSE else (0,1,9,18,27,35)
nonpolar_elevations=range(1,8) if DENSE else (1,3,5,7)
for eidx in nonpolar_elevations:
    elevation=-90.+eidx*180./(ELEVATION_COUNT-1)
    for i in azimuth_bins:
        az=i*360./AZIMUTH_COUNT
        tracks['az_e%d_i%02d'%(eidx,i)]=tuple(
            sphere(az+d,elevation) for d in (-.2,0.,.2))
for az in (range(0,360,45) if DENSE else (0,90,180,270)):
    for eidx in (range(1,8) if DENSE else (2,4,6)):
        elevation=-90.+eidx*180./(ELEVATION_COUNT-1)
        tracks['el_a%03d_e%d'%(az,eidx)]=tuple(
            sphere(az,elevation+d) for d in (-.2,0.,.2))
for sign,name in ((1,'north'),(-1,'south')):
    for a in ((0,90,180,270) if DENSE else (0,180)):
        tracks['%s_pole_%d'%(name,a)]=tuple(
            pole_cross(a,t,sign) for t in (-.2,0.,.2))
    tracks['%s_roll'%name]=tuple(
        pole_roll(t,sign) for t in (-.2,0.,.2))
tracks['center_cross']=tuple(
    axial_distance(t) for t in (-.02,0.,.02))
tracks['range_cross']=tuple(
    axial_distance(t) for t in (7.9,8.,8.1))

# 254 unique source captures + three real original/three proxy renders per
# track. Do not silently schedule an unbounded multi-hour Actions matrix.
budget=254+6*len(tracks)
if budget>MAX_FRAMES:
    raise ValueError('Explicit frame budget %d exceeds %d; increase '
                     'SIMPLIFY_FULLSPHERE_MAX_RENDERED_FRAMES to opt in'%
                     (budget,MAX_FRAMES))
OUT=ROOT/'qa_orbit_fullsphere'
OUT.mkdir(exist_ok=True)
print('FULLSPHERE_P0_BUDGET',json.dumps({
    'dense':DENSE,'tracks':len(tracks),
    'estimated_total_rendered_frames':budget,
    'capture_res':CAPTURE_RES,'output_res':OUTPUT_RES,
    'mode':MODE}),flush=True)

aimed(sphere(0.,0.))
source_tiles,frames=capture_orbit_sources(
    bpy.context,[source],CAPTURE_RES,SAMPLES)
assert len(source_tiles)==AZIMUTH_COUNT*ELEVATION_COUNT
assert len(frames)==1
frame=frames[0]
color_atlas=make_atlas(source_tiles,CAPTURE_RES)
position_atlas=None
if MODE=='ORBIT_XYZ_ENVELOPE':
    xyz_tiles=bake_orbit_position_sources(
        bpy.context,[source],frames,CAPTURE_RES)
    assert len(xyz_tiles)==len(source_tiles)
    position_atlas=make_atlas(
        xyz_tiles,CAPTURE_RES,data=True,position=True)
    assert position_atlas.packed_file is not None

def render_bytes(filename):
    scene.render.filepath=str(filename)
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(str(filename),check_existing=False)
    try:
        values=array('f',[0.])*(image.size[0]*image.size[1]*4)
        image.pixels.foreach_get(values)
        return bytes(max(0,min(255,round(value*255))) for value in values)
    finally:
        bpy.data.images.remove(image)

reference={}
for label,positions in tracks.items():
    trio=[]
    for i,position in enumerate(positions):
        aimed(position)
        trio.append(render_bytes(OUT/('%s_original_%d.png'%(label,i))))
    reference[label]=trio

source.hide_render=True
source.hide_set(True)
aimed(sphere(0.,0.))
proxy=make_volumetric_proxy(
    source,frame,color_atlas,position_atlas,
    0,1,CAPTURE_RES,camera,MODE,16)
assert proxy.get('simplify_kind')=='STATIC_ORBIT_ENVELOPE_POC'
assert proxy.active_material['simplify_static_ray_envelope']
assert proxy.active_material['simplify_position_map']==(
    MODE=='ORBIT_XYZ_ENVELOPE')
original_proxy_matrix=tuple(tuple(r) for r in proxy.matrix_world)
report={}
for label,positions in tracks.items():
    trio=[]
    for i,position in enumerate(positions):
        aimed(position)
        assert tuple(tuple(r) for r in proxy.matrix_world)==original_proxy_matrix
        trio.append(render_bytes(OUT/('%s_proxy_%d.png'%(label,i))))
    orig=reference[label]
    source_temporal=midpoint_visible_rgba_mae(*orig)
    candidate_temporal=midpoint_visible_rgba_mae(*trio)
    speed_left=motion_retention(orig[0],orig[1],trio[0],trio[1])
    speed_right=motion_retention(orig[1],orig[2],trio[1],trio[2])
    excess=max(0.,candidate_temporal['visible_rgba_mae']-
                   source_temporal['visible_rgba_mae'])
    frozen=any(x['enough_reference_motion'] and
               x['motion_ratio'] is not None and
               x['motion_ratio']<.05
               for x in (speed_left,speed_right))
    report[label]={
        'visible_second_difference_source':source_temporal,
        'visible_second_difference_proxy':candidate_temporal,
        'excess_visible_rgba_mae':excess,
        'first_order_motion_left':speed_left,
        'first_order_motion_right':speed_right,
        'frozen_motion_detected':frozen,
    }
bad=[name for name,x in report.items()
     if x['excess_visible_rgba_mae']>=1.0 or x['frozen_motion_detected']]
result={
    'test':'real Bforartists EEVEE full-sphere source/XYZ captures',
    'mode':MODE,'sparse':not DENSE,'capture_count':len(source_tiles),
    'unique_bfa_capture_renders':254,
    'tracks':len(tracks),'poses_per_track':3,
    'capture_resolution':CAPTURE_RES,'output_resolution':OUTPUT_RES,
    'actual_original_rendered':True,'source_hidden_during_proxy':True,
    'fixed_proxy_transform':True,
    'worst_visible_excess':max(x['excess_visible_rgba_mae']
                               for x in report.values()),
    'failed_tracks':bad,
    'sampled_render_camera_p0_gate_pass':not bad,
    'full_interactive_viewport_360_p0_verified':False,
    'reason':'Rendered camera paths cannot prove free viewport 360, all distances/speeds, GPU redraw or scene occlusion',
    'details':report,
}
(OUT/'metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('FULLSPHERE_REAL_SUZANNE_P0_REPORT',json.dumps({
    k:v for k,v in result.items() if k!='details'},
    sort_keys=True),flush=True)
if bad:
    raise AssertionError('Real Suzanne P0 continuity failed tracks '+repr(bad))
