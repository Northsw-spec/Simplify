"""Focused source-vs-ORBIT image test in REAL Bforartists 3.5.1 EEVEE.

Only one ORBIT bake, no repeated rejected TRIPLANAR/SINGLE/VIRTUAL3 modes.
Measures Suzanne perspective fidelity separately from P0 movement continuity.
A PASS on the discrete image metrics is NOT proof of snapping-free 360-degree
viewport motion. P0 requires an independent dense manual acceptance sequence.

Run via Bforartists: -b --factory-startup --python-exit-code 1
                    --python scripts/qa_orbit_p0_suzanne_bfa.py
"""
from array import array
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import simplify
from simplify.quality_metrics import compare_rgba, midpoint_visible_rgba_mae

OUT = ROOT / 'qa_orbit_p0'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 192
scene.render.resolution_y = 192
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'

bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
source.name = 'Suzanne_P0_Orbit'
mat = bpy.data.materials.new('Suzanne matte')
mat.use_nodes = True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.8,.8,.8,1)
source.data.materials.append(mat)
for name, pos, energy in [('Key',(3,-4,5),650),('Fill',(-4,1,3),320)]:
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy = energy
    lamp.shape = 'DISK'
    lamp.size = 2.0
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (-obj.location).to_track_quat('-Z','Y').to_euler()
cam_data = bpy.data.cameras.new('P0 orbit camera')
cam_data.lens = 55
camera = bpy.data.objects.new('P0 orbit camera', cam_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.rotation_mode = 'QUATERNION'
radius = math.hypot(6.0, 2.4)
elevation = math.degrees(math.atan2(2.4,6.0))

# Three close frames straddling a direction-index boundary, azimuth seam,
# north pole, and south pole. Other views cover front, side, and back.
poses = {
    'front':(0,elevation), 'side':(90,elevation), 'back':(180,elevation),
    'bin_l':(39.8,elevation), 'bin_m':(40,elevation), 'bin_r':(40.2,elevation),
    'seam_l':(359.8,elevation), 'seam_m':(360,elevation),
    'seam_r':(360.2,elevation),
    'north_l':(0,89.8), 'north_m':(0,90), 'north_r':(0,90.2),
    'south_l':(0,-89.8), 'south_m':(0,-90), 'south_r':(0,-90.2),
}
triplets = (('bin_l','bin_m','bin_r'),
            ('seam_l','seam_m','seam_r'),
            ('north_l','north_m','north_r'),
            ('south_l','south_m','south_r'))

def camera_at(azimuth, elev):
    a,e = math.radians(azimuth), math.radians(elev)
    outward = Vector((math.cos(e)*math.sin(a),
                      -math.cos(e)*math.cos(a),math.sin(e)))
    right = Vector((math.cos(a), math.sin(a),0))
    up = outward.cross(right)
    camera.location = outward * radius
    # Stable on both poles: no to_track_quat world-up singularity.
    camera.rotation_quaternion = Matrix((right,up,outward)).transposed().to_quaternion()
    bpy.context.view_layer.update()

def render(kind):
    for key,(a,e) in poses.items():
        camera_at(a,e)
        scene.render.filepath = str(OUT / ('%s_%s.png' % (kind,key)))
        bpy.ops.render.render(write_still=True)
        print('P0_SUZANNE_RENDERED',kind,key,flush=True)

def rgba_bytes(path):
    img = bpy.data.images.load(str(path),check_existing=False)
    try:
        values = array('f',[0.0]) * (img.size[0]*img.size[1]*4)
        img.pixels.foreach_get(values)
        return bytes(max(0,min(255,round(v*255))) for v in values)
    finally:
        bpy.data.images.remove(img)

simplify.register()
try:
    render('original')
    bpy.ops.object.select_all(action='DESELECT')
    source.select_set(True)
    bpy.context.view_layer.objects.active = source
    camera_at(0,elevation)
    cfg = scene.simplify_settings
    cfg.geometry_mode = 'ORBIT'
    cfg.tile_resolution = '256'
    cfg.render_samples = 8
    cfg.warn_thin_features = False
    cfg.depth_quality = 'CUSTOM'
    cfg.depth_steps = 16
    assert bpy.ops.simplify.generate() == {'FINISHED'}
    proxy = bpy.context.view_layer.objects.active
    assert proxy.get('simplify_kind') == 'SINGLE_ORBIT_POC'
    assert len(proxy.data.polygons) == 1
    assert proxy.active_material['simplify_projection_revision'] == 'POLE_CANONICAL_REPROJECT_3'
    render('orbit')
    assert bpy.ops.simplify.restore() == {'FINISHED'}
    orig = {k:rgba_bytes(OUT/('original_%s.png'%k)) for k in poses}
    actual = {k:rgba_bytes(OUT/('orbit_%s.png'%k)) for k in poses}
    views = {k:compare_rgba(orig[k],actual[k]) for k in poses}
    discontinuities = {}
    for left,mid,right in triplets:
        natural = midpoint_visible_rgba_mae(
            orig[left],orig[mid],orig[right])
        proxy_value = midpoint_visible_rgba_mae(
            actual[left],actual[mid],actual[right])
        discontinuities[mid] = {
            'original_midpoint_mae':natural['visible_rgba_mae'],
            'proxy_midpoint_mae':proxy_value['visible_rgba_mae'],
            'excess':max(0.0,proxy_value['visible_rgba_mae']-
                        natural['visible_rgba_mae']),
            'original_premultiplied_rgb_mae':natural['premultiplied_rgb_mae'],
            'proxy_premultiplied_rgb_mae':proxy_value['premultiplied_rgb_mae'],
            'original_alpha_mae':natural['alpha_mae'],
            'proxy_alpha_mae':proxy_value['alpha_mae'],
            'original_peak_pixel_mae':natural['peak_pixel_rgba_mae'],
            'proxy_peak_pixel_mae':proxy_value['peak_pixel_rgba_mae'],
            'original_p999_pixel_mae':natural['p999_pixel_rgba_mae'],
            'proxy_p999_pixel_mae':proxy_value['p999_pixel_rgba_mae'],
        }
    # This quality gate measures IMAGE fidelity, not P0 orbit acceptance.
    worst_rgb = max(x['rgb_mae'] for x in views.values())
    worst_iou = min(x['silhouette_iou'] for x in views.values())
    report = {
        'method':'single physical camera-facing card, polar canonical atlas',
        'render_engine':'BLENDER_EEVEE',
        'view_metrics':views,
        'angular_midpoint_tests':discontinuities,
        'temporal_metric':'premultiplied RGB + alpha; invisible RGB ignored; maximum and p99.9 per-pixel errors reported',
        'worst_rgb':worst_rgb,'worst_iou':worst_iou,
        'p1_image_gate':worst_rgb <= 3.0 and worst_iou >= .98,
        'p0_orbit_verified':False,
        'p0_reason':'No full continuous free-viewport 360-degree motion acceptance',
        'poses':poses,
    }
    (OUT/'metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('P0_DISCONTINUITY_DIAGNOSTICS',discontinuities,flush=True)
    print('P1_IMAGE_GATE',report['p1_image_gate'],
          'worst_rgb',worst_rgb,'worst_iou',worst_iou,flush=True)
    # Strictly fail unaccepted image fidelity: do not claim a finished
    # impostor from a functioning material, or from mere source CI PASS.
    if not report['p1_image_gate']:
        raise AssertionError('Suzanne EEVEE image gate FAILED; see qa_orbit_p0/metrics.json')
finally:
    simplify.unregister()
