"""Bforartists 3.5.1 EEVEE: fixed envelope, free-orbit shader ray projection.

This test uses synthetic angular colors but an actual XYZ tile baked from
Suzanne. It verifies that a 6-face CLOSED mesh stays entirely STATIC while
EEVEE independently shades every view ray from front/back/left/right,
both poles and the azimuth seam. It is not a full Suzanne fidelity gate.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector, Quaternion

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import simplify
from simplify.atlas import make_atlas
from simplify.baked_correspondence import bake_position_tile
from simplify.capture import object_frame
from simplify.orbit import (AZIMUTH_COUNT,ELEVATION_COUNT,VIEWS_PER_SOURCE,
                            orbit_basis)
from simplify.volumetric import make_volumetric_proxy
from simplify.operators import _remove_proxy
from simplify.quality_metrics import midpoint_visible_rgba_mae

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=8
scene.render.resolution_x=64
scene.render.resolution_y=64
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
source.name='Static Envelope Suzanne'
center,source_side,rotation=object_frame(source)
cam_data=bpy.data.cameras.new('Envelope test camera')
cam_data.type='PERSP'
cam_data.lens=55
camera=bpy.data.objects.new('Envelope test camera',cam_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera.rotation_mode='QUATERNION'
distance=8.0
capture_span=2*distance*math.tan(cam_data.angle_x/2.0)
resolution=16

def aim(az,el):
    right,up,out=orbit_basis(rotation,az,el)
    camera.location=center+out*distance
    camera.rotation_quaternion=Matrix(
        (right,up,out)).transposed().to_quaternion()
    bpy.context.view_layer.update()
    return out

aim(0,4)
data_tiles=[]
for elev in range(ELEVATION_COUNT):
    for az in range(AZIMUTH_COUNT):
        _,_,out=orbit_basis(rotation,az,elev)
        # Unlike a solid-color tile, a spatially asymmetric marker
        # detects wrong capture roll, UV twists and discontinuities.
        # The smooth RGB gradients encode both local pixel coordinates
        # and continuous world-view direction.
        tile=array('f')
        for ty in range(resolution):
            v=(ty+.5)/resolution
            for tx in range(resolution):
                u=(tx+.5)/resolution
                tile.extend((
                    .24+.32*u+.23*out.x+.08*u*v,
                    .24+.32*v+.23*out.y+.08*u*(1.-v),
                    .32+.17*u*(1.-v)+.15*out.z,
                    1.0,
                ))
        data_tiles.append(tile)
image=make_atlas(data_tiles,resolution)
right,up,out=orbit_basis(rotation,0,4)
positions,hits=bake_position_tile(
    source,center,rotation,right,up,out,capture_span,
    distance,resolution)
assert hits>=12,('insufficient Suzanne XYZ bake',hits)
position_image=make_atlas([positions]*VIEWS_PER_SOURCE,resolution,
                          data=True,position=True)
source.hide_render=True
source.hide_set(True)
simplify.register()
proxies=[]
try:
    with tempfile.TemporaryDirectory(prefix='simplify_envelope_') as workdir:
        for mode in ('ORBIT_ENVELOPE','ORBIT_XYZ_ENVELOPE'):
            proxy=make_volumetric_proxy(
                source,(center,capture_span,rotation),image,
                position_image if mode=='ORBIT_XYZ_ENVELOPE' else None,
                0,1,resolution,camera,mode,16)
            proxies.append(proxy)
            assert proxy['simplify_kind']=='STATIC_ORBIT_ENVELOPE_POC'
            assert proxy['simplify_projection_method']==mode
            assert len(proxy.data.vertices)==8
            assert len(proxy.data.polygons)==6
            assert all(len(p.vertices)==4 for p in proxy.data.polygons)
            assert not proxy.constraints
            assert not any(obj.get('simplify_kind')=='SINGLE_ORBIT_POC'
                           for obj in scene.objects)
            mat=proxy.active_material
            assert mat['simplify_static_ray_envelope']
            assert mat['simplify_angular_interpolation']=='C1_SMOOTHSTEP'
            assert mat['simplify_angular_weight_derivative_zero_at_bins']
            assert not mat.use_backface_culling
            assert mat['simplify_envelope_camera_side_gate']
            assert mat['simplify_envelope_near_clip_margin']==.25
            assert mat.blend_method=='BLEND'
            assert mat['simplify_projection_revision']==(
                'XYZ_STATIC_RAY_ENVELOPE_4'
                if 'XYZ' in mode else 'STATIC_RAY_ENVELOPE_4')
            assert sum(n.type=='TEX_IMAGE' for n in mat.node_tree.nodes)==(
                24 if 'XYZ' in mode else 4)
            matrix_before=tuple(tuple(v for v in row) for row in proxy.matrix_world)
            center_colors={}
            alpha_masks={}
            rendered_bytes={}
            for az,el in (
                    (0,4),(9,4),(18,4),(27,4),
                    (0,0),(0,8),(9,8),(18,0),(35,4),(0,4),
                    (4,4),(5,4),(4,7),(4,1),
                    # 0.2-0.4 degree probes around azimuth seam,
                    # interpolation bin boundaries and BOTH poles.
                    (35.98,4),(0.02,4),
                    (4.98,4),(5.02,4),
                    (0,7.99),(0,8.01),
                    (0,-0.01),(0,0.01),
                    (18,7.99)):
                aim(az,el)
                current=tuple(tuple(v for v in row)
                              for row in proxy.matrix_world)
                assert current==matrix_before,(
                    'Envelope moved during orbit',mode,az,el)
                path=Path(workdir)/('%s_%06.2f_%06.2f.png'%(mode,az,el))
                scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
                loaded=bpy.data.images.load(str(path),check_existing=False)
                try:
                    x=loaded.size[0]//2
                    y=loaded.size[1]//2
                    idx=4*(y*loaded.size[0]+x)
                    pixel=tuple(loaded.pixels[idx+j] for j in range(4))
                    assert pixel[3]>.85,(
                        'Missing ray envelope at center',mode,az,el,pixel)
                    center_colors[(az,el)]=pixel
                    # Every view must retain the SAME filled screen
                    # coverage, not just an opaque center pixel.
                    xs,ys=loaded.size
                    full=array('f',[0.0])*(xs*ys*4)
                    loaded.pixels.foreach_get(full)
                    frame=bytes(max(0,min(255,round(value*255)))
                                for value in full)
                    rendered_bytes[(az,el)]=frame
                    alpha_masks[(az,el)]=frozenset(
                        i for i in range(xs*ys) if frame[i*4+3]>=128)
                finally:
                    bpy.data.images.remove(loaded)
            first_mask=alpha_masks[(0,4)]
            for pose, mask in alpha_masks.items():
                intersection=len(first_mask & mask)
                union=len(first_mask | mask)
                iou=intersection/union if union else 1.0
                assert iou>.985, (
                    'Static shell changed visible full-screen coverage',
                    mode,pose,iou)
            # Keep all channels continuous across seams/poles when the
            # source atlas holds a smooth analytical directional color.
            for left,right in (
                    ((35.98,4),(0.02,4)),
                    ((4.98,4),(5.02,4)),
                    ((0,7.99),(0,8.01)),
                    ((0,-0.01),(0,0.01))):
                delta=max(abs(a-b) for a,b in
                          zip(center_colors[left],center_colors[right]))
                assert delta < .05, (
                    'Visible hard color jump across direction boundary',
                    mode,left,right,delta)
            # Measure visible RGB premultiplied by alpha; the source
            # atlas is asymmetric, so this catches roll-flips that
            # uniform angular color tiles cannot reveal.
            triplets=(
                ((35.98,4),(0,4),(0.02,4),'azimuth seam'),
                ((4.98,4),(5,4),(5.02,4),'azimuth tile boundary'),
                ((0,7.99),(0,8),(0,8.01),'north pole'),
                ((0,-0.01),(0,0),(0,0.01),'south pole'),
            )
            for before,mid,after,label in triplets:
                motion=midpoint_visible_rgba_mae(
                    rendered_bytes[before],rendered_bytes[mid],
                    rendered_bytes[after])
                print('STATIC_ENVELOPE_ASYMMETRIC_TRANSITION',
                      mode,label,motion,flush=True)
                assert motion['visible_rgba_mae'] < 2.0, (
                    'Abrupt visible texture/alpha pop at angular boundary',
                    mode,label,motion)

            # At the POLE the camera itself may roll with nearly no
            # position change. Ensure shader projection tracks the roll,
            # again using an asymmetric texture rather than solid color.
            rolls={}
            for roll_degrees in (-.2,0.,.2):
                aim(0,8)
                camera.rotation_quaternion=(
                    camera.rotation_quaternion @ Quaternion(
                        (0.0,0.0,1.0),math.radians(roll_degrees)))
                bpy.context.view_layer.update()
                assert tuple(tuple(v for v in row)
                             for row in proxy.matrix_world)==matrix_before
                path=Path(workdir)/('%s_roll_%+05.1f.png'%(
                    mode,roll_degrees))
                scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
                roll_image=bpy.data.images.load(
                    str(path),check_existing=False)
                try:
                    vals=array('f',[0.0])*(64*64*4)
                    roll_image.pixels.foreach_get(vals)
                    rolls[roll_degrees]=bytes(
                        max(0,min(255,round(value*255))) for value in vals)
                finally:
                    bpy.data.images.remove(roll_image)
            roll_motion=midpoint_visible_rgba_mae(
                rolls[-.2],rolls[0.],rolls[.2])
            print('STATIC_ENVELOPE_POLAR_ROLL_TRANSITION',mode,
                  roll_motion,flush=True)
            assert roll_motion['visible_rgba_mae'] < 2.0, (
                'Abrupt texture change on camera-only polar roll',
                mode,roll_motion)
            assert (abs(center_colors[(0,4)][0]-
                        center_colors[(18,4)][0])>.15),(
                'Camera-directed source view selection did not change',mode)
            proxy.hide_render=True
            proxy.hide_set(True)
            print('STATIC_ENVELOPE_EEVEE_PASS',mode,
                  '23 directions + 3 polar rolls, asymmetric UV atlas, 6 fixed faces',
                  'source XYZ hits',hits,flush=True)
finally:
    for proxy in proxies:
        if proxy.name in bpy.data.objects:
            _remove_proxy(proxy)
    simplify.unregister()
assert not any(obj.get('simplify_kind') for obj in scene.objects)
assert not any(im.get('simplify_owned_atlas') for im in bpy.data.images)
print('STATIC_ENVELOPE_CLEANUP_PASS',flush=True)
