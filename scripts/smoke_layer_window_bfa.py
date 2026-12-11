"""Bforartists runtime hybrid smoke: two sources, one atlas, safe restore."""
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import simplify

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(size=2,location=(-3,0,0))
cube=bpy.context.object
cube.name='DepthFixtureCube'
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(3,0,0))
sphere=bpy.context.object
sphere.name='DepthFixtureEllipsoid'
sphere.scale=(1.0,.65,1.3)
sphere.rotation_euler=(.2,.4,.3)
cam_data=bpy.data.cameras.new('DepthFixtureCamera')
cam=bpy.data.objects.new('DepthFixtureCamera',cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.location=(7,-9,6)
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=cam
bpy.ops.object.select_all(action='DESELECT')
for source in (cube,sphere):
    source.select_set(True)
bpy.context.view_layer.objects.active=cube
simplify.register()
try:
    settings=bpy.context.scene.simplify_settings
    settings.geometry_mode='SINGLE'
    settings.tile_resolution='128'
    settings.render_samples=8
    settings.depth_quality='CUSTOM'
    settings.depth_steps=32
    settings.multiview_steps=2
    settings.use_layered_visibility=True
    settings.depth_refine_steps=3
    assert bpy.ops.simplify.generate()=={'FINISHED'}
    proxies=[o for o in bpy.context.selected_objects if o.get('simplify_kind')]
    assert len(proxies)==2
    by_source={p['simplify_source']:p for p in proxies}
    box=by_source[cube.name]
    curve=by_source[sphere.name]
    assert box['simplify_projection_method']=='RAYBOX'
    assert curve['simplify_projection_method']=='DEPTH_MARCH'
    box_imgs=[n.image for n in box.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
    depth_imgs=[n.image for n in curve.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(box_imgs)==1
    assert curve['simplify_depth_steps']==32
    assert len(depth_imgs)==43
    assert curve['simplify_refine_steps']==3
    assert curve['simplify_multiview_steps']==2
    assert curve['simplify_layer_window'] is True
    assert curve['simplify_depth_layers']==2
    assert box_imgs[0] in depth_imgs
    assert all(im.packed_file is not None for im in depth_imgs)
    assert sum(1 for im in bpy.data.images if im.get('simplify_owned_atlas'))==2
    node_tree=curve.active_material.node_tree
    total_nodes=len(node_tree.nodes)
    total_links=len(node_tree.links)
    mad_count=sum(n.type=='MATH' and n.operation=='MULTIPLY_ADD' for n in node_tree.nodes)
    assert total_nodes<=1550, total_nodes
    assert len(depth_imgs)==43, len(depth_imgs)
    assert mad_count>=100, mad_count
    assert curve.active_material.get('simplify_shared_math_expressions',0)>=1
    print('SIMPLIFY_MULTIVIEW_GRAPH_OK', total_nodes, total_links, mad_count, flush=True)
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert not cube.hide_render and not sphere.hide_render
    assert not any(o.get('simplify_kind') for o in bpy.data.objects)
    assert not any(o.get('simplify_owned_anchor') for o in bpy.data.objects)
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('SIMPLIFY_INTERVAL_GUARD_RESTORE_OK')
finally:
    simplify.unregister()
