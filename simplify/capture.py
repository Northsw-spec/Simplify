"""Six-view orthographic material capture for Bforartists 3.5.1.

This is not a UV bake. It renders the actual evaluated object from six
orthographic views, so original meshes do not need UV maps. The capture
uses a temporary scene and never alters the user's main render settings.
"""

from array import array
from contextlib import contextmanager
import os
import tempfile

import bpy
from mathutils import Vector, Matrix

from .projection import FACE_BASIS

from .layout import FACES

AXES = {
    "POS_X": Vector((1, 0, 0)),
    "NEG_X": Vector((-1, 0, 0)),
    "POS_Y": Vector((0, 1, 0)),
    "NEG_Y": Vector((0, -1, 0)),
    "POS_Z": Vector((0, 0, 1)),
    "NEG_Z": Vector((0, 0, -1)),
}


def object_frame(source):
    """Determine a conservative world-space capture frame from the local AABB."""
    points = [source.matrix_world @ Vector(corner) for corner in source.bound_box]
    if not points:
        raise ValueError("Cannot determine a bounding box for this object")
    center = sum(points, Vector((0.0, 0.0, 0.0))) / len(points)
    rotation = source.matrix_world.to_quaternion()
    directions = [rotation @ Vector((1, 0, 0)),
                  rotation @ Vector((0, 1, 0)),
                  rotation @ Vector((0, 0, 1))]
    spans = []
    for axis in directions:
        projections = [point.dot(axis) for point in points]
        spans.append(max(projections) - min(projections))
    # Use a congruent virtual cube/capture extent. The former 10% margin
    # placed every real object face inside the virtual volume and introduced
    # clear seams where the ray-box shader sampled empty atlas margins.
    # This still needs replacement with evaluated per-axis depth bounds for
    # non-cubic sources and antialiased atlas padding in a later milestone.
    side = max(max(spans), 0.01)
    return center, side, rotation


def face_orientation(rotation, face):
    """Return the world-space right/up/out vectors of the capture camera."""
    outward, right, up = (rotation @ Vector(values) for values in FACE_BASIS[face])
    return right, up, outward


def face_camera_rotation(rotation, face):
    """Stable camera orientation even when viewed straight along +/-Y.

    Columns are right, up and backward/outward.  Every frame is explicit,
    so the shader and capture never disagree about the sign of a texture UV.
    """
    right, up, outward = face_orientation(rotation, face)
    return Matrix((right, up, outward)).transposed().to_quaternion()


@contextmanager
def temporary_render_scene(original, resolution, samples):
    """Isolate sources and temporary lighting, with guaranteed cleanup."""
    scene = bpy.data.scenes.new("Simplify Capture (temporary)")
    camera_data = None
    camera = None
    temporary_lights = []
    try:
        scene.render.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = samples
        scene.render.resolution_x = resolution
        scene.render.resolution_y = resolution
        scene.render.resolution_percentage = 100
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.image_settings.color_depth = '8'
        scene.render.filepath = ""
        scene.world = original.world
        scene.view_settings.view_transform = 'Standard'
        # Some custom color configurations omit particular Look enum values.
        try:
            scene.view_settings.look = 'Medium High Contrast'
        except (TypeError, ValueError):
            pass
        camera_data = bpy.data.cameras.new("Simplify Capture Camera")
        camera_data.type = 'ORTHO'
        camera = bpy.data.objects.new("Simplify Capture Camera", camera_data)
        scene.collection.objects.link(camera)
        scene.camera = camera
        # These area lamps provide a predictable fallback for material captures.
        # The source scene may use an HDRI; that world is retained above.
        for n, pos, energy in (("Key", (3, -4, 5), 650),
                               ("Fill", (-4, 1, 3), 320)):
            data = bpy.data.lights.new("Simplify " + n, type='AREA')
            obj = bpy.data.objects.new("Simplify " + n, data)
            scene.collection.objects.link(obj)
            temporary_lights.append(obj)
            obj["simplify_relative_position"] = list(pos)
            obj["simplify_base_energy"] = energy
            data.shape = 'DISK'
        yield scene, camera, temporary_lights
    finally:
        # Removing the scene unlinks originals but never deletes them.
        if scene.name in bpy.data.scenes:
            bpy.data.scenes.remove(scene)
        if camera is not None and camera.name in bpy.data.objects:
            bpy.data.objects.remove(camera, do_unlink=True)
        if camera_data is not None and camera_data.name in bpy.data.cameras:
            bpy.data.cameras.remove(camera_data)
        for lamp in temporary_lights:
            data = lamp.data
            if lamp.name in bpy.data.objects:
                bpy.data.objects.remove(lamp, do_unlink=True)
            if data is not None and data.name in bpy.data.lights:
                bpy.data.lights.remove(data)


def _position_lamps(lamps, center, size):
    for lamp in lamps:
        rel = Vector(lamp["simplify_relative_position"])
        lamp.location = center + rel * max(size, 0.1)
        lamp.rotation_euler = (center - lamp.location).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.energy = float(lamp["simplify_base_energy"]) * max(size * size, 0.001)
        lamp.data.size = max(size, 0.01) * 2.0


def capture_sources(context, sources, resolution, samples):
    """Return tiles (array('f') RGBA), frames for all sources in fixed face order."""
    images = []
    frames = []
    with tempfile.TemporaryDirectory(prefix="simplify_capture_") as workdir:
        with temporary_render_scene(context.scene, resolution, samples) as (scene, camera, lamps):
            for source_number, source in enumerate(sources):
                center, side, rotation = object_frame(source)
                frames.append((center, side, rotation))
                scene.collection.objects.link(source)
                try:
                    _position_lamps(lamps, center, side)
                    camera.data.ortho_scale = side
                    camera.data.clip_start = max(0.0001, side * 0.001)
                    camera.data.clip_end = max(100.0, side * 20.0)
                    for face_number, face in enumerate(FACES):
                        right, up, outward = face_orientation(rotation, face)
                        camera.location = center + outward * side * 3.0
                        camera.rotation_euler = face_camera_rotation(rotation, face).to_euler()
                        filepath = os.path.join(workdir,
                            "%03d_%s.png" % (source_number, face))
                        scene.render.filepath = filepath
                        bpy.ops.render.render(scene=scene.name, write_still=True)
                        if not os.path.isfile(filepath):
                            raise RuntimeError("Capture render did not produce " + filepath)
                        image = bpy.data.images.load(filepath, check_existing=False)
                        try:
                            if tuple(image.size) != (resolution, resolution):
                                raise RuntimeError("Rendered frame dimensions do not match")
                            pixels = array('f', [0.0]) * (resolution * resolution * 4)
                            image.pixels.foreach_get(pixels)
                            images.append(pixels)
                        finally:
                            bpy.data.images.remove(image)
                finally:
                    scene.collection.objects.unlink(source)
    return images, frames
