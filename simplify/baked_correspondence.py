"""Experimental Bforartists 3.5 baked 3D first-hit position atlas.

Each RGBA32F pixel stores the normalized source-frame 3D hit position;
A=0 denotes no hit. A source BVH is used ONLY at bake time. The resulting
atlas is designed for later source-free shader reprojection. This module is
research groundwork: it does not yet solve self-occlusion, edge holes, or P0.
"""
from array import array
import math

import bpy
from mathutils.bvhtree import BVHTree


def bake_position_tile(source, center, source_rotation, right, up, outward,
                       span, distance, resolution, perspective=True, depsgraph=None, bvh=None):
    """Bake the first source-mesh hit for one EEVEE capture camera pose.

    RGB values encode local offsets relative to source center, rotated back
    into source axes and divided by span, then shifted by +.5. Uses the same
    bottom-left image origin as the color capture atlas.
    """
    if not isinstance(resolution, int) or resolution < 16:
        raise ValueError('Invalid capture resolution')
    if span <= 0 or distance <= 0:
        raise ValueError('Capture span and camera distance must be positive')
    if not all(math.isfinite(float(x)) for x in
               (*center, *right, *up, *outward, span, distance)):
        raise ValueError('Non-finite capture frame')
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    if bvh is None:
        bvh = BVHTree.FromObject(source, depsgraph)
    if bvh is None:
        raise ValueError('Cannot build evaluated source BVH')
    inv_source = source.matrix_world.inverted_safe()
    unrotate = source_rotation.inverted()
    world_camera = center + outward*distance
    inv_direction = inv_source.to_3x3()
    pixels = array('f', [0.0]) * (resolution*resolution*4)
    found = 0

    for y in range(resolution):
        v = (y + .5)/resolution - .5
        for x in range(resolution):
            u = (x + .5)/resolution - .5
            projected = center + span*(right*u + up*v)
            if perspective:
                origin = world_camera
                direction = (projected - origin).normalized()
            else:
                origin = projected + outward*distance
                direction = -outward
            local_origin = inv_source @ origin
            local_dir = (inv_direction @ direction).normalized()
            hit, _normal, _face, _distance = bvh.ray_cast(local_origin, local_dir)
            if hit is None:
                continue
            world_hit = source.matrix_world @ hit
            normalized = (unrotate @ (world_hit-center))/span
            i = 4*(y*resolution+x)
            pixels[i:i+4] = array('f', (.5+normalized.x,
                                        .5+normalized.y,
                                        .5+normalized.z, 1.0))
            found += 1
    return pixels, found



def bake_orbit_position_sources(context, sources, frames, resolution):
    """Produce XYZ tiles in exactly the color orbit atlas index order.

    This is an opt-in experimental and expensive offline bake. The BVH is
    built ONCE per object; no source geometry is needed to display the result.
    """
    from .orbit import AZIMUTH_COUNT, ELEVATION_COUNT, orbit_basis
    from .capture import object_frame
    from .layout import atlas_grid
    if len(sources) != 1 or len(frames) != 1:
        raise ValueError('Experimental XYZ orbit supports one source')
    if resolution > 128:
        raise ValueError('XYZ orbit development is limited to 128px tiles')
    atlas_grid(AZIMUTH_COUNT * ELEVATION_COUNT, resolution)
    source = sources[0]
    center, span, rotation = frames[0]
    scene_camera = context.scene.camera
    if scene_camera is None:
        raise ValueError('XYZ orbit requires a scene camera')
    perspective = scene_camera.data.type == 'PERSP'
    if scene_camera.data.type not in {'PERSP', 'ORTHO'}:
        raise ValueError('XYZ orbit requires PERSP or ORTHO camera')
    camera_distance = (scene_camera.matrix_world.translation - center).length
    if not perspective:
        _center, side, _rotation = object_frame(source)
        camera_distance = max(side*3.0, camera_distance)
    if camera_distance <= .001:
        raise ValueError('Camera must be outside source center')
    depsgraph = context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(source, depsgraph)
    if bvh is None:
        raise ValueError('Could not construct source BVH')
    tiles = []
    for elevation in range(ELEVATION_COUNT):
        first_pole_tile = None
        for azimuth in range(AZIMUTH_COUNT):
            if elevation in (0, ELEVATION_COUNT - 1) and azimuth:
                # The polar capture basis is canonical: byte-identical XYZ.
                tiles.append(first_pole_tile)
                continue
            right, up, outward = orbit_basis(rotation, azimuth, elevation)
            tile, _hits = bake_position_tile(
                source, center, rotation, right, up, outward,
                span, camera_distance, resolution,
                perspective=perspective, depsgraph=depsgraph, bvh=bvh)
            if elevation in (0, ELEVATION_COUNT - 1):
                first_pole_tile = tile
            tiles.append(tile)
    return tiles
