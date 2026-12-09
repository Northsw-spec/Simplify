"""A/B real Bforartists EEVEE image comparison: both quad and static-envelope modes.

Uses three genuine 128px EEVEE captures of Suzanne at azimuth 300/310/320 degrees
and elevation 22.5 degrees. Four production shader variants are rendered
at target 315 degrees, plus two three-frame motion probes centered on
315 and the 310-degree CAPTURE BIN BOUNDARY. The source mesh is hidden
during proxy renders. Motion retention rejects a frozen visual state.
Other 321 atlas tiles contain repeated reference data, but have zero angular
weight for either evaluated direction. This keeps the test fast and geometrically
meaningful without re-baking 324 color frames on each CI commit.

The test reports image fidelity. It is NOT a full 360-degree P0 acceptance.
"""
from array import array
from pathlib import Path
import json
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import simplify
from simplify.capture import object_frame, temporary_render_scene
from simplify.orbit import orbit_basis, VIEWS_PER_SOURCE, AZIMUTH_COUNT
from simplify.baked_correspondence import bake_position_tile
from simplify.atlas import make_atlas
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import (compare_rgba, midpoint_visible_rgba_mae,
                                      motion_retention)
from simplify.view_tracking import _align

OUT=ROOT/'qa_orbit_xyz_ab'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=8
scene.render.resolution_x=128
scene.render.resolution_y=128
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='Suzanne_ORBIT_XYZ_AB'
surf=bpy.data.materials.new('Suzanne Principled')
surf.use_nodes=True
surf.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.8,.8,.8,1)
source.data.materials.append(surf)
for name,pos,energy in (('Key',(3,-4,5),650),('Fill',(-4,1,3),320)):
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.shape='DISK'
    light.size=2
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
camera_data=bpy.data.cameras.new('AB Camera')
camera_data.lens=55
camera=bpy.data.objects.new('AB Camera',camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
center,_side,rotation=object_frame(source)
distance=math.hypot(6.,2.4)
span=2.*distance*math.tan(camera_data.angle_x*.5)
resolution=128
ELEV_INDEX=5  # 22.5 degrees
CAPTURE_AZ=(30,31,32)  # 300/310/320; target 315, bin boundary 310

def orientation(index):
    r,u,o=orbit_basis(rotation,index,ELEV_INDEX)
    return r,u,o

def aim(r,u,o):
    camera.location=center+o*distance
    camera.rotation_quaternion=Matrix((r,u,o)).transposed().to_quaternion()
    bpy.context.view_layer.update()


def aim_degrees(degrees):
    """Continuous camera quaternion at chosen elevation, not a tile index."""
    angle=math.radians(degrees)
    el=math.radians(22.5)
    right=Vector((-math.sin(angle), math.cos(angle), 0.0))
    outward=Vector((math.cos(el)*math.cos(angle),
                    math.cos(el)*math.sin(angle), math.sin(el)))
    up=outward.cross(right)
    aim(right,up,outward)

def render(path):
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

def pixels(path):
    img=bpy.data.images.load(str(path),check_existing=False)
    try:
        data=array('f',[0.0])*(img.size[0]*img.size[1]*4)
        img.pixels.foreach_get(data)
        return data
    finally:
        bpy.data.images.remove(img)

def to_bytes(data):
    return bytes(max(0,min(255,round(value*255))) for value in data)

a=math.radians(315.)
e=math.radians(22.5)
r=Vector((-math.sin(a),math.cos(a),0))
o=Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)))
u=o.cross(r)
aim(r,u,o)
render(OUT/'original.png')
for target_az,name in (
        (314.8,'prev'),(315.2,'next'),
        (309.8,'bin_prev'),(310.0,'bin'),(310.2,'bin_next')):
    aim_degrees(target_az)
    render(OUT/('original_%s.png'%name))
aim(r,u,o)

color_captures={}
with tempfile.TemporaryDirectory(prefix='simplify_orbit_xyz_ab_') as workdir:
    with temporary_render_scene(scene,resolution,8) as (cap_scene,cap_camera):
        cap_camera.data.type='PERSP'
        cap_camera.data.lens=camera_data.lens
        cap_camera.data.sensor_fit=camera_data.sensor_fit
        cap_camera.data.sensor_width=camera_data.sensor_width
        cap_camera.data.sensor_height=camera_data.sensor_height
        cap_camera.data.clip_start=.01
        cap_camera.data.clip_end=100
        cap_scene.collection.objects.link(source)
        try:
            for index in CAPTURE_AZ:
                cr,cu,co=orientation(index)
                cap_camera.location=center+co*distance
                cap_camera.rotation_euler=Matrix((cr,cu,co)).transposed().to_quaternion().to_euler()
                path=Path(workdir)/('capture_%d.png'%index)
                cap_scene.render.filepath=str(path)
                bpy.ops.render.render(scene=cap_scene.name,write_still=True)
                color_captures[index]=pixels(path)
        finally:
            cap_scene.collection.objects.unlink(source)

bvh=BVHTree.FromObject(source,bpy.context.evaluated_depsgraph_get())
positions={}
for index in CAPTURE_AZ:
    cr,cu,co=orientation(index)
    positions[index],hits=bake_position_tile(
        source,center,rotation,cr,cu,co,span,distance,resolution,
        perspective=True,bvh=bvh)
    assert hits>200,('missing source position hits',index,hits)
    print('ORBIT_XYZ_AB_CAPTURE',index,'hits',hits,flush=True)

tiles_rgb=[color_captures[CAPTURE_AZ[0]]]*VIEWS_PER_SOURCE
tiles_xyz=[positions[CAPTURE_AZ[0]]]*VIEWS_PER_SOURCE
for index in CAPTURE_AZ:
    tile=ELEV_INDEX*AZIMUTH_COUNT+index
    tiles_rgb[tile]=color_captures[index]
    tiles_xyz[tile]=positions[index]
color_atlas=make_atlas(tiles_rgb,resolution)
xyz_atlas=make_atlas(tiles_xyz,resolution,data=True,position=True)
assert xyz_atlas.packed_file is not None

simplify.register()
try:
    source.hide_render=True
    source.hide_set(True)
    for mode,name in (
        ('ORBIT','baseline'),
        ('ORBIT_XYZ','xyz'),
        ('ORBIT_ENVELOPE','envelope'),
        ('ORBIT_XYZ_ENVELOPE','xyz_envelope'),
    ):
        proxy=make_volumetric_proxy(
            source,(center,span,rotation),color_atlas,
            xyz_atlas if 'XYZ' in mode else None,
            0,1,resolution,camera,mode,16)
        assert len(proxy.data.polygons)==(
            6 if mode.endswith('ENVELOPE') else 1)
        if mode.endswith('ENVELOPE'):
            assert not proxy.constraints
            assert proxy['simplify_kind']=='STATIC_ORBIT_ENVELOPE_POC'
            assert proxy.active_material['simplify_static_ray_envelope']
        assert proxy['simplify_projection_method']==mode
        assert bool(proxy.active_material.get('simplify_position_map',False)) == (
            'XYZ' in mode), ('A/B fixture did not attach the XYZ atlas',mode)
        assert sum(n.type=='TEX_IMAGE'
                   for n in proxy.active_material.node_tree.nodes)==(
            24 if 'XYZ' in mode else 4), (
            'A/B fixture built the wrong shader',mode)
        aim(r,u,o)
        _align(scene,camera.matrix_world.to_quaternion())
        bpy.context.view_layer.update()
        render(OUT/(name+'.png'))
        if mode=='ORBIT_XYZ_ENVELOPE':
            original_matrix=tuple(tuple(v for v in row)
                                  for row in proxy.matrix_world)
            for target_az,tag in (
                    (314.8,'prev'),(315.2,'next'),
                    (309.8,'bin_prev'),(310.0,'bin'),
                    (310.2,'bin_next')):
                aim_degrees(target_az)
                _align(scene,camera.matrix_world.to_quaternion())
                assert tuple(tuple(v for v in row)
                             for row in proxy.matrix_world)==original_matrix, (
                    'Static envelope moved during continuous orbit',target_az)
                render(OUT/('xyz_envelope_%s.png'%tag))
            aim(r,u,o)
        proxy.hide_render=True
        proxy.hide_set(True)
    original=to_bytes(pixels(OUT/'original.png'))
    baseline=compare_rgba(original,to_bytes(pixels(OUT/'baseline.png')))
    xyz=compare_rgba(original,to_bytes(pixels(OUT/'xyz.png')))
    envelope=compare_rgba(original,to_bytes(pixels(OUT/'envelope.png')))
    xyz_envelope=compare_rgba(
        original,to_bytes(pixels(OUT/'xyz_envelope.png')))
    original_motion=midpoint_visible_rgba_mae(
        to_bytes(pixels(OUT/'original_prev.png')),
        original,
        to_bytes(pixels(OUT/'original_next.png')))
    xyz_motion=midpoint_visible_rgba_mae(
        to_bytes(pixels(OUT/'xyz_envelope_prev.png')),
        to_bytes(pixels(OUT/'xyz_envelope.png')),
        to_bytes(pixels(OUT/'xyz_envelope_next.png')))
    reference_prev=to_bytes(pixels(OUT/'original_prev.png'))
    reference_next=to_bytes(pixels(OUT/'original_next.png'))
    proxy_prev=to_bytes(pixels(OUT/'xyz_envelope_prev.png'))
    proxy_middle=to_bytes(pixels(OUT/'xyz_envelope.png'))
    proxy_next=to_bytes(pixels(OUT/'xyz_envelope_next.png'))
    speed_left=motion_retention(
        reference_prev,original,proxy_prev,proxy_middle)
    speed_right=motion_retention(
        original,reference_next,proxy_middle,proxy_next)

    original_bin_frames=[
        to_bytes(pixels(OUT/('original_bin%s.png'%suffix)))
        for suffix in ('_prev','','_next')]
    proxy_bin_frames=[
        to_bytes(pixels(OUT/('xyz_envelope_bin%s.png'%suffix)))
        for suffix in ('_prev','','_next')]
    original_bin_midpoint=midpoint_visible_rgba_mae(*original_bin_frames)
    proxy_bin_midpoint=midpoint_visible_rgba_mae(*proxy_bin_frames)
    bin_motion_left=motion_retention(
        original_bin_frames[0],original_bin_frames[1],
        proxy_bin_frames[0],proxy_bin_frames[1])
    bin_motion_right=motion_retention(
        original_bin_frames[1],original_bin_frames[2],
        proxy_bin_frames[1],proxy_bin_frames[2])
    bin_freeze_detected=any(
        side['enough_reference_motion'] and
        side['motion_ratio'] < .05
        for side in (bin_motion_left, bin_motion_right))
    report={
        'test':'real EEVEE two captures with four production shader variants',
        'render_engine':'BLENDER_EEVEE',
        'capture_azimuths':[310,320],
        'target_azimuth':315,'target_elevation':22.5,
        'source_visible_during_proxy_render':False,
        'other_321_captures':'reference values repeated; zero target weights',
        'baseline':baseline,
        'xyz':xyz,
        'envelope':envelope,
        'xyz_envelope':xyz_envelope,
        'delta_rgb_mae':xyz['rgb_mae']-baseline['rgb_mae'],
        'delta_silhouette_iou':xyz['silhouette_iou']-baseline['silhouette_iou'],
        'envelope_delta_rgb':envelope['rgb_mae']-baseline['rgb_mae'],
        'envelope_delta_iou':envelope['silhouette_iou']-baseline['silhouette_iou'],
        'xyz_envelope_delta_rgb':xyz_envelope['rgb_mae']-xyz['rgb_mae'],
        'xyz_envelope_delta_iou':xyz_envelope['silhouette_iou']-xyz['silhouette_iou'],
        'temporal_probe':{
            'view_azimuths':[314.8,315.0,315.2],
            'source_visible_midpoint':original_motion,
            'xyz_envelope_visible_midpoint':xyz_motion,
            'excess_visible_rgba_mae':max(0.,
                xyz_motion['visible_rgba_mae']-
                original_motion['visible_rgba_mae']),
            'first_order_visible_motion_left':speed_left,
            'first_order_visible_motion_right':speed_right,
            'motion_ratio_is_not_a_p0_acceptance':True,
            'purpose':'short angular local continuity diagnostic; detect a frozen impostor',
        },
        'capture_bin_transition_probe':{
            'view_azimuths':[309.8,310.0,310.2],
            'source_visible_midpoint':original_bin_midpoint,
            'xyz_envelope_visible_midpoint':proxy_bin_midpoint,
            'first_order_visible_motion_left':bin_motion_left,
            'first_order_visible_motion_right':bin_motion_right,
            'candidate_frozen_at_bin':bin_freeze_detected,
            'purpose':'detect a P0 visual stall exactly at captured azimuth',
        },
        'p0_360_orbit_verified':False,
    }
    (OUT/'metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('ORBIT_XYZ_AB_EEVEE',json.dumps(report),flush=True)
    # A research comparison must never be treated as an acceptance.
    assert math.isfinite(report['delta_rgb_mae'])
    assert math.isfinite(report['delta_silhouette_iou'])
    for candidate in (envelope,xyz_envelope):
        assert math.isfinite(candidate['rgb_mae'])
        assert candidate['silhouette_iou']>=.97, (
            'Static envelope clipped Suzanne at matched camera', candidate)
    assert not bin_freeze_detected, (
        'XYZ envelope visibly froze at a genuine capture-view bin',
        bin_motion_left,bin_motion_right)
    assert proxy_bin_midpoint['visible_rgba_mae'] <= (
        original_bin_midpoint['visible_rgba_mae']+.75), (
        'Abrupt visible change at 310-degree capture bin',
        original_bin_midpoint,proxy_bin_midpoint)
    assert xyz_motion['visible_rgba_mae'] <= (
        original_motion['visible_rgba_mae']+.5), (
        'Unexplained visible jump at two-view midpoint',
        original_motion, xyz_motion)
    assert xyz_envelope['rgb_mae'] <= baseline['rgb_mae']+.15, (
        'XYZ envelope lost its measured EEVEE image improvement',
        baseline, xyz_envelope)
finally:
    simplify.unregister()
