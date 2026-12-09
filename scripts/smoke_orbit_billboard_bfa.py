"""Fast target-Eevee pole/seam and front-facing geometry smoke for ORBIT.

Runs the production atlas shader on synthetic directional view colors.
This is NOT a Suzanne shape/fidelity pass; the full QA remains separately
blocking. Avoids 324 expensive source renders for each plumbing regression.
"""
from array import array
from pathlib import Path
import math
import sys
import tempfile

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import simplify
from simplify.capture import object_frame
from simplify.layout import atlas_grid
from simplify.orbit import AZIMUTH_COUNT, ELEVATION_COUNT, VIEWS_PER_SOURCE, orbit_basis
from simplify.volumetric import make_volumetric_proxy
from simplify.view_tracking import _align

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'

bpy.ops.mesh.primitive_monkey_add()
source = bpy.context.object
source.name = 'ORBIT_P0_Suzanne_source'
center, original_side, rotation = object_frame(source)
cam_data = bpy.data.cameras.new('ORBIT P0 Camera')
cam = bpy.data.objects.new('ORBIT P0 Camera', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 55
cam.location = center + Vector((5.0, -5.0, 3.0))
cam.rotation_euler = (center-cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.view_layer.update()

resolution = 16
columns, rows = atlas_grid(VIEWS_PER_SOURCE, resolution)
w, h = columns * resolution, rows * resolution
pixels = array('f', [0.0]) * (w * h * 4)
for e in range(ELEVATION_COUNT):
    for a in range(AZIMUTH_COUNT):
        _, _, outward = orbit_basis(rotation, a, e)
        col = (a + AZIMUTH_COUNT * e) % columns
        row = (a + AZIMUTH_COUNT * e) // columns
        color = (.5 + .25 * outward.x, .5 + .25 * outward.y,
                 .5 + .25 * outward.z, 1.0)
        for ty in range(resolution):
            for tx in range(resolution):
                pos = 4 * ((row * resolution + ty) * w +
                           col * resolution + tx)
                pixels[pos:pos+4] = array('f', color)
atlas = bpy.data.images.new('P0 Directional View Atlas',
                            width=w, height=h, alpha=True)
atlas.pixels.foreach_set(pixels)
# A single physical card; the atlas has all directions, INCLUDING both poles.
capture_span = 4.0
proxy = make_volumetric_proxy(source, (center, capture_span, rotation),
                              atlas, None, 0, 1, resolution, cam,
                              'ORBIT', 8)
assert len(proxy.data.polygons) == 1, 'Expected exactly one physical quad'
assert not any(c.type == 'TRACK_TO' for c in proxy.constraints), (
    'ORBIT must not be constrained only to the scene camera')
mat = proxy.active_material
assert mat['simplify_projection_revision'] == 'PERSPECTIVE_REPROJECT_4'
assert mat['simplify_capture_perspective'] is True
assert mat['simplify_capture_distance'] > 0
assert mat['simplify_pole_captures_per_pole'] == 1
for pole in (0, ELEVATION_COUNT - 1):
    canonical = orbit_basis(rotation, 0, pole)
    for azimuth in range(1, AZIMUTH_COUNT):
        rotated = orbit_basis(rotation, azimuth, pole)
        for vec_a, vec_b in zip(canonical, rotated):
            assert (vec_a - vec_b).length < 1e-6, (
                'Polar basis changes with undefined azimuth', pole, azimuth)
assert mat.blend_method == 'BLEND', 'Orbit must not have hard alpha clip'
assert len([n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']) == 4
source.hide_render = True
source.hide_set(True)

def sample(az, el, directory):
    a, e = math.radians(az), math.radians(el)
    normal = Vector((math.cos(e)*math.cos(a),
                     math.cos(e)*math.sin(a), math.sin(e)))
    cam.location = center + normal * 6.0
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    # The same public view rotation updater used by the viewport timer.
    _align(scene, cam.matrix_world.to_quaternion())
    bpy.context.view_layer.update()
    card_normal = proxy.matrix_world.to_quaternion() @ Vector((0,0,1))
    assert card_normal.dot(normal) >= .9999, (
        'Billboard edge visible', az, el, card_normal[:], normal[:])
    scene.render.filepath = str(directory / ('orbit_%04d_%04d.png' %
                                          (round(az*10),round((el+90)*10))))
    bpy.ops.render.render(write_still=True)
    loaded = bpy.data.images.load(scene.render.filepath, check_existing=False)
    try:
        cx, cy = loaded.size[0]//2, loaded.size[1]//2
        idx = 4 * (cy * loaded.size[0] + cx)
        result = tuple(loaded.pixels[idx + i] for i in range(4))
        assert result[3] > .75, ('Center alpha missing', az, el, result)
        return result
    finally:
        bpy.data.images.remove(loaded)

# Validate both longitudes and the two exact poles (not just front profile).
simplify.register()
try:
    with tempfile.TemporaryDirectory(prefix='simplify_orbit_p0_') as output:
        directory = Path(output)
        front = sample(270, 0, directory)
        back = sample(90, 0, directory)
        north = sample(0, 90, directory)
        south = sample(0, -90, directory)
        seam_l = sample(359.8, 0, directory)
        seam_r = sample(.2, 0, directory)
        polar_l = sample(0, 89.9, directory)
        polar_r = sample(90, 89.9, directory)
        south_l = sample(0, -89.9, directory)
        south_r = sample(90, -89.9, directory)
        bin_l = sample(9.8, 0, directory)
        bin_r = sample(10.2, 0, directory)
        assert abs(front[1]-back[1]) > .12, ('front/back not distinct', front,back)
        assert abs(north[2]-south[2]) > .12, ('north/south not distinct',north,south)
        assert max(abs(a-b) for a,b in zip(seam_l,seam_r)) < .07, (
            'seam jump',seam_l,seam_r)
        assert max(abs(a-b) for a,b in zip(polar_l,polar_r)) < .08, (
            'north pole jump', polar_l, polar_r)
        assert max(abs(a-b) for a,b in zip(south_l,south_r)) < .08, (
            'south pole jump', south_l, south_r)
        assert max(abs(a-b) for a,b in zip(bin_l,bin_r)) < .05, (
            'azimuth tile boundary jump', bin_l, bin_r)
        print('SIMPLIFY_ORBIT_POLE_ROLL_SMOKE_PASS', front, back,
              north, south, flush=True)
finally:
    simplify.unregister()
