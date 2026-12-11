"""Real Bforartists EEVEE P0: camera passes exactly through source center.

Original static-ray-shell shader became fully TRANSPARENT at d=0 despite
passing zoom tests at d=0.5. A center-anchored virtual billboard coincides
with the eye and the positional view direction becomes undefined.

This regression requires both nonzero alpha and correct color/view
selection at d=0, 0.1, 1 and normal 6-unit range for three camera azimuths.
The actual Simplify production material is used, not a stand-in shader.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame
from simplify.orbit import orbit_basis,AZIMUTH_COUNT,ELEVATION_COUNT,VIEWS_PER_SOURCE
from simplify.atlas import make_atlas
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
data=bpy.data.cameras.new('Near center orbit regression')
data.lens=55
camera=bpy.data.objects.new('Near center orbit regression',data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
resolution=16
tiles=[]
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        _,_,out=orbit_basis(rotation,azimuth,elevation)
        tile=array('f')
        for ty in range(resolution):
            for tx in range(resolution):
                u=(tx+.5)/resolution
                v=(ty+.5)/resolution
                tile.extend((.40+.25*out.x+.12*u,
                             .40+.25*out.y+.12*v,
                             .35+.25*out.z,1.))
        tiles.append(tile)
atlas=make_atlas(tiles,resolution)
camera.location=center+Vector((0.,-6.,0.))
camera.rotation_quaternion=(
    center-camera.location).to_track_quat('-Z','Y')
proxy=make_volumetric_proxy(
    source,(center,5.,rotation),atlas,None,0,1,
    resolution,camera,'ORBIT_ENVELOPE',16)
source.hide_render=True
source.hide_set(True)
assert proxy.get('simplify_kind')=='STATIC_ORBIT_ENVELOPE_POC'
assert proxy.active_material['simplify_near_center_fallback']
assert proxy.active_material['simplify_near_center_radius']>0.
assert not proxy.constraints
before=tuple(tuple(v for v in row) for row in proxy.matrix_world)
results={}
with tempfile.TemporaryDirectory(prefix='simplify_orbit_center_') as output:
    for dist in (6.,1.,.1,0.):
        for degrees in (0,90,180):
            a=math.radians(degrees)
            right=Vector((-math.sin(a),math.cos(a),0.))
            outward=Vector((math.cos(a),math.sin(a),0.))
            up=outward.cross(right)
            camera.location=center+outward*dist
            camera.rotation_quaternion=Matrix(
                (right,up,outward)).transposed().to_quaternion()
            bpy.context.view_layer.update()
            assert tuple(tuple(v for v in row)
                         for row in proxy.matrix_world)==before
            path=Path(output)/('center_%04d_%03d.png'%(
                int(dist*100),degrees))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            img=bpy.data.images.load(str(path),check_existing=False)
            try:
                def pixel(x,y):
                    idx=4*(y*img.size[0]+x)
                    return tuple(img.pixels[idx+k] for k in range(4))
                results[(dist,degrees)] = (
                    pixel(20,32),pixel(32,32),pixel(44,32))
            finally:
                bpy.data.images.remove(img)
    for deg in (0,90,180):
        for dist in (6.,1.,.1,0.):
            left,mid,right=results[(dist,deg)]
            assert mid[3]>.95, (
                'Virtual image disappeared at camera center',dist,deg,mid)
            assert abs(left[0]-right[0])>.005, (
                'Camera billboard collapsed to a single texel',
                dist,deg,left,right)
        center_r=results[(0.,deg)][1][0]
        far_r=results[(6.,deg)][1][0]
        assert abs(center_r-far_r)<.025, (
            'Near-center view direction reversed or popped',deg,far_r,center_r)
    assert results[(0.,0)][1][0]>.69
    assert .44<results[(0.,90)][1][0]<.49
    assert results[(0.,180)][1][0]<.24
print('SIMPLIFY_NEAR_CENTER_EEVEE_PASS', {
    str(k):round(v[1][0],5) for k,v in results.items()},flush=True)
