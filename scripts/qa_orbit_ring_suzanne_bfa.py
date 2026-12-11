"""Manual REAL Bforartists 3.5.1 EEVEE 36-capture Suzanne full-azimuth scan.

Explicit research diagnostic; NOT a verified P0 gate.
Render only one elevation ring (22.5 deg) with 36 true color and baked XYZ
views at 32px, then compare the static XYZ-envelope with the original
source at 26 angles in 64px output. Includes 3 tiny boundary triplets.
Not automatically run in CI: source capture and EXR packing take minutes.

Run from repository root in Xvfb or UI with BFA 3.5.1:
  bforartists -b --factory-startup --python-exit-code 1 \
    --python scripts/qa_orbit_ring_suzanne_bfa.py
Results: qa_orbit_ring360/metrics.json and numbered PNG evidence.
"""
from array import array
from pathlib import Path
import json
import math
import os
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame, temporary_render_scene
from simplify.orbit import orbit_basis, VIEWS_PER_SOURCE, AZIMUTH_COUNT
from simplify.atlas import make_atlas
from simplify.baked_correspondence import bake_position_tile
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import (compare_rgba, midpoint_visible_rgba_mae,
                                      motion_retention)

OUT = ROOT / 'qa_orbit_ring360'
OUT.mkdir(exist_ok=True)

def integer_env(name, default, minimum, maximum):
    val = int(os.environ.get(name,str(default)))
    if not minimum <= val <= maximum:
        raise ValueError('%s outside %d..%d' % (name,minimum,maximum))
    return val

# Costly multi-angle and higher-quality runs require explicit opt-in.
capture_res = integer_env('SIMPLIFY_RING_CAPTURE_RES',32,16,128)
output_res = integer_env('SIMPLIFY_RING_OUTPUT_RES',64,32,256)
render_samples = integer_env('SIMPLIFY_RING_RENDER_SAMPLES',4,1,64)
ring_index = integer_env('SIMPLIFY_RING_ELEVATION_INDEX',5,1,7)
dense = os.environ.get('SIMPLIFY_RING_DENSE','0') == '1'
elevation_degrees = -90.0 + 180.0*ring_index/8.0
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = render_samples
scene.render.resolution_x = output_res
scene.render.resolution_y = output_res
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'

bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
source.name = 'Suzanne P0 36-capture ring'
surface = bpy.data.materials.new('Suzanne test surface')
surface.use_nodes = True
surface.node_tree.nodes.get('Principled BSDF').inputs[
    'Base Color'].default_value = (.8,.8,.8,1)
source.data.materials.append(surface)
for name, pos, energy in (
    ('Key',(3,-4,5),650),('Fill',(-4,1,3),320),
):
    lamp = bpy.data.lights.new(name,'AREA')
    lamp.energy = energy
    lamp.shape = 'DISK'
    lamp.size = 2.
    obj = bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (-obj.location).to_track_quat('-Z','Y').to_euler()

camera_data = bpy.data.cameras.new('P0 orbit scan camera')
camera_data.lens = 55
camera = bpy.data.objects.new('P0 orbit scan camera',camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.rotation_mode = 'QUATERNION'
center,_side,rotation = object_frame(source)
distance = math.hypot(6.,2.4)
span = 2. * distance * math.tan(camera_data.angle_x/2.)


def aim(azimuth_deg):
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_degrees)
    outward = Vector((math.cos(el)*math.cos(az),
                      math.cos(el)*math.sin(az),math.sin(el)))
    right = Vector((-math.sin(az),math.cos(az),0.))
    up = outward.cross(right)
    camera.location = center + outward*distance
    camera.rotation_quaternion = Matrix(
        (right,up,outward)).transposed().to_quaternion()
    bpy.context.view_layer.update()


def render(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def raw_rgba(path):
    image = bpy.data.images.load(str(path),check_existing=False)
    try:
        pixels = array('f',[0.0])*(image.size[0]*image.size[1]*4)
        image.pixels.foreach_get(pixels)
        return pixels
    finally:
        bpy.data.images.remove(image)


def rgba8(path):
    return bytes(max(0,min(255,round(value*255)))
                 for value in raw_rgba(path))


# Genuine EEVEE captures, not a synthetic flat-color atlas.
color = {}
with tempfile.TemporaryDirectory(prefix='simplify_orbit_ring_') as workdir:
    with temporary_render_scene(scene,capture_res,render_samples) as (
        capture_scene,capture_camera
    ):
        capture_camera.data.type = 'PERSP'
        capture_camera.data.lens = camera_data.lens
        capture_camera.data.sensor_fit = camera_data.sensor_fit
        capture_camera.data.sensor_width = camera_data.sensor_width
        capture_camera.data.sensor_height = camera_data.sensor_height
        capture_camera.data.clip_start = .01
        capture_camera.data.clip_end = 100.
        capture_scene.collection.objects.link(source)
        try:
            for index in range(AZIMUTH_COUNT):
                right,up,out = orbit_basis(rotation,index,ring_index)
                capture_camera.location = center+out*distance
                capture_camera.rotation_euler = Matrix(
                    (right,up,out)).transposed().to_quaternion().to_euler()
                path = Path(workdir)/('capture_%02d.png' % index)
                capture_scene.render.filepath = str(path)
                bpy.ops.render.render(
                    scene=capture_scene.name,write_still=True)
                color[index] = raw_rgba(path)
        finally:
            capture_scene.collection.objects.unlink(source)

# Exact corresponding first-hit 3D source positions; source mesh is never
# consulted during display. Build the BVH once, not 36 times.
bvh = BVHTree.FromObject(source,bpy.context.evaluated_depsgraph_get())
positions = {}
for index in range(AZIMUTH_COUNT):
    right,up,out = orbit_basis(rotation,index,ring_index)
    positions[index],hits = bake_position_tile(
        source,center,rotation,right,up,out,span,distance,
        capture_res,bvh=bvh)
    assert hits>0,('Empty XYZ capture',index)

color_tiles = [color[0]]*VIEWS_PER_SOURCE
xyz_tiles = [positions[0]]*VIEWS_PER_SOURCE
for index in range(AZIMUTH_COUNT):
    address = ring_index*AZIMUTH_COUNT + index
    color_tiles[address] = color[index]
    xyz_tiles[address] = positions[index]
color_atlas = make_atlas(color_tiles,capture_res)
xyz_atlas = make_atlas(xyz_tiles,capture_res,data=True,position=True)

if dense:
    poses = sorted({
        round((10.0*i+delta)%360.0,1)
        for i in range(AZIMUTH_COUNT) for delta in (-.2,0.0,.2)
    })
    angular_triplets = [
        ('boundary_%03d' % (10*i),
         ((10*i-.2)%360.0,float((10*i)%360),(10*i+.2)%360.0))
        for i in range(AZIMUTH_COUNT)
    ]
else:
    poses = sorted(set(list(range(0,360,20))+
                       [9.8,10.0,10.2,179.8,180.0,180.2,
                        359.8,360.0,360.2]))
    angular_triplets = [
        ('10_boundary',(9.8,10.0,10.2)),
        ('180_boundary',(179.8,180.0,180.2)),
        ('360_seam',(359.8,360.0,360.2)),
    ]
for az in poses:
    aim(az)
    render(OUT / ('original_%06.1f.png'%az))

source.hide_render = True
source.hide_set(True)
proxy = make_volumetric_proxy(
    source,(center,span,rotation),color_atlas,xyz_atlas,
    0,1,capture_res,camera,'ORBIT_XYZ_ENVELOPE',16)
assert proxy.get('simplify_kind') == 'STATIC_ORBIT_ENVELOPE_POC'
assert len(proxy.data.polygons) == 6
assert proxy.active_material['simplify_position_map']
assert not proxy.constraints
original_transform = tuple(tuple(row) for row in proxy.matrix_world)

for az in poses:
    aim(az)
    assert tuple(tuple(row) for row in proxy.matrix_world) == original_transform
    render(OUT/('xyz_%06.1f.png'%az))

metrics = {}
for az in poses:
    source_rgba = rgba8(OUT/('original_%06.1f.png'%az))
    proxy_rgba = rgba8(OUT/('xyz_%06.1f.png'%az))
    metrics[str(az)] = compare_rgba(source_rgba,proxy_rgba)
triplets = {}
for label,angles in angular_triplets:
    original_frames = [
        rgba8(OUT/('original_%06.1f.png'%a)) for a in angles]
    proxy_frames = [
        rgba8(OUT/('xyz_%06.1f.png'%a)) for a in angles]
    source_motion = midpoint_visible_rgba_mae(*original_frames)
    proxy_motion = midpoint_visible_rgba_mae(*proxy_frames)
    left_speed=motion_retention(
        original_frames[0],original_frames[1],
        proxy_frames[0],proxy_frames[1])
    right_speed=motion_retention(
        original_frames[1],original_frames[2],
        proxy_frames[1],proxy_frames[2])
    triplets[label] = {
        'original':source_motion, 'proxy':proxy_motion,
        'first_order_visible_motion_left':left_speed,
        'first_order_visible_motion_right':right_speed,
        'visible_excess':max(
            0.0,proxy_motion['visible_rgba_mae']-
                source_motion['visible_rgba_mae']),
    }
report = {
    'capture_count':AZIMUTH_COUNT,
    'capture_resolution':capture_res,
    'evaluation_count':len(poses),
    'evaluation_resolution':output_res,
    'render_samples':render_samples,
    'elevation_index':ring_index,
    'elevation_degrees':elevation_degrees,
    'dense_all_36_angular_boundaries':dense,
    'tested_angular_boundaries':len(angular_triplets),
    'render_engine':'BLENDER_EEVEE',
    'source_mesh_hidden_during_proxy_render':True,
    'proxy_remained_static':True,
    'view_metrics':metrics,
    'temporal_triplets':triplets,
    'worst_silhouette_iou':min(m['silhouette_iou'] for m in metrics.values()),
    'worst_composited_rgb_mae':max(m['rgb_mae'] for m in metrics.values()),
    'p1_single_ring_image_gate':False,
    'p0_360_orbit_verified':False,
    'p0_reason':'Only one elevation ring, not whole sphere; free VIEW_3D, roll, range and hidden surfaces unverified',
}
report['p1_single_ring_image_gate'] = (
    report['worst_silhouette_iou']>=.98 and
    report['worst_composited_rgb_mae']<=3.)
(OUT/'metrics.json').write_text(
    json.dumps(report,indent=2),encoding='utf-8')
print('SUZANNE_36_REAL_CAPTURE_ORBIT_REPORT',json.dumps({
    'worst_iou':report['worst_silhouette_iou'],
    'worst_rgb':report['worst_composited_rgb_mae'],
    'temporal_triplets':triplets,
    'tested_boundaries':len(angular_triplets),
    'capture_resolution':capture_res,
    'output_resolution':output_res,
    'elevation_degrees':elevation_degrees,
    'p0_verified':False},sort_keys=True),flush=True)
# This is a research probe, NOT a full P0 acceptance: no unconditional
# PASS claim from isolated low-resolution images. A discontinuity greater
# than one full 8-bit RGB level of visible excess is still a hard failure.
assert all(item['visible_excess']<1.0 for item in triplets.values()), (
    'Visible snapping at tested angular boundary',triplets)
