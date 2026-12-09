"""First-hit orthographic depth capture from evaluated mesh geometry.

R=normalized distance inward from bounding cube's outward face; A=occupancy.
Material alpha cutouts are not yet represented.
"""
from array import array
import bpy
from mathutils.bvhtree import BVHTree
from .capture import face_orientation
from .layout import FACES

def capture_source_depths(source, frame, resolution, depsgraph=None):
    if resolution < 16:
        raise ValueError('depth resolution must be >= 16')
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(source, depsgraph, deform=True, cage=False)
    center, side, rotation = frame
    inverse = source.matrix_world.inverted_safe()
    inverse_linear = inverse.to_3x3()
    tiles = []
    for face in FACES:
        right, up, outward = face_orientation(rotation, face)
        direction = (inverse_linear @ (-outward)).normalized()
        pixels = array('f', [0.0]) * (resolution * resolution * 4)
        for iy in range(resolution):
            v = (iy + .5) / resolution - .5
            for ix in range(resolution):
                u = (ix + .5) / resolution - .5
                origin = center + side * (outward*2.0 + u*right + v*up)
                hit, normal, face_index, distance = bvh.ray_cast(
                    inverse @ origin, direction, 10000000.0)
                if hit is None:
                    continue
                world_hit = source.matrix_world @ hit
                depth = max(0.0, min(1.0, .5-(world_hit-center).dot(outward)/side))
                offset = 4*(iy*resolution+ix)
                pixels[offset:offset+4] = array('f', (depth,depth,depth,1.0))
        tiles.append(pixels)
    return tiles

def capture_depths(sources, frames, resolution):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return [tile for src,frame in zip(sources,frames)
            for tile in capture_source_depths(src,frame,resolution,depsgraph)]
