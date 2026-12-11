"""Thin bpy adapter for the R1 conservative, one-physical-quad geometry.

A caller can supply either the scene camera's rotation or the actual
VIEW_3D region rotation. The adapter deliberately makes NO attempt to decide
which viewer owns the object, schedule redraws, or claim zero-latency
multi-viewport operation. Those are independent and still-blocking R3 gates.
"""
import bpy
from mathutils import Vector

from .single_plane_basis import cover_source_with_one_plane


def evaluated_world_bounds(source, depsgraph=None):
    """Object/world coordinates after modifiers and (even negative) scaling.

    Use the evaluated mesh bounding box, NOT the unmodified source bound_box
    that can miss modifier-generated geometry. This is conservative because
    an object's local evaluated AABB contains its evaluated surface.
    """
    if source.type != 'MESH':
        raise ValueError("the source must be a mesh")
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = source.evaluated_get(depsgraph)
    return tuple(tuple(evaluated.matrix_world @ Vector(corner))
                 for corner in evaluated.bound_box)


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
