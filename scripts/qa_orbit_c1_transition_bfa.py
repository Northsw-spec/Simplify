"""Manual real-Bforartists EEVEE motion probe using asymmetrical atlas data.

Run this on the baseline and the updated feature commit to make a controlled
C1-vs-linear comparison. It prints per-transition premultiplied RGBA
second-difference errors, NOT a blanket snapping-free 360-degree verdict.
No original Suzanne source mesh is accessed during display.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile
import json

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame
from simplify.orbit import orbit_basis, AZIMUTH_COUNT, ELEVATION_COUNT
from simplify.atlas import make_atlas
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import midpoint_visible_rgba_mae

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
data=bpy.data.cameras.new('Angular continuity camera')
data.lens=55
camera=bpy.data.objects.new('Angular continuity camera',data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
distance=8.
span=2*distance*math.tan(data.angle_x*.5)
resolution=16

def aim(az,el):
    a,e=math.radians(az),math.radians(el)
    outward=Vector((math.cos(e)*math.cos(a),
                    math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    up=outward.cross(right)
    camera.location=center+outward*distance
    camera.rotation_quaternion=Matrix(
        (right,up,outward)).transposed().to_quaternion()
    bpy.context.view_layer.update()

tiles=[]
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        _,_,out=orbit_basis(rotation,azimuth,elevation)
        pixels=array('f')
        for y in range(resolution):
            for x in range(resolution):
                u=(x+.5)/resolution
                v=(y+.5)/resolution
                pixels.extend((
                    .24+.32*u+.23*out.x+.08*u*v,
                    .24+.32*v+.23*out.y+.08*u*(1.-v),
                    .32+.17*u*(1.-v)+.15*out.z,
                    1.,
                ))
        tiles.append(pixels)
atlas=make_atlas(tiles,resolution)
aim(0.,0.)
proxy=make_volumetric_proxy(
    source,(center,span,rotation),atlas,None,0,1,
    resolution,camera,'ORBIT_ENVELOPE',16)
source.hide_render=True
source.hide_set(True)
assert not proxy.constraints
before=tuple(tuple(row) for row in proxy.matrix_world)
poses={
    'azimuth_seam':((359.8,0.),(0.,0.),(.2,0.)),
    'azimuth_tile':((9.8,0.),(10.,0.),(10.2,0.)),
    'elevation_tile':((40.,22.3),(40.,22.5),(40.,22.7)),
    'north_pole':((0.,89.8),(0.,90.),(0.,89.8)),
    'south_pole':((0.,-89.8),(0.,-90.),(0.,-89.8)),
}
frames={}
with tempfile.TemporaryDirectory(prefix='simplify_orbit_c1_') as output:
    for trio in poses.values():
        for az,el in trio:
            if (az,el) in frames:
                continue
            aim(az,el)
            assert tuple(tuple(row) for row in proxy.matrix_world)==before
            path=Path(output)/('view_%06.1f_%+06.1f.png'%(az,el))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            img=bpy.data.images.load(str(path),check_existing=False)
            try:
                vals=array('f',[0.]*(img.size[0]*img.size[1]*4))
                img.pixels.foreach_get(vals)
                frames[(az,el)]=bytes(
                    max(0,min(255,round(value*255))) for value in vals)
            finally:
                bpy.data.images.remove(img)
results={
    name:midpoint_visible_rgba_mae(*(frames[pose] for pose in trio))
    for name,trio in poses.items()
}
report={
    'blend':proxy.active_material.get(
        'simplify_angular_interpolation','LINEAR'),
    'render_engine':'BLENDER_EEVEE',
    'synthetic_asymmetric_capture_tiles':True,
    'static_shell':True,
    'source_mesh_hidden':True,
    'view_metrics':results,
    'p0_360_verified':False,
}
print('SIMPLIFY_EEVEE_C1_TRANSITION_REPORT',
      json.dumps(report,sort_keys=True),flush=True)
