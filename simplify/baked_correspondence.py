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
                       span, distance, resolution, perspective=True, depsgraph=None):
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
