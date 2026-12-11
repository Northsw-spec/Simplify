"""Bforartists smoke: 2 BVH surface hits in one EXR, unchanged shader budget.

Example (repository root):
  /path/to/AppRun -b --factory-startup --python-exit-code 1 \
    --python scripts/smoke_layered_depth_bfa.py
"""
import sys
import time
import tempfile
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import simplify
from simplify.capture import object_frame
from simplify.depth import capture_source_depths

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(size=2)
cube=bpy.context.object
cube.name='LayeredDepthCube'

# Closed cube: exactly the same front depth/occupancy for 1 and 2 layers,
# plus a distinct rear surface in both hemispheres of each orthographic view.
frame=object_frame(cube)
start=time.perf_counter()
first=capture_source_depths(cube,frame,64,layers=1)
first_seconds=time.perf_counter()-start
start=time.perf_counter()
double=capture_source_depths(cube,frame,64,layers=2)
double_seconds=time.perf_counter()-start
assert len(first)==len(double)==6
second_count=0
for a,b in zip(first,double):
    for i in range(0,len(a),4):
        assert abs(a[i]-b[i])<1e-7
        assert abs(a[i+3]-b[i+3])<1e-7
        if b[i+2]>.5:
            assert b[i+1]>b[i]
            second_count+=1
assert second_count>10000,second_count
mid=(32*64+32)*4
assert abs(double[4][mid])<1e-5
assert abs(double[4][mid+1]-1)<1e-5
print('LAYER_DEPTH_GEOMETRY_OK',second_count,
      round(first_seconds,3),round(double_seconds,3),flush=True)

# Open sheet: never invent second/back geometry.
bpy.ops.mesh.primitive_plane_add(size=2)
plane=bpy.context.object
plane_data=capture_source_depths(plane,object_frame(plane),32,layers=2)
mid=(16*32+16)*4
assert plane_data[4][mid+3]>.5
assert plane_data[4][mid+2]<.5
bpy.data.objects.remove(plane,do_unlink=True)

# Mirrored, rotated, nonuniform sphere: transforms must preserve the first hit.
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
mirrored=bpy.context.object
mirrored.scale=(-.8,.65,1.3)
mirrored.rotation_euler=(.3,-.4,.15)
frame=object_frame(mirrored)
one=capture_source_depths(mirrored,frame,32,layers=1)
two=capture_source_depths(mirrored,frame,32,layers=2)
mirror_hits=0
for a,b in zip(one,two):
    for i in range(0,len(a),4):
        assert abs(a[i]-b[i])<1e-7
        assert abs(a[i+3]-b[i+3])<1e-7
        if b[i+2]>.5:
            assert b[i+1]>b[i]
            mirror_hits+=1
assert mirror_hits>100,mirror_hits
print('LAYER_DEPTH_MIRRORED_OK',mirror_hits,flush=True)
bpy.data.objects.remove(mirrored,do_unlink=True)

# Real addon pipeline with two-layer capture. The default is still OFF.
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
sphere=bpy.context.object
sphere.scale=(1.0,.65,1.3)
sphere.rotation_euler=(.2,.4,.3)
cam_data=bpy.data.cameras.new('DepthCamera')
cam=bpy.data.objects.new('DepthCamera',cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.location=(7,-9,6)
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=cam

simplify.register()
try:
    settings=bpy.context.scene.simplify_settings
    assert settings.capture_secondary_depth is False
    settings.capture_secondary_depth=True
    # Isolate data-only capture from the new quality-first shader defaults.
    settings.multiview_steps=0
    settings.use_layered_visibility=False
    settings.geometry_mode='SINGLE'
    settings.tile_resolution='128'
    settings.render_samples=8
    settings.depth_quality='CUSTOM'
    settings.depth_steps=8
    settings.depth_refine_steps=0
    settings.multiview_steps=0
    assert bpy.ops.simplify.generate()=={'FINISHED'}
    proxy=bpy.context.view_layer.objects.active
    assert proxy['simplify_projection_method']=='DEPTH_MARCH'
    assert proxy['simplify_depth_layers']==2
    textures=[n for n in proxy.active_material.node_tree.nodes
              if n.type=='TEX_IMAGE']
    assert len(textures)==10,len(textures)
    images={n.image for n in textures}
    assert len(images)==2
    depth_img=next(im for im in images
                   if im.get('simplify_atlas_storage')=='FLOAT32_EXR')
    assert depth_img['simplify_depth_layers']==2
    assert depth_img.packed_file is not None
    with tempfile.TemporaryDirectory(prefix='simplify_ldi_smoke_') as folder:
        destination=Path(folder)/'layered.exr'
        depth_img.filepath_raw=str(destination)
        depth_img.save()
        check=bpy.data.images.load(str(destination),check_existing=False)
        try:
            values=list(check.pixels[:])
            valid_second=sum(values[i+2]>.5 for i in range(0,len(values),4))
            assert valid_second>1000,valid_second
            print('LAYER_DEPTH_EXR_ROUNDTRIP_OK',valid_second,flush=True)
        finally:
            bpy.data.images.remove(check)
        scene=bpy.context.scene
        scene.render.engine='BLENDER_EEVEE'
        scene.render.resolution_x=64
        scene.render.resolution_y=64
        scene.render.resolution_percentage=100
        path=Path(folder)/'eevee.png'
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert path.exists()
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert not sphere.hide_render
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('SIMPLIFY_LAYERED_DEPTH_SMOKE_OK',flush=True)
finally:
    simplify.unregister()
