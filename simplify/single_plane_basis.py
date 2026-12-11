"""Provable camera-space coverage for a SINGLE PHYSICAL QUAD.

Independent of Blender and of any atlas. The caller supplies the real camera
orientation; the routine never constructs a pole-singular world-up look-at.
For each source bound corner the perspective ray is intersected with the plane
through the source center parallel to the camera image plane. This gives
conservative quad extents in that SAME screen plane.

This is R1 geometry feasibility only: it does not reconstruct hidden 3D
surfaces, choose a virtual atlas face, or solve viewport redraw latency.
"""
from dataclasses import dataclass
from math import isfinite, sqrt


def _v(value, name):
    if len(value) != 3:
        raise ValueError(name + " needs three coordinates")
    result = tuple(float(x) for x in value)
    if not all(isfinite(x) for x in result):
        raise ValueError(name + " contains a nonfinite coordinate")
    return result


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def _scale(a, s):
    return tuple(x*s for x in a)


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1],
            a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def _length(a):
    return sqrt(_dot(a, a))


def validate_camera_axes(right, up, backward):
    """Blender camera: +X=right, +Y=up, +Z=backward (camera looks -Z)."""
    r, u, b = (_v(x, name) for name, x in
               (("right", right), ("up", up), ("backward", backward)))
    for axis in (r, u, b):
        if abs(_length(axis)-1.0) > 1e-5:
            raise ValueError("camera axes must have unit length")
    if max(abs(_dot(r, u)), abs(_dot(r, b)), abs(_dot(u, b))) > 1e-5:
        raise ValueError("camera axes must be orthogonal")
    if _length(_sub(_cross(r, u), b)) > 1e-5:
        raise ValueError("camera axes must form a right-handed camera frame")
    return r, u, b


@dataclass(frozen=True)
class SinglePlaneFrame:
    """World-space quad. Four vertices and one polygon; NO box/shell/cards."""
    corners: tuple
    half_width: float
    half_height: float
    depth: float
    source_screen_center: tuple
    projection: str


def screen_projection(point, camera_position, right, up, backward,
                      plane_depth, projection="PERSP", near_clip=0.01):
    """Return xy where the viewer-to-point ray crosses the chosen card plane.

    The plane lies at constant camera-local z = -plane_depth. If a point is
    clipped or behind the viewer, there is no mathematically valid finite
    perspective coverage and a ValueError is raised instead of clamping.
    """
    p = _v(point, "point")
    c = _v(camera_position, "camera")
    r, u, b = validate_camera_axes(right, up, backward)
    if projection not in ("PERSP", "ORTHO"):
        raise ValueError("unsupported camera projection")
    if not isfinite(plane_depth) or plane_depth <= 0:
        raise ValueError("plane must be in front of camera")
    if not isfinite(near_clip) or near_clip <= 0:
        raise ValueError("near_clip must be finite and positive")
    d = _sub(p, c)
    depth = -_dot(d, b)
    if depth <= near_clip:
        raise ValueError("source intersects/behind camera near plane")
    factor = plane_depth/depth if projection == "PERSP" else 1.0
    return (_dot(d, r)*factor, _dot(d, u)*factor)


def cover_source_with_one_plane(world_bounds, center, camera_position,
                                right, up, backward, projection="PERSP",
                                near_clip=0.01, margin=0.025):
    """A continuous, conservative camera-aligned rectangle in world space.

    The only piecewise operation is max(abs(projected coordinate)); it is
    continuous as long as all bounds remain outside the camera near plane.
    Only the *coverage* is proven; reconstructing the shape remains P0 work.
    No scene-camera TRACK_TO or per-angle atlas switch is used here.
    """
    bounds = tuple(_v(p, "bound corner") for p in world_bounds)
    if not bounds:
        raise ValueError("nonempty evaluated world bounds are required")
    center = _v(center, "center")
    c = _v(camera_position, "camera")
    r, u, b = validate_camera_axes(right, up, backward)
    if not isfinite(margin) or not 0 <= margin < 1:
        raise ValueError("margin must be finite, in [0,1)")
    if not isfinite(near_clip) or near_clip <= 0:
        raise ValueError("near_clip must be positive finite")
    depth = -_dot(_sub(center, c), b)
    if depth <= near_clip:
        raise ValueError("the single plane itself lies inside camera near clip")
    cx, cy = screen_projection(center, c, r, u, b, depth,
                               projection, near_clip)
    maximum_x = maximum_y = 0.0
    for point in bounds:
        x, y = screen_projection(point, c, r, u, b, depth,
                                 projection, near_clip)
        maximum_x = max(maximum_x, abs(x-cx))
        maximum_y = max(maximum_y, abs(y-cy))
    # A degenerate mesh must still form an actual rasterizable surface.
    hw = max(maximum_x*(1+margin), 1e-7)
    hh = max(maximum_y*(1+margin), 1e-7)
    corners = tuple(_add(center,
                         _add(_scale(r, sx*hw), _scale(u, sy*hh)))
                    for sx, sy in ((-1,-1), (1,-1), (1,1), (-1,1)))
    return SinglePlaneFrame(corners, hw, hh, depth, (cx, cy), projection)
