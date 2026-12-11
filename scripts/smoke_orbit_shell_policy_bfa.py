"""Research two independently motivated P0 raster shell face policies.

LEGACY_SWITCH chooses near/far by a hard camera-inside threshold.
BACKFACE_ONLY uses only exit faces, risking far clipping.
SOFT_SWITCH crossfades near/far shell alpha analytically without an abrupt
camera distance threshold, retaining the near surface at short far clips.
All are research candidates; scene-depth/occlusion remains unverified.
Real Bforartists 3.5.1 EEVEE, not a pure math or launch-only check.
No policy is promoted to release by this experiment.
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
from simplify.orbit import orbit_basis,AZIMUTH_COUNT,ELEVATION_COUNT
from simplify.volumetric import make_volumetric_proxy
from simplify.quality_metrics import compare_rgba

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
data=bpy.data.cameras.new('P0 shell face policy comparison')
data.lens=55
camera=bpy.data.objects.new('P0 shell face policy comparison',data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
resolution=16
tiles=[]
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        _,_,out=orbit_basis(rotation,azimuth,elevation)
        pixels=array('f',(.50+.24*out.x,
                          .50+.24*out.y,
                          .50+.24*out.z,.50))*(resolution*resolution)
        tiles.append(pixels)
atlas=make_atlas(tiles,resolution)

def view(pos,out,right):
    out=Vector(out).normalized()
    right=Vector(right).normalized()
    camera.location=center+Vector(pos)
    camera.rotation_quaternion=Matrix(
        (right,out.cross(right),out)).transposed().to_quaternion()
    bpy.context.view_layer.update()

def samples(path):
    img=bpy.data.images.load(str(path),check_existing=False)
    try:
        full=array('f',[0.]*(img.size[0]*img.size[1]*4))
        img.pixels.foreach_get(full)
        return bytes(max(0,min(255,round(value*255))) for value in full)
    finally:
        bpy.data.images.remove(img)

def alpha(frame):
    return frame[4*((64//2)*64+64//2)+3]/255.

q=math.sqrt(.5)
cases={}
for dist in (8.,3.20,3.15,3.025,3.005,3.,2.995,2.95,2.90,2.875,2.8,2.755,2.75,2.745,.5,0.):
    cases['axis_%.3f'%dist]=((dist,0.,0.),(1.,0.,0.),(0.,1.,0.))
for dist in (3.005,3.,2.995):
    cases['diagonal_%.3f'%dist]=((dist,dist,0.),(q,q,0.),(-q,q,0.))
for az,elev,label in ((90.,0.,'y_axis'),(0.,90.,'north_pole'),
                       (0.,-90.,'south_pole')):
    a,e=math.radians(az),math.radians(elev)
    out=Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    cases[label]=(out*8.,out,right)

source.hide_render=True
source.hide_set(True)
results={}
frames={}
proxies=[]
with tempfile.TemporaryDirectory(prefix='simplify_facepolicy_') as output:
    for policy in ('LEGACY_SWITCH','BACKFACE_ONLY','SOFT_SWITCH'):
        view(*cases['axis_8.000'])
        proxy=make_volumetric_proxy(
            source,(center,5.,rotation),atlas,None,0,1,
            resolution,camera,'ORBIT_ENVELOPE',16,
            p0_shell_face_policy=policy)
        proxies.append(proxy)
        assert not proxy.constraints
        assert proxy.active_material['simplify_envelope_face_policy']==policy
        assert proxy.active_material['simplify_envelope_camera_side_gate']==(
            policy!='BACKFACE_ONLY')
        assert proxy.active_material['simplify_envelope_soft_width']==(
            .25 if policy=='SOFT_SWITCH' else 0.)
        if policy=='SOFT_SWITCH':
            assert proxy.active_material['simplify_envelope_capture_near_clip']==(
                camera.data.clip_start)
            assert proxy.active_material['simplify_envelope_soft_transfer_start'] >= (
                proxy.active_material['simplify_near_center_radius']/.65 +
                camera.data.clip_start*1.5)
        before=tuple(tuple(row) for row in proxy.matrix_world)
        results[policy]={}
        for name,(pos,out,right) in cases.items():
            view(pos,out,right)
            assert tuple(tuple(row) for row in proxy.matrix_world)==before
            path=Path(output)/('%s_%s.png'%(policy,name))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            data_rgba=samples(path)
            frames[(policy,name)]=data_rgba
            value=alpha(data_rgba)
            assert .40<value<.60,(policy,name,value)
            if policy=='SOFT_SWITCH':
                assert abs(value-.5)<.045,(
                    'Two-surface alpha compensation failed',name,value)
            results[policy][name]=value
        # Both policies run under identical scene + camera, but only
        # backface-only eliminates the finite camera-side switch.
        proxy.hide_render=True
        proxy.hide_set(True)
    differences={
        policy:{
            name:compare_rgba(frames['LEGACY_SWITCH',name],
                              frames[policy,name])
            for name in cases
        }
        for policy in ('BACKFACE_ONLY','SOFT_SWITCH')
    }
    # Expose an independent failure mode: the far/exit face can be clipped
    # when near face would remain in range. This is measured, not suppressed.
    clip_results={}
    data.clip_end=8.0
    for policy,proxy in zip(('LEGACY_SWITCH','BACKFACE_ONLY','SOFT_SWITCH'),proxies):
        proxy.hide_render=False
        proxy.hide_set(False)
        view(*cases['axis_8.000'])
        path=Path(output)/('%s_farclip.png'%policy)
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        clip_results[policy]=alpha(samples(path))
        proxy.hide_render=True
        proxy.hide_set(True)
assert clip_results['BACKFACE_ONLY']<.01,clip_results
assert abs(clip_results['SOFT_SWITCH']-
           clip_results['LEGACY_SWITCH'])<.055,clip_results
print('P0_SHELL_POLICY_REAL_EEVEE_RESEARCH_PASS',{
    'cases':len(cases),
    'center_alpha':results,
    'rgba_differences':differences,
    'short_far_clip_center_alpha':clip_results,
    'depth_occlusion_not_verified':True,
    'complete_360_p0_not_verified':True},flush=True)
