"""True Bforartists EEVEE zoom-through-shell regression (not a fidelity gate).

A 50%-opaque single-color atlas must remain 50%-opaque while the camera
crosses the envelope surface. With backface culling, the impostor DISAPPEARS
inside. Without per-face alpha gating, alpha becomes ~75% outside because
two shell surfaces are composited. Test near the clipping/switch boundaries.
"""
from array import array
from pathlib import Path
import tempfile
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simplify.capture import object_frame
from simplify.atlas import make_atlas
from simplify.orbit import VIEWS_PER_SOURCE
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
bpy.ops.mesh.primitive_monkey_add()
source=bpy.context.object
center,_,rotation=object_frame(source)
data=bpy.data.cameras.new('Zoom-through envelope')
data.lens=55
camera=bpy.data.objects.new('Zoom-through envelope',data)
scene.collection.objects.link(camera)
scene.camera=camera
color=array('f',(.8,.4,.2,.5))*(16*16)
image=make_atlas([color]*VIEWS_PER_SOURCE,16)
proxy=make_volumetric_proxy(
    source,(center,5.,rotation),image,None,0,1,16,camera,
    'ORBIT_ENVELOPE',16)
source.hide_render=True
source.hide_set(True)
mat=proxy.active_material
assert mat['simplify_envelope_camera_side_gate']
assert mat['simplify_envelope_near_clip_margin']==.25
assert mat['simplify_projection_revision']=='STATIC_RAY_ENVELOPE_6'
assert not mat.use_backface_culling
assert not proxy.constraints
before=tuple(tuple(row) for row in proxy.matrix_world)
alphas={}
with tempfile.TemporaryDirectory(prefix='simplify_shell_zoom_') as output:
    for dist in (8.,4.,3.001,2.999,2.751,2.749,2.,1.,.5):
        camera.location=center+Vector((0.,-dist,0.))
        camera.rotation_euler=(
            center-camera.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        assert tuple(tuple(row) for row in proxy.matrix_world)==before
        path=Path(output)/('shell_zoom_%.3f.png'%dist)
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(str(path),check_existing=False)
        try:
            x,y=im.size[0]//2,im.size[1]//2
            at=4*(y*im.size[0]+x)
            rgba=tuple(im.pixels[at+i] for i in range(4))
            alphas[dist]=rgba[3]
            assert .46 < rgba[3] < .54, (
                'Impostor vanished or was double-composited while zooming',
                dist,rgba)
        finally:
            bpy.data.images.remove(im)
print('SIMPLIFY_STATIC_SHELL_ZOOM_THROUGH_PASS',alphas,flush=True)
