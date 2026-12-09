"""Versioned, bpy-free reference math for six-faced volumetric impostors.

This is an independently derived ray/AABB intersection model.  It is NOT
claimed to match the private Imposter Cards node graph.  The runtime node
graph in volumetric.py is expected to agree with these equations.

Coordinate convention: source-frame cube is [-0.5, +0.5] on each axis;
geometry rays point from the camera toward the sample.  Face order is fixed.
"""

from math import isfinite

FACES = ('POS_X', 'NEG_X', 'POS_Y', 'NEG_Y', 'POS_Z', 'NEG_Z')
FACE_BASIS = {
    'POS_X': ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    'NEG_X': ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    'POS_Y': ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
    'NEG_Y': ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    'POS_Z': ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    'NEG_Z': ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
}
# FACE_BASIS: (outward normal, projected-right, projected-up).


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def face_uv(face, point):
    """Orthographic UV for a hit point expressed in source-frame cube units."""
    _, right, up = FACE_BASIS[face]
    return (0.5 + dot(point, right), 0.5 + dot(point, up))


def ray_box_hit(point, direction, half_extent=0.5):
    """Return (face name, uv, entry t, xyz) or None for a missed AABB.

    This is a LINE/AABB intersection about the sample on the card, not a
    forward ray from that sample: the camera can be in front of the card.
    Returning the entry surface gives the correct near side for a camera-
    to-fragment ray, including perspective rays through the card's center.
    """
    if len(point) != 3 or len(direction) != 3:
        raise ValueError('point and direction must be 3D')
    if not (isfinite(half_extent) and half_extent > 0):
        raise ValueError('half_extent must be positive finite')
    if not all(isfinite(x) for x in (*point, *direction)):
        return None
    if max(abs(x) for x in direction) <= 1e-12:
        return None
    near = float('-inf')
    far = float('inf')
    axis = -1
    for i, (p, d) in enumerate(zip(point, direction)):
        if abs(d) <= 1e-12:
            if p < -half_extent or p > half_extent:
                return None
            continue
        ta = (-half_extent - p) / d
        tb = (+half_extent - p) / d
        enter, leave = (ta, tb) if ta <= tb else (tb, ta)
        if enter > near:
            near, axis = enter, i
        far = min(far, leave)
        if far < near:
            return None
    if axis < 0 or far < near:
        return None
    hit = tuple(p + near * d for p, d in zip(point, direction))
    face = FACES[2 * axis + (1 if direction[axis] > 0 else 0)]
    return (face, face_uv(face, hit), near, hit)


def shader_equivalent_hit(point, direction):
    """Python mirror of the branchless math-node graph for regression tests.

    This is not a second feature: it is used only to compare node arithmetic
    against the independently defined slab intersection ray_box_hit().
    """
    if max(abs(x) for x in direction) <= 1e-12:
        return None
    nears, fars, positive, signs = [], [], [], []
    for pp, dd in zip(point, direction):
        sign = 1 if dd + 1e-8 > 0 else (-1 if dd + 1e-8 < 0 else 0)
        signs.append(sign)
        positive.append(1 if dd > 0 else 0)
        safe = sign * max(abs(dd), 1e-5)
        if safe == 0:
            return None
        a, b = (-0.5 - pp) / safe, (+0.5 - pp) / safe
        nears.append(min(a, b))
        fars.append(max(a, b))
    enter, leave = max(nears), min(fars)
    if not leave > enter + 1e-6:
        return None
    sel_x = int(nears[0] > nears[1] - 1e-6 and nears[0] > nears[2] - 1e-6)
    sel_y = (1 - sel_x) * int(nears[1] > nears[2] - 1e-6)
    sel_z = 1 - sel_x - sel_y
    x, y, z = (pp + enter * dd for pp, dd in zip(point, direction))
    u = .5 + sel_x * signs[0] * z + sel_y * x - sel_z * signs[2] * x
    v = .5 + (sel_x + sel_z) * y + sel_y * signs[1] * z
    face_idx = sel_x * positive[0] + sel_y * (2 + positive[1]) + sel_z * (4 + positive[2])
    return FACES[face_idx], (u, v)
