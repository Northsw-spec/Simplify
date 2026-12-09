"""Bforartists 3.5.1 headless diagnostic on thin grill and solid ellipsoid.

Run from the repository root with --factory-startup --python-exit-code 1.
"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simplify.capture import object_frame
from simplify.depth import capture_source_depths
from simplify.thin_preflight import analyze_source_depths


def probe(obj):
    frame=object_frame(obj)
    tiles=capture_source_depths(obj,frame,128,layers=2)
    report=analyze_source_depths(tiles,128)
    print('THIN_PREFLIGHT',obj.name,'risk',report['risk'],
        'face ratios',[round(face['thin_ratio'],3) for face in report['faces']],
        'counts',[face['occupied'] for face in report['faces']],flush=True)
    return report

bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
parts=[]
for i in range(13):
    x=-.77+i*1.54/12
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,0,0))
    ob=bpy.context.object;ob.dimensions=(.014 if i%2 else .022,.025,1.65)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    parts.append(ob)
for z in (-.75,.75):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,z))
    ob=bpy.context.object;ob.dimensions=(1.65,.025,.02)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    parts.append(ob)
bpy.ops.object.select_all(action='DESELECT')
for ob in parts:ob.select_set(True)
bpy.context.view_layer.objects.active=parts[-1]
bpy.ops.object.join();grill=bpy.context.object;grill.name='PreflightThinGrill'
grill.rotation_euler=(.12,.18,.22)
thin=probe(grill)
assert thin['risk'], thin
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16)
sphere=bpy.context.object;sphere.name='PreflightThickSphere'
sphere.scale=(1.,.65,1.3)
sphere.rotation_euler=(.32,.42,.18)
thick=probe(sphere)
assert not thick['risk'],thick
print('SIMPLIFY_THIN_PREFLIGHT_BFA_OK',flush=True)

# Integration: fail-closed option must cancel safely and preserve user scene.
import simplify
camera_data=bpy.data.cameras.new('PreflightCamera')
camera=bpy.data.objects.new('PreflightCamera',camera_data)
bpy.context.scene.collection.objects.link(camera)
camera.location=(3.,-6.,2.)
camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=camera
simplify.register()
try:
    settings=bpy.context.scene.simplify_settings
    settings.geometry_mode='SINGLE'
    settings.tile_resolution='128'
    settings.render_samples=8
    settings.depth_quality='CUSTOM'
    settings.depth_steps=8
    settings.depth_refine_steps=0
    settings.multiview_steps=0
    settings.warn_thin_features=True
    settings.abort_on_thin_risk=True
    bpy.ops.object.select_all(action='DESELECT')
    grill.select_set(True)
    bpy.context.view_layer.objects.active=grill
    assert bpy.ops.simplify.generate()=={'CANCELLED'}
    assert grill.hide_render is False
    assert 'simplify_proxy' not in grill
    assert not any(obj.get('simplify_kind') for obj in bpy.data.objects)
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    settings.abort_on_thin_risk=False
    assert bpy.ops.simplify.generate()=={'FINISHED'}
    proxy=bpy.context.view_layer.objects.active
    assert proxy['simplify_thin_detail_risk'] is True
    assert proxy['simplify_thin_detail_ratio']>.5
    assert proxy['simplify_thin_detail_faces_json']
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert grill.hide_render is False
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('SIMPLIFY_THIN_PREFLIGHT_SAFE_CANCEL_AND_RESTORE_OK',flush=True)
finally:
    simplify.unregister()
