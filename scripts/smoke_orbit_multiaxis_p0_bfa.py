"""P0 competing-hypothesis regression in the real Bforartists 3.5.1 EEVEE.

Tests camera paths rather than unrelated stills. Asymmetric, view-coded
capture tiles detect angular reversal; spatial gradients expose ray-UV
jumps; 50%-opaque alpha exposes shell sorting/double layers.

This deliberately does NOT declare complete 360-degree viewport P0:
it samples local *render-camera* boundaries, not free interactive VIEW_3D,
the full 36x9 genuine Suzanne atlas, or fast navigation frame timing.
"""
from array import array
from pathlib import Path
import json
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.atlas import make_atlas
from simplify.capture import object_frame
from simplify.orbit import (orbit_basis, AZIMUTH_COUNT,
                            ELEVATION_COUNT, VIEWS_PER_SOURCE)
from simplify.quality_metrics import (midpoint_visible_rgba_mae,
                                      visible_frame_difference)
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
data=bpy.data.cameras.new('P0 multi-axis camera')
data.type='PERSP'
data.lens=55
camera=bpy.data.objects.new('P0 multi-axis camera',data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
camera.location=center+Vector((8.,0.,0.))
camera.rotation_quaternion=Matrix(
    ((0.,1.,0.),(0.,0.,1.),(1.,0.,0.))).transposed().to_quaternion()
resolution=16
tiles=[]
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        _,_,out=orbit_basis(rotation,azimuth,elevation)
        tile=array('f')
        for y in range(resolution):
            for x in range(resolution):
                u=(x+.5)/resolution
                v=(y+.5)/resolution
                tile.extend((.40+.25*out.x+.12*u,
                             .40+.25*out.y+.12*v,
                             .40+.25*out.z+.03*u*v,
                             .50))
        tiles.append(tile)
assert len(tiles)==VIEWS_PER_SOURCE
atlas=make_atlas(tiles,resolution)
proxy=make_volumetric_proxy(
    source,(center,5.,rotation),atlas,None,0,1,resolution,
    camera,'ORBIT_ENVELOPE',16)
source.hide_render=True
source.hide_set(True)
assert not proxy.constraints
assert proxy.active_material['simplify_static_ray_envelope']
assert proxy.active_material['simplify_projection_revision']=='STATIC_RAY_ENVELOPE_6'
original_matrix=tuple(tuple(row) for row in proxy.matrix_world)
radius=proxy.active_material['simplify_near_center_radius']
half_extent=radius/.65
assert abs(half_extent-2.75)<.0001

def pose(location,outward,right):
    """World camera origin, back direction and physically continuous roll."""
    out=Vector(outward).normalized()
    r=Vector(right).normalized()
    assert abs(out.dot(r))<1e-6,(out,r)
    up=out.cross(r).normalized()
    camera.location=center+Vector(location)
    camera.rotation_quaternion=Matrix((r,up,out)).transposed().to_quaternion()
    bpy.context.view_layer.update()
    assert tuple(tuple(row) for row in proxy.matrix_world)==original_matrix

def sphere(az,el,d=8.):
    a,e=math.radians(az),math.radians(el)
    out=Vector((math.cos(e)*math.cos(a),
                math.cos(e)*math.sin(a),math.sin(e)))
    right=Vector((-math.sin(a),math.cos(a),0.))
    return (out*d,out,right)

def pole_cross(t,north=True):
    # Constant camera-right basis THROUGH the pole, not a look-at frame
    # recomputed from azimuth (which can introduce a fake 180-degree roll).
    angle=math.radians(t)
    out=Vector((math.sin(angle),0.,
                (1. if north else -1.)*math.cos(angle)))
    right=(0.,1.,0.)
    return (out*8.,out,right)

def roll(t,north=True):
    a=math.radians(t)
    out=Vector((0.,0.,1. if north else -1.))
    right=Vector((math.cos(a),math.sin(a),0.))
    return (out*8.,out,right)

def equator_roll(t):
    a=math.radians(t)
    out=Vector((1.,0.,0.))
    right=Vector((0.,math.cos(a),math.sin(a)))
    return (out*8.,out,right)

def axis_distance(d):
    return ((d,0.,0.),(1.,0.,0.),(0.,1.,0.))

def back_distance(fraction):
    return ((-fraction*radius,0.,0.),(1.,0.,0.),(0.,1.,0.))

def diagonal_distance(d):
    out=Vector((1.,1.,0.)).normalized()
    return (Vector((d,d,0.)),out,(-out.y,out.x,0.))

def fixed_orientation(t):
    a=math.radians(t)
    out=Vector((math.cos(a),math.sin(a),0.))
    right=Vector((-math.sin(a),math.cos(a),0.))
    return ((8.,0.,0.),out,right)

# Every tuple below is THREE equally spaced samples along a real continuous
# camera path, so the temporal midpoint score is mathematically meaningful.
# Values at 360 and +/-90 must not be remapped into a discontinuous look-at.
tracks={
    'azimuth_seam':[sphere(a,22.5) for a in (359.98,360.,360.02)],
    'azimuth_bin':[sphere(a,0.) for a in (9.98,10.,10.02)],
    'elevation_bin':[sphere(45.,e) for e in (22.48,22.5,22.52)],
    'north_pole':[pole_cross(a) for a in (-.02,0.,.02)],
    'south_pole':[pole_cross(a,False) for a in (-.02,0.,.02)],
    'north_roll':[roll(a) for a in (-.02,0.,.02)],
    'south_roll':[roll(a,False) for a in (-.02,0.,.02)],
    'equatorial_roll':[equator_roll(a) for a in (-.02,0.,.02)],
    'hard_shell_gate':[axis_distance(d) for d in (3.005,3.,2.995)],
    'actual_shell_surface':[axis_distance(d) for d in (2.755,2.75,2.745)],
    'diagonal_shell_gate':[diagonal_distance(d)
                           for d in (3.005,3.,2.995)],
    'source_center':[axis_distance(d) for d in (-.005,0.,.005)],
    'opposed_eye_plane':[back_distance(d) for d in (.499,.5,.501)],
    'far_zoom':[axis_distance(d) for d in (7.99,8.,8.01)],
    'fixed_position_yaw':[fixed_orientation(a) for a in (-.02,0.,.02)],
}

def pixels(filename):
    image=bpy.data.images.load(str(filename),check_existing=False)
    try:
        values=array('f',[0.0])*(image.size[0]*image.size[1]*4)
        image.pixels.foreach_get(values)
        return bytes(max(0,min(255,round(value*255))) for value in values)
    finally:
        bpy.data.images.remove(image)

def mid_alpha(rgba):
    width=64
    return rgba[4*((width//2)*width+width//2)+3]/255.

report={}
with tempfile.TemporaryDirectory(prefix='simplify_p0_multiaxis_') as output:
    for label,triplet in tracks.items():
        frames=[]
        for i,(location,out,right) in enumerate(triplet):
            pose(location,out,right)
            path=Path(output)/('%s_%d.png'%(label,i))
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            frames.append(pixels(path))
        score=midpoint_visible_rgba_mae(*frames)
        diffs=[visible_frame_difference(frames[a],frames[b])
               for a,b in ((0,1),(1,2))]
        alpha=[mid_alpha(frame) for frame in frames]
        report[label]={
            'premultiplied_midpoint':score,
            'first_order_visible':diffs,
            'center_alpha':alpha,
        }
        # A true 50% alpha surface must not blink out or be double layered
        # when traversing the shell, cardinal and polar boundaries.
        if label!='opposed_eye_plane':
            assert min(alpha)>.38 and max(alpha)<.62,(
                'P0 missing/double shell layer',label,alpha)
            assert max(alpha)-min(alpha)<.10,(
                'P0 alpha snap at camera boundary',label,alpha)
        else:
            assert alpha[1]<.02,('Eye-plane mask missing',alpha)
        # Generous failure threshold for *catastrophic* temporal jumps.
        # Low score alone NEVER upgrades full-sphere P0 to PASS.
        assert score['visible_rgba_mae']<3.,(
            'P0 local temporal discontinuity',label,score,alpha)
        print('P0_MULTI_AXIS_POSE',label,
              json.dumps({'midpoint':score['visible_rgba_mae'],
                          'center_alpha':alpha},
                         sort_keys=True),flush=True)

print('P0_MULTI_AXIS_EEVEE_LOCAL_PASS',
      json.dumps({'poses':len(tracks)*3,'tracks':len(tracks),
                  'source_hidden':True,'proxy_static':True,
                  'no_global_P0_acceptance':True,
                  'details':report},sort_keys=True),flush=True)
