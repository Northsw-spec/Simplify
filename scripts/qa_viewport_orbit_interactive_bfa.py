"""MANUAL GUI-ONLY Bforartists 3.5.1 P0 viewport orbit evidence capture.

Run from the graphical Bforartists Text Editor (NOT -b). Generate a
static Simplify ORBIT_ENVELOPE / ORBIT_XYZ_ENVELOPE proxy first and
restore nothing while recording. A free viewport cannot be verified by
a scene-camera render test. This instrument modifies the viewport only,
restores its original pose, and saves genuine UI screenshot sequences.

Optional environment variables before executing:
  SIMPLIFY_VIEWPORT_DENSE=1        all 36 capture bins at elevations 1..7
  SIMPLIFY_VIEWPORT_MAX_FRAMES=1000    explicit budget for dense
  SIMPLIFY_VIEWPORT_OUT=/absolute/output/path

Even a successful synthetic pose scan does not emulate physically moving
a mouse fast enough to verify interactive redraw cadence or every
uncountable camera pose. Inspect images/video manually and treat P0
as NOT VERIFIED until all actual interactive acceptance gates pass.
"""
from pathlib import Path
import json
import math
import os
import time

import bpy
from mathutils import Matrix, Vector

if bpy.app.background:
    raise RuntimeError('P0 viewport QA requires graphical Bforartists UI')

window=bpy.context.window
if window is None:
    raise RuntimeError('No real UI window')
area=next((a for a in window.screen.areas if a.type=='VIEW_3D'),None)
if area is None:
    raise RuntimeError('Open a 3D viewport in the current Bforartists window')
space=area.spaces.active
rv=space.region_3d
if rv is None:
    raise RuntimeError('No RegionView3D')

proxy=next((obj for obj in bpy.context.scene.objects
            if obj.get('simplify_kind')=='STATIC_ORBIT_ENVELOPE_POC'
            and not obj.hide_get()),None)
if proxy is None:
    raise RuntimeError('Generate and show a static ORBIT_ENVELOPE proxy first')
mode=proxy.get('simplify_projection_method')
if mode not in {'ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'}:
    raise RuntimeError('Wrong proxy mode')
center=proxy.matrix_world.translation.copy()
dense=os.environ.get('SIMPLIFY_VIEWPORT_DENSE','0')=='1'
budget=int(os.environ.get('SIMPLIFY_VIEWPORT_MAX_FRAMES','256'))
if budget<=0 or budget>10000:
    raise ValueError('Unsafe screenshot budget')
root=Path(os.environ.get(
    'SIMPLIFY_VIEWPORT_OUT',str(Path.home()/'simplify_p0_viewport_qa')))
root.mkdir(parents=True,exist_ok=True)

def basis(az,el):
    a=math.radians(az)
    e=math.radians(el)
    out=Vector((math.cos(e)*math.cos(a),
                math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    return out,right

def pole_cross(a,delta,sign):
    az=math.radians(a)
    ang=math.radians(delta)
    flat=Vector((math.cos(az),math.sin(az),0.))
    out=flat*math.sin(ang)+Vector((0.,0.,sign))*math.cos(ang)
    right=Vector((-math.sin(az),math.cos(az),0.))
    return out,right

def pole_roll(angle,sign):
    roll=math.radians(angle)
    return (Vector((0.,0.,sign)),
            Vector((math.cos(roll),sign*math.sin(roll),0.)))

poses=[]
for elevation_index in (range(1,8) if dense else (4,7)):
    el=-90.+elevation_index*22.5
    for bin_index in range(36):
        az=10.*bin_index
        for d in (-.2,0.,.2):
            out,right=basis(az+d,el)
            poses.append(('az_%d_%02d'%(elevation_index,bin_index),
                          az+d,el,out,right,8.))
for sign,name in ((1,'north'),(-1,'south')):
    for az in (0.,90.,180.,270.):
        for d in (-.2,0.,.2):
            out,right=pole_cross(az,d,sign)
            poses.append(('%s_pole_%d'%(name,az),
                          az,90.*sign,out,right,8.))
    for angle in (-.2,0.,.2):
        out,right=pole_roll(angle,sign)
        poses.append(('%s_roll'%name,0.,90.*sign,out,right,8.))
# Zoom across near/far shell selection without going to zero view_distance.
for dist in (3.005,3.,2.995,2.755,2.75,2.745):
    out,right=basis(0.,0.)
    poses.append(('shell_zoom',0.,0.,out,right,dist))
if len(poses)>budget:
    raise RuntimeError(
        'P0 GUI screenshot run needs %d frames, explicit budget is %d; '
        'increase SIMPLIFY_VIEWPORT_MAX_FRAMES to opt in'%
        (len(poses),budget))

state=(rv.view_rotation.copy(),rv.view_location.copy(),
       rv.view_distance,rv.view_perspective)
manifest={
    'engine_target':'Bforartists 3.5.1 interactive VIEW_3D',
    'proxy':proxy.name,'method':mode,
    'matrix_remained_static':True,
    'dense':dense,'expected_frames':len(poses),
    'viewport_rendered_fast_interactive_motion_verified':False,
    'human_snap_free_360_accepted':False,
    'warning':'redraw + screenshot IO time is NOT actual interactive FPS',
    'frames':[],
}
original_proxy_matrix=proxy.matrix_world.copy()
try:
    rv.view_perspective='PERSP'
    rv.view_location=center
    for i,(label,az,el,out,right,dist) in enumerate(poses):
        if proxy.matrix_world!=original_proxy_matrix:
            raise AssertionError('The P0 raster shell unexpectedly moved')
        up=out.cross(right).normalized()
        orientation=Matrix((right,up,out)).transposed().to_quaternion()
        rv.view_rotation=orientation
        rv.view_distance=dist
        filename=root/('%04d_%s.png'%(i,label))
        started=time.perf_counter()
        with bpy.context.temp_override(window=window,area=area):
            bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
            bpy.ops.screen.screenshot(filepath=str(filename),full=False)
        elapsed=time.perf_counter()-started
        if not filename.is_file():
            raise AssertionError('Viewport screenshot missing '+str(filename))
        manifest['frames'].append({
            'index':i,'track':label,'azimuth':az,'elevation':el,
            'viewport_distance':dist,'redraw_plus_png_wall_seconds':elapsed,
            'screenshot':filename.name})
finally:
    rv.view_rotation=state[0]
    rv.view_location=state[1]
    rv.view_distance=state[2]
    rv.view_perspective=state[3]
    area.tag_redraw()
    (root/'manifest.json').write_text(
        json.dumps(manifest,indent=2),encoding='utf-8')
print('SIMPLIFY_INTERACTIVE_VIEWPORT_P0_QA_CAPTURED',
      {'directory':str(root),'frames':len(manifest['frames']),
       'full_360_snapfree_verified':False})
