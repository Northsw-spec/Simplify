"""Bforartists 3.5.1 AppImage regression: exact depth sampling and graph budget.

From repository root:
  /path/to/AppRun -b --factory-startup --python-exit-code 1 \
    --python scripts/smoke_affine_bfa.py

This tests node construction and cleanup; visual correctness is a SEPARATE test.
"""
import sys
from pathlib import Path
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import simplify

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
source=bpy.context.object
source.scale=(1.0,.65,1.3)
source.rotation_euler=(.2,.4,.3)
camera_data=bpy.data.cameras.new('AffineFixtureCamera')
camera=bpy.data.objects.new('AffineFixtureCamera',camera_data)
bpy.context.scene.collection.objects.link(camera)
camera.location=(7,-9,6)
camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=camera

simplify.register()
try:
    settings=bpy.context.scene.simplify_settings
    settings.geometry_mode='SINGLE'
    settings.tile_resolution='128'
    settings.render_samples=8
    settings.depth_quality='CUSTOM'
    settings.depth_steps=32
    settings.depth_refine_steps=3
    assert bpy.ops.simplify.generate()=={'FINISHED'}
    proxy=bpy.context.view_layer.objects.active
    assert proxy['simplify_projection_method']=='DEPTH_MARCH'
    material=proxy.active_material
    assert material.get('simplify_affine_depth') is True
    assert proxy.get('simplify_depth_steps')==32
    assert proxy.get('simplify_refine_steps')==3
    textures=[n for n in material.node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(textures)==37,len(textures)
    node_count=len(material.node_tree.nodes)
    # Regression budget specific to this known 32+3 test fixture.
    assert node_count<1450,node_count
    assert all(n.image is not None and n.image.packed_file is not None
               for n in textures)
    print('SIMPLIFY_AFFINE_NODES',node_count,flush=True)
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert not source.hide_render
    assert not any(o.get('simplify_kind') for o in bpy.data.objects)
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('SIMPLIFY_AFFINE_SMOKE_OK',flush=True)
finally:
    simplify.unregister()
