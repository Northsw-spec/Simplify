"""Thin bpy adapter for the R1 conservative, one-physical-quad geometry.

A caller can supply either the scene camera's rotation or the actual
VIEW_3D region rotation. The adapter deliberately makes NO attempt to decide
which viewer owns the object, schedule redraws, or claim zero-latency
multi-viewport operation. Those are independent and still-blocking R3 gates.
"""
import math
import bpy
from mathutils import Vector

from .single_plane_basis import cover_source_with_one_plane


def evaluated_world_bounds(source, depsgraph=None):
    """Conservative world-space AABB of TRUE evaluated vertices, modifiers included.

    Object.bound_box cannot serve as reliable evidence for the difference
    between original mesh bounds and evaluated modifier geometry: BFA may
    return cached/current extents for either object. Native R1b corrected an
    invalid test that treated source Object.bound_box as *raw* vertices.
    Read the temporary evaluated mesh's actual vertex positions instead,
    then compute eight source-local min/max corners, transformed to world.
    Always free the temporary mesh. Cost is O(n) per call; a real-time GUI
    implementation MUST cache/invalidate this result instead of recasting
    the evaluated mesh on every mouse move.
    """
    if source.type != 'MESH':
        raise ValueError("the source must be a mesh")
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = source.evaluated_get(depsgraph)
    temporary = evaluated.to_mesh(preserve_all_data_layers=False,
                                   depsgraph=depsgraph)
    try:
        if temporary is None or not temporary.vertices:
            raise ValueError("evaluated source has no vertices")
        minimum = [float('inf')] * 3
        maximum = [float('-inf')] * 3
        for vertex in temporary.vertices:
            co = vertex.co
            for axis in range(3):
                value = float(co[axis])
                if not math.isfinite(value):
                    raise ValueError("nonfinite evaluated source vertex")
                minimum[axis] = min(minimum[axis], value)
                maximum[axis] = max(maximum[axis], value)
        matrix = evaluated.matrix_world.copy()
        return tuple(tuple(matrix @ Vector((x,y,z)))
                     for x in (minimum[0],maximum[0])
                     for y in (minimum[1],maximum[1])
                     for z in (minimum[2],maximum[2]))
    finally:
        if temporary is not None:
            evaluated.to_mesh_clear()


def pose_single_plane(source, quad, viewer_position, viewer_rotation,
                      projection='PERSP', near_clip=0.01,
                      margin=0.025, depsgraph=None):
    """Pose 4 real vertices to cover evaluated source in viewer's image plane.

    This is synchronous. The caller must invoke it for EACH relevant viewer
    redraw or render step; Blender 3.5 EEVEE shader displacement cannot be
    assumed to perform this operation. The function itself never changes
    source objects, source materials, scene camera or render state.
    """
    if quad is source:
        raise ValueError("refusing to mutate the user's original source mesh")
    if quad.type != 'MESH' or len(quad.data.polygons) != 1 or len(quad.data.vertices) != 4:
        raise ValueError("target must contain exactly one quad and four vertices")
    if quad.data.users != 1:
        raise ValueError("target quad mesh is shared; refusing to alter other objects")
    bounds = evaluated_world_bounds(source, depsgraph)
    if not bounds:
        raise ValueError("evaluated source has no bounding box")
    center = sum((Vector(p) for p in bounds), Vector((0,0,0)))/len(bounds)
    right = viewer_rotation @ Vector((1,0,0))
    up = viewer_rotation @ Vector((0,1,0))
    backward = viewer_rotation @ Vector((0,0,1))
    frame = cover_source_with_one_plane(
        bounds, tuple(center), tuple(viewer_position),
        tuple(right), tuple(up), tuple(backward),
        projection=projection, near_clip=near_clip, margin=margin)
    to_local = quad.matrix_world.inverted()
    for vertex, world in zip(quad.data.vertices,frame.corners):
        vertex.co = to_local @ Vector(world)
    quad.data.update()
    return frame
