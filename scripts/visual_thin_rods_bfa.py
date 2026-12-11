"""Visual stress fixture: 13 sub-texel rods and two slender crossbars.

Run under Bforartists AppImage, copying into a candidate repository's scripts.
This fixture tests whether stricter depth-alpha occupancy erases thin objects.
"""
import os, sys
from pathlib import Path
import bpy
from mathutils import Vector
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import simplify

out=Path(os.environ['SIMPLIFY_THIN_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=16
scene.render.resolution_x=320;scene.render.resolution_y=320
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
mat=bpy.data.materials.new('ThinGrillEmissive');mat.use_nodes=True
mat.node_tree.nodes.clear();em=mat.node_tree.nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value=(.85,.29,.12,1)
o=mat.node_tree.nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],o.inputs['Surface'])
parts=[]
for i in range(13):
    x=-.77+i*1.54/12
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 0))
    ob=bpy.context.object
    # Width ~1.15 capture texels at the six-face 128px source atlas.
    ob.dimensions=(.014 if i%2 else .022, .025, 1.65)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    parts.append(ob)
for z in (-.75,.75):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,z))
    ob=bpy.context.object;ob.dimensions=(1.65,.025,.02)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    parts.append(ob)
bpy.ops.object.select_all(action='DESELECT')
for ob in parts:ob.select_set(True)
bpy.context.view_layer.objects.active=parts[-1]
bpy.ops.object.join()
source=bpy.context.object;source.name='OriginalThinGrill'
source.rotation_euler=(.12,.18,.22)
cdata=bpy.data.cameras.new('ThinCamera');cam=bpy.data.objects.new('ThinCamera',cdata)
scene.collection.objects.link(cam);scene.camera=cam;cam.data.lens=48
angles={'diagonal':(3,-6,2.1),'front':(0,-6,1.2)}
def set_camera(vec):
    cam.location=vec;cam.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler()
def render(n):
    scene.render.filepath=str(out/(n+'.png'));bpy.ops.render.render(write_still=True)
simplify.register()
try:
    for key,vec in angles.items():set_camera(vec);render('original_'+key)
    bpy.ops.object.select_all(action='DESELECT');source.select_set(True);bpy.context.view_layer.objects.active=source
    s=scene.simplify_settings;s.geometry_mode='SINGLE';s.tile_resolution=os.environ.get('SIMPLIFY_TILE_RESOLUTION','128');s.render_samples=8
    s.depth_quality='CUSTOM';s.depth_steps=16;s.depth_refine_steps=3
    s.multiview_steps=2;s.capture_secondary_depth=True;s.use_layered_visibility=True
    set_camera(angles['diagonal'])
    assert bpy.ops.simplify.generate()=={'FINISHED'}
    proxy=bpy.context.view_layer.objects.active
    assert proxy['simplify_projection_method']=='DEPTH_MARCH',proxy['simplify_projection_method']
    for key,vec in angles.items():set_camera(vec);render('single_'+key)
    bpy.ops.object.select_all(action='DESELECT')
    proxy.select_set(True)
    bpy.context.view_layer.objects.active=proxy
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert source.hide_render is False
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('THIN_RODS_AND_RESTORE_OK',out,flush=True)
finally:
    simplify.unregister()
