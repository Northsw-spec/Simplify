"""EEVEE concave torus: original versus unguarded and layered-depth guard.

Creates original.png, baseline.png, guard.png under SIMPLIFY_CONCAVE_OUTPUT.
Requires the supplied Bforartists 3.5.1 AppImage. No GPU benchmarks.
"""
import os
import sys
from pathlib import Path
from math import sin, cos, pi

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import simplify

out=Path(os.environ.get('SIMPLIFY_CONCAVE_OUTPUT','/tmp/simplify_concave'))
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=16
scene.render.resolution_x=240
scene.render.resolution_y=240
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'

verts=[]
faces=[]
major,minor=32,12
for i in range(major):
    a=2*pi*i/major
    for j in range(minor):
        b=2*pi*j/minor
        radius=1.0+.28*cos(b)
        verts.append((radius*cos(a),radius*sin(a),.28*sin(b)))
for i in range(major):
    for j in range(minor):
        i2=(i+1)%major
        j2=(j+1)%minor
        faces.append((i*minor+j,i2*minor+j,i2*minor+j2,i*minor+j2))
mesh=bpy.data.meshes.new('ConcaveTorusMesh')
mesh.from_pydata(verts,[],faces)
mesh.update()
source=bpy.data.objects.new('ConcaveTorusSource',mesh)
scene.collection.objects.link(source)
source.scale=(1.0,.8,1.3)
source.rotation_euler=(.3,.15,-.25)
mat=bpy.data.materials.new('TorusGold')
mat.use_nodes=True
mat.node_tree.nodes.clear()
em=mat.node_tree.nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value=(.85,.35,.08,1.0)
output=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(em.outputs[0],output.inputs['Surface'])
source.data.materials.append(mat)
data=bpy.data.cameras.new('ConcaveCamera')
camera=bpy.data.objects.new('ConcaveCamera',data)
scene.collection.objects.link(camera)
camera.location=(3.5,-4,3)
camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera
camera.data.type='PERSP'
camera.data.lens=45

simplify.register()
try:
    def render(name):
        scene.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)

    render('original')
    for active,name in ((False,'baseline'),(True,'guard')):
        bpy.ops.object.select_all(action='DESELECT')
        source.select_set(True)
        bpy.context.view_layer.objects.active=source
        settings=scene.simplify_settings
        settings.geometry_mode='SINGLE'
        settings.tile_resolution='128'
        settings.render_samples=8
        settings.depth_quality='CUSTOM'
        settings.depth_steps=16
        settings.depth_refine_steps=3
        settings.multiview_steps=2
        settings.capture_secondary_depth=True
        settings.use_layered_visibility=active
        assert bpy.ops.simplify.generate()=={'FINISHED'}
        proxy=bpy.context.view_layer.objects.active
        assert proxy['simplify_projection_method']=='DEPTH_MARCH'
        assert proxy['simplify_layer_window']==active
        render(name)
        assert bpy.ops.simplify.restore()=={'FINISHED'}
    print('SIMPLIFY_CONCAVE_TEST_COMPLETE',out,flush=True)
finally:
    simplify.unregister()
