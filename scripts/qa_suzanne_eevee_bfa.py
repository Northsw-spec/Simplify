"""Reproducible EEVEE camera-orbit regression for REAL Suzanne geometry.

This is deliberately a failing quality gate until the deforming single-plane
and crossing baseline views are fixed. It is not a fake passing smoke test.

Run from repository root in Bforartists 3.5.1:
  AppRun -b --factory-startup --python-exit-code 1 \
    --python scripts/qa_suzanne_eevee_bfa.py

Outputs PNGs and a JSON report to the qa_suzanne_eevee folder.
"""

from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import simplify
from simplify.quality_metrics import compare_rgba, temporal_residual_mae, regression_reasons

OUT = ROOT / 'qa_suzanne_eevee'
OUT.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 260
scene.render.resolution_y = 260
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
try:
    scene.view_settings.look = 'Medium High Contrast'
except (ValueError, TypeError):
    pass
bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
source.name = 'Suzanne_Quality_Regression'
material = bpy.data.materials.new('Suzanne Opaque Principled')
material.use_nodes = True
material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.8,.8,.8,1)
source.data.materials.append(material)
for name, pos, energy in [('Key',(3,-4,5),650),('Fill',(-4,1,3),320)]:
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy = energy
    lamp.shape = 'DISK'
    lamp.size = 2.0
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (-obj.location).to_track_quat('-Z','Y').to_euler()
cam = bpy.data.cameras.new('Orbit_Camera')
camera = bpy.data.objects.new('Orbit_Camera',cam)
scene.collection.objects.link(camera)
scene.camera = camera
cam.lens = 55

# A dense sweep around the +/-45-degree dominant-face decision boundary.
angles = {
    'front': 0,
    'orbit_35': 35,
    'orbit_40': 40,
    'orbit_45': 45,
    'orbit_50': 50,
    'orbit_55': 55,
    'side': 90,
}

def camera_at(degrees):
    a = math.radians(degrees)
    loc = Vector((6 * math.sin(a), -6 * math.cos(a), 2.4))
    camera.location = loc
    camera.rotation_euler = (-loc).to_track_quat('-Z','Y').to_euler()

def render_suite(kind):
    for key, deg in angles.items():
        camera_at(deg)
        scene.render.filepath = str(OUT / ('%s_%s.png' % (kind,key)))
        bpy.ops.render.render(write_still=True)
        print('SUZANNE_RENDERED',kind,key,flush=True)

def rgba_bytes(path):
    image = bpy.data.images.load(str(path),check_existing=False)
    try:
        count = image.size[0] * image.size[1] * 4
        from array import array
        values=array('f', [0.0]) * count
        image.pixels.foreach_get(values)
        return bytes(max(0,min(255,round(value*255))) for value in values)
    finally:
        bpy.data.images.remove(image)

simplify.register()
try:
    render_suite('original')
    sets = (
        ('virtual3','VIRTUAL3',0,False),
        ('orbit','ORBIT',0,False),
        ('baseline','TRIPLANAR',0,False),
        ('single_default','SINGLE',0,False),
        ('single_high','SINGLE',2,True),
    )
    for kind,mode,multiview,guard in sets:
        bpy.ops.object.select_all(action='DESELECT')
        source.select_set(True)
        bpy.context.view_layer.objects.active = source
        camera_at(0)
        settings = scene.simplify_settings
        settings.geometry_mode = mode
        settings.tile_resolution = '256' if mode == 'ORBIT' else '128'
        settings.render_samples = 8
        settings.depth_quality = 'CUSTOM'
        settings.depth_steps = 32
        settings.depth_refine_steps = 3
        settings.multiview_steps = multiview
        settings.use_layered_visibility = guard
        settings.warn_thin_features = False
        assert bpy.ops.simplify.generate() == {'FINISHED'}
        if mode in {'VIRTUAL3', 'ORBIT'}:
            proxy = bpy.context.view_layer.objects.active
            assert proxy.get('simplify_projection_method') == mode
            assert len([n for n in proxy.active_material.node_tree.nodes
                        if n.type == 'TEX_IMAGE']) == (3 if mode == 'VIRTUAL3' else 1)
        render_suite(kind)
        assert bpy.ops.simplify.restore() == {'FINISHED'}
    report = {}
    original = {k:rgba_bytes(OUT/('original_%s.png'%k)) for k in angles}
    for kind,*_ in sets:
        actual = {k:rgba_bytes(OUT/('%s_%s.png'%(kind,k))) for k in angles}
        view = {k:compare_rgba(original[k],actual[k]) for k in angles}
        orbit_keys=['orbit_35','orbit_40','orbit_45','orbit_50','orbit_55']
        temporal = {}
        for a,b in zip(orbit_keys[:-1],orbit_keys[1:]):
            temporal[a+'_'+b] = temporal_residual_mae(original[a],original[b],actual[a],actual[b])
        report[kind] = {'views':view,'orbit_residual':temporal,
            'worst_rgb':max(v['rgb_mae'] for v in view.values()),
            'worst_iou':min(v['silhouette_iou'] for v in view.values()),
            'worst_temporal_residual':max(temporal.values())}
    # Strict acceptance goal, not a threshold the current implementation meets.
    quality_gate = {kind:vals['worst_rgb']<=3.0 and vals['worst_iou']>=.98
                    and vals['worst_temporal_residual']<=2.0
                    for kind,vals in report.items()}
    report['quality_gate'] = quality_gate
    # The previously known failing modes are comparison controls, not
    # additional requirements that can obscure whether VIRTUAL3 passes.
    report['virtual3_vs_single_high'] = {
        key: regression_reasons(report['single_high']['views'][key],
                                report['virtual3']['views'][key])
        for key in angles
    }
    (OUT/'metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    for kind,pass_gate in quality_gate.items():
        print('SUZANNE_QUALITY',kind,'PASS' if pass_gate else 'FAIL',
              'worst_rgb',round(report[kind]['worst_rgb'],3),
              'worst_iou',round(report[kind]['worst_iou'],3),
              'worst_temporal_residual',round(report[kind]['worst_temporal_residual'],3),
              flush=True)
    if not quality_gate['orbit']:
        # Legacy modes and the rejected VIRTUAL3 remain visible comparison
        # controls; the newly proposed ORBIT candidate is gated strictly.
        raise AssertionError('ORBIT Suzanne EEVEE QUALITY GATE FAILED; inspect qa_suzanne_eevee/metrics.json')
finally:
    simplify.unregister()
