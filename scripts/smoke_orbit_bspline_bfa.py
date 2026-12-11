"""Research-only real BFA 3.5.1 EEVEE C2/legacy C1 shader comparison.

Asymmetric uniform azimuth data isolates interpolation-weight velocity
from depth-UV parallax. It cannot certify full 360-degree viewport P0.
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
from simplify.atlas import make_atlas
from simplify.capture import object_frame
from simplify.orbit import AZIMUTH_COUNT,ELEVATION_COUNT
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
data=bpy.data.cameras.new('P0 spline candidate comparison')
data.lens=55
camera=bpy.data.objects.new('P0 spline candidate comparison',data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
resolution=16
tiles=[]
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        a=azimuth*2*math.pi/AZIMUTH_COUNT
        red=.48+.42*math.sin(5*a)
        green=.48+.42*math.cos(3*a)
        blue=.25+.06*elevation
        tile=array('f',(red,green,blue,1.))*(resolution*resolution)
        tiles.append(tile)
atlas=make_atlas(tiles,resolution)

def aim(degrees):
    a=math.radians(degrees)
    e=math.radians(22.5)
    out=Vector((math.cos(e)*math.cos(a),
                math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    camera.location=center+out*8.
    camera.rotation_quaternion=Matrix(
        (right,out.cross(right),out)).transposed().to_quaternion()
    bpy.context.view_layer.update()

aim(10.)
source.hide_render=True
source.hide_set(True)
results={}
with tempfile.TemporaryDirectory(prefix='simplify_orbit_bspline_') as output:
    for kernel in ('C1','BSPLINE_AZ'):
        proxy=make_volumetric_proxy(
            source,(center,5.,rotation),atlas,None,0,1,
            resolution,camera,'ORBIT_ENVELOPE',16,
            p0_angular_kernel=kernel)
        assert not proxy.constraints
        mat=proxy.active_material
        assert mat['simplify_angular_interpolation']==(
            'C1_SMOOTHSTEP' if kernel=='C1'
            else 'AZ_BSPLINE_C2_ELEV_C1')
        count=sum(n.type=='TEX_IMAGE' for n in mat.node_tree.nodes)
        assert count==(4 if kernel=='C1' else 8),(kernel,count)
        original_matrix=tuple(tuple(r) for r in proxy.matrix_world)
        reds={}
        for angle in (9.5,10.,10.5,359.5,360.,360.5):
            aim(angle)
            assert tuple(tuple(r) for r in proxy.matrix_world)==original_matrix
            path=Path(output)/('%s_%07.2f.png'%(kernel,angle))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            image=bpy.data.images.load(str(path),check_existing=False)
            try:
                x,y=image.size[0]//2,image.size[1]//2
                idx=4*(y*image.size[0]+x)
                rgba=tuple(image.pixels[idx+k] for k in range(4))
                assert rgba[3]>.95,(kernel,angle,rgba)
                reds[angle]=rgba[0]
            finally:
                bpy.data.images.remove(image)
        results[kernel]={
            'red_by_angle':reds,
            'bin_left_delta':reds[10.]-reds[9.5],
            'bin_right_delta':reds[10.5]-reds[10.],
            'seam_left_delta':reds[360.]-reds[359.5],
            'seam_right_delta':reds[360.5]-reds[360.],
            'texture_node_count':count}
        proxy.hide_render=True
        proxy.hide_set(True)
print('P0_C2_BSPLINE_EEVEE_RESEARCH_PASS',results,flush=True)
