"""Fast real Bforartists 3.5.1 EEVEE test for ORBIT_XYZ material.

No 324-frame capture is needed here: one 16px Suzanne XYZ capture is
replicated into a diagnostic atlas so shader compilation, packed EXR
storage, one physical billboard, and source-free display can be tested.
The test does NOT assert image accuracy or P0 snap-free 360 degree orbit.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import simplify
from simplify.atlas import make_atlas
from simplify.baked_correspondence import bake_position_tile
from simplify.capture import object_frame
from simplify.orbit import orbit_basis, VIEWS_PER_SOURCE
from simplify.volumetric import make_volumetric_proxy
from simplify.view_tracking import _align

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=8
scene.render.resolution_x=48
scene.render.resolution_y=48
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='XYZ_Smoke_Suzanne'
center,side,rotation=object_frame(source)
cam_data=bpy.data.cameras.new('XYZ test camera')
cam=bpy.data.objects.new('XYZ test camera',cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam_data.lens=55
distance=6.0
right,up,outward=orbit_basis(rotation,4,4)
cam.location=center+outward*distance
cam.rotation_mode='QUATERNION'
cam.rotation_quaternion=Matrix((right,up,outward)).transposed().to_quaternion()
bpy.context.view_layer.update()
resolution=16
positions, hits=bake_position_tile(source,center,rotation,right,up,outward,
                                  side,distance,resolution)
assert hits>15
colors=array('f',(.6,.7,.8,1.))*(resolution*resolution)
position_image=make_atlas([positions]*VIEWS_PER_SOURCE,resolution,
                          data=True,position=True)
color_image=make_atlas([colors]*VIEWS_PER_SOURCE,resolution)
assert position_image.is_float
assert position_image['simplify_atlas_kind']=='XYZ_FIRST_HIT_32F'
assert position_image.packed_file is not None
assert color_image.packed_file is not None
simplify.register()
try:
    available_resolutions = {
        item.identifier for item in scene.simplify_settings.bl_rna
            .properties['tile_resolution'].enum_items}
    assert {'32','64','128'}.issubset(available_resolutions)
    proxy=make_volumetric_proxy(source,(center,side,rotation),color_image,
                                position_image,0,1,resolution,cam,
                                'ORBIT_XYZ',16)
    assert proxy['simplify_projection_method']=='ORBIT_XYZ'
    assert len(proxy.data.polygons)==1
    assert not any(c.type=='TRACK_TO' for c in proxy.constraints)
    material=proxy.active_material
    assert material['simplify_projection_revision']=='XYZ_RESIDUAL_CONFIDENCE_2'
    assert material['simplify_xyz_residual_confidence']
    assert material['simplify_xyz_error_fade_pixels']==4.0
    assert material['simplify_xyz_edge_fade_pixels']==2.0
    assert material['simplify_position_map']
    assert material['simplify_xyz_iterations']==3
    assert sum(n.type=='TEX_IMAGE' for n in material.node_tree.nodes)==24
    assert all(n.image in (color_image, position_image)
               for n in material.node_tree.nodes if n.type=='TEX_IMAGE')
    source.hide_render=True
    source.hide_set(True)
    with tempfile.TemporaryDirectory(prefix='simplify_xyz_smoke_') as output:
        for i in (0,7):
            right,up,outward=orbit_basis(rotation,i,4)
            cam.location=center+outward*distance
            cam.rotation_quaternion=Matrix(
                (right,up,outward)).transposed().to_quaternion()
            bpy.context.view_layer.update()
            _align(scene,cam.matrix_world.to_quaternion())
            bpy.context.view_layer.update()
            normal=proxy.matrix_world.to_quaternion() @ Vector((0,0,1))
            assert normal.dot(outward)>.999
            scene.render.filepath=str(Path(output)/('xyz_%d.png'%i))
            bpy.ops.render.render(write_still=True)
            test_img=bpy.data.images.load(scene.render.filepath,check_existing=False)
            try:
                assert tuple(test_img.size)==(48,48)
            finally:
                bpy.data.images.remove(test_img)
    bpy.ops.object.select_all(action='DESELECT')
    proxy.select_set(True)
    bpy.context.view_layer.objects.active=proxy
    assert bpy.ops.simplify.restore()=={'FINISHED'}
    assert not any(obj.get('simplify_kind') for obj in bpy.data.objects)
    assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
    print('SIMPLIFY_ORBIT_XYZ_EEVEE_SMOKE_PASS',hits,'24 texture nodes; residual-confidence validated',flush=True)
finally:
    simplify.unregister()
