"""Real Bforartists EEVEE ORTHO regression: rotate view without moving camera.

Previous ORBIT shader incorrectly selected the same atlas image for all
three poses because it used world camera POSITION for ortho direction.
This test fails the old implementation and passes the camera-orientation
selection, without changing the proxy transform or using three cards.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simplify.capture import object_frame
from simplify.orbit import orbit_basis, AZIMUTH_COUNT, ELEVATION_COUNT
from simplify.atlas import make_atlas
from simplify.volumetric import make_volumetric_proxy

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 4
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'

bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
center, _, rotation = object_frame(source)
data = bpy.data.cameras.new('Fixed-position ortho camera')
data.type = 'ORTHO'
data.ortho_scale = 6.0
camera = bpy.data.objects.new('Fixed-position ortho camera', data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.rotation_mode = 'QUATERNION'
camera.location = (0.0, -6.0, 0.0)

resolution = 16
tiles = []
for elevation in range(ELEVATION_COUNT):
    for azimuth in range(AZIMUTH_COUNT):
        _, _, outward = orbit_basis(rotation, azimuth, elevation)
        color = (.5 + .34*outward.x,
                 .5 + .34*outward.y,
                 .5 + .34*outward.z, 1.0)
        tiles.append(array('f',color)*(resolution*resolution))
image = make_atlas(tiles, resolution)
proxy = make_volumetric_proxy(
    source,(center,6.,rotation),image,None,0,1,resolution,camera,
    'ORBIT_ENVELOPE',16)
source.hide_render = True
source.hide_set(True)
initial_transform = tuple(tuple(row) for row in proxy.matrix_world)
assert not proxy.constraints
assert proxy.active_material['simplify_static_ray_envelope']
values = {}
with tempfile.TemporaryDirectory(prefix='simplify_ortho_orbit_') as output:
    for degrees in (-10,0,10):
        az = math.radians(degrees)
        right = (math.cos(az), math.sin(az), 0.0)
        up = (0.0, 0.0, 1.0)
        outward = (math.sin(az), -math.cos(az), 0.0)
        camera.rotation_quaternion = Matrix(
            (right,up,outward)).transposed().to_quaternion()
        bpy.context.view_layer.update()
        assert tuple(tuple(row) for row in proxy.matrix_world) == initial_transform
        path = Path(output)/('orthographic_%+03d.png'%degrees)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(path),check_existing=False)
        try:
            x,y = img.size[0]//2,img.size[1]//2
            idx = 4*(y*img.size[0]+x)
            values[degrees] = tuple(img.pixels[idx+j] for j in range(4))
        finally:
            bpy.data.images.remove(img)

assert all(p[3]>.85 for p in values.values()), 'No center coverage'
# A directional atlas lets us validate ABSOLUTE capture orientation,
# not merely that the color changes. Before the sign correction the
# camera showed the reverse of these expected capture directions.
assert values[10][0]>values[0][0]>values[-10][0], (
    'Ortho atlas source direction is reversed or stale', values)
assert values[10][0]-values[-10][0]>.07, (
    'Ortho view-change response too weak', values)
assert values[-10][0]<.46 and values[10][0]>.54, (
    'Expected sign of camera world +X for +10 degree yaw', values)
assert abs(values[0][0]-.5)<.02
assert tuple(tuple(row) for row in proxy.matrix_world)==initial_transform
print('SIMPLIFY_ORTHO_FIXED_CAMERA_VIEW_ROTATION_PASS', values, flush=True)
