"""Regression: perspective eye-plane crossing with camera looking away.

A camera inside a static raster envelope can look away from the source,
making delta and the near-center view extension exactly cancel. The
previous production shader briefly rendered EMPTY and snapped its color
by 180 degrees at d=R/2. With the new front-plane confidence, visibility
fades smoothly to zero before the virtual plane crosses the eye.

This uses real Bforartists EEVEE material, not a pure math stand-in.
"""
from array import array
from pathlib import Path
import tempfile
import math
import sys
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame
from simplify.atlas import make_atlas
from simplify.orbit import VIEWS_PER_SOURCE, AZIMUTH_COUNT
from simplify.volumetric import make_volumetric_proxy

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=4
scene.render.resolution_x=64
scene.render.resolution_y=64
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
center,_,rotation=object_frame(source)
camera_data=bpy.data.cameras.new('Opposed viewing-ray camera')
camera_data.lens=55
camera=bpy.data.objects.new('Opposed viewing-ray camera',camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
# Distinct RGB at opposing capture directions, with constant 50% alpha:
# a hidden 180-degree view reversal can no longer pass as uniform color.
tiles=[]
for i in range(VIEWS_PER_SOURCE):
    rgba=(.85,.15,.10,.5) if (i%AZIMUTH_COUNT)<18 else (.10,.30,.90,.5)
    tiles.append(array('f',rgba)*(16*16))
atlas=make_atlas(tiles,16)
proxy=make_volumetric_proxy(source,(center,5.,rotation),atlas,None,
                            0,1,16,camera,'ORBIT_ENVELOPE',16)
source.hide_render=True
source.hide_set(True)
assert proxy.get('simplify_kind')=='STATIC_ORBIT_ENVELOPE_POC'
assert proxy.active_material['simplify_projection_revision']=='STATIC_RAY_ENVELOPE_6'
assert proxy.active_material['simplify_eye_plane_visibility_fade']
assert proxy.active_material['simplify_eye_plane_fade_fraction']==.15
assert not proxy.constraints
before=tuple(tuple(row) for row in proxy.matrix_world)
radius=proxy.active_material['simplify_near_center_radius']
right=Vector((0.,1.,0.))
outward=Vector((1.,0.,0.))
up=outward.cross(right)
camera.rotation_quaternion=Matrix((right,up,outward)).transposed().to_quaternion()
alpha_by_case={}
with tempfile.TemporaryDirectory(prefix='simplify_opposed_eye_') as workdir:
    for side in ('away','toward'):
        for fraction in (.49,.495,.499,.5,.501,.505,.51):
            distance=radius*fraction
            camera.location=center+outward*(
                -distance if side=='away' else distance)
            bpy.context.view_layer.update()
            assert tuple(tuple(row) for row in proxy.matrix_world)==before
            path=Path(workdir)/('%s_%0.3f.png'%(side,fraction))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            image=bpy.data.images.load(str(path),check_existing=False)
            try:
                x,y=image.size[0]//2,image.size[1]//2
                idx=4*(y*image.size[0]+x)
                value=tuple(image.pixels[idx+k] for k in range(4))
                alpha_by_case[(side,fraction)]=value[3]
            finally:
                bpy.data.images.remove(image)
    # Rotate through the singular pose at a FIXED camera location, and
    # compare visible (premultiplied) center-pixel color plus alpha.
    # This is a local P0 probe, not proof of an entire 360-degree orbit.
    turn_rgba={}
    camera.location=center-outward*(radius*.5)
    for degrees in (-20,-10,-5,-1,0,1,5,10,20):
        angle=math.radians(degrees)
        axis=Vector((math.cos(angle),math.sin(angle),0.))
        tangent=Vector((-math.sin(angle),math.cos(angle),0.))
        camera.rotation_quaternion=Matrix(
            (tangent,axis.cross(tangent),axis)).transposed().to_quaternion()
        bpy.context.view_layer.update()
        assert tuple(tuple(row) for row in proxy.matrix_world)==before
        path=Path(workdir)/('turn_%+03d.png'%degrees)
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        image=bpy.data.images.load(str(path),check_existing=False)
        try:
            x,y=image.size[0]//2,image.size[1]//2
            idx=4*(y*image.size[0]+x)
            rgba=tuple(image.pixels[idx+k] for k in range(4))
            turn_rgba[degrees]=tuple(c*rgba[3] for c in rgba[:3])+(rgba[3],)
        finally:
            bpy.data.images.remove(image)
away=[alpha_by_case['away',fraction]
      for fraction in (.49,.495,.499,.5,.501,.505,.51)]
toward=[alpha_by_case['toward',fraction]
        for fraction in (.49,.495,.499,.5,.501,.505,.51)]
assert all(a>=b-1e-4 for a,b in zip(away,away[1:])),away
assert away[0]<.10 and away[-1]<.005,away
assert all(abs(a-.5)<.055 for a in toward),toward
# Explicitly reject the historical 0.5->0.0->0.5 eye-plane snap.
assert max(abs(a-b) for a,b in zip(away,away[1:]))<.10,away
assert turn_rgba[0][3]<.005,turn_rgba
changes=[
    max(abs(a-b) for a,b in zip(turn_rgba[left],turn_rgba[right]))
    for left,right in zip((-20,-10,-5,-1,0,1,5,10),
                          (-10,-5,-1,0,1,5,10,20))]
assert max(changes)<.10,(changes,turn_rgba)
print('SIMPLIFY_OPPOSED_EYE_PLANE_EEVEE_PASS',
      {'away':away,'toward':toward,
       'angular_premultiplied_max_step':max(changes),
       'no_proxy_rotation':True},flush=True)
