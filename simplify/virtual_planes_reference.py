"""Independent analytic reference for three camera-facing virtual planes.

This is a bpy-free *research oracle* for the 2026 BCON26-inspired approach,
not Thomas Murphy's source code and not the current Simplify shader. Its
purpose is to prove that ray/virtual-plane coordinates, face orientation and
visibility ordering can be computed without per-pixel ray marching.
"""

from math import isfinite, sqrt

FACE_BASIS = {
    'POS_X': ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    'NEG_X': ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    'POS_Y': ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
    'NEG_Y': ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
    'POS_Z': ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    'NEG_Z': ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
}


def _vector(value):
    if len(value) != 3 or not all(isfinite(float(v)) for v in value):
        raise ValueError('coordinates must be three finite numbers')
    return tuple(float(v) for v in value)


def intersect_virtual_face(ray_origin, ray_direction, face, depth=0.5,
                           half_extent=0.5, epsilon=1e-10):
    """Return a perspective-correct intersection with one *infinite* face.

    Parameters are expressed in the same object-local frame. `depth` is the
    signed-outward magnitude along the face normal (not a pixel depth map).
    The intersection is along the *ray*, requiring t >= 0. UVs are given in
    a square face's projected coordinates; the `inside` flag states whether
    they lie within [0,1]². The caller must handle sampled alpha separately.

    This is derived analytic math, NOT an exact recovered BCON26 node graph.
    """
    origin, direction = _vector(ray_origin), _vector(ray_direction)
    if face not in FACE_BASIS:
        raise ValueError('unknown face')
    if not (isfinite(depth) and depth >= 0 and isfinite(half_extent)
            and half_extent > 0 and isfinite(epsilon) and epsilon > 0):
        raise ValueError('invalid depth, extent or epsilon')
    normal, right, up = FACE_BASIS[face]
    denom = sum(a*b for a,b in zip(direction,normal))
    if abs(denom) < epsilon:
        return None
    t = (depth-sum(a*b for a,b in zip(origin,normal))) / denom
    if t < 0:
        return None
    hit = tuple(p + t*d for p,d in zip(origin,direction))
    u = .5 + sum(h*r for h,r in zip(hit,right))/(2*half_extent)
    v = .5 + sum(h*r for h,r in zip(hit,up))/(2*half_extent)
    return {'face':face,'t':t,'point':hit,'uv':(u,v),
            'inside':0<=u<=1 and 0<=v<=1}


def camera_facing_virtual_faces(camera_object_space):
    """Return one of +/-X, +/-Y, +/-Z for each of the 3 virtual axes."""
    c=_vector(camera_object_space)
    return tuple(('POS_' if v>=0 else 'NEG_')+axis
                 for axis,v in zip('XYZ',c))


def sort_nearest_intersections(ray_origin, ray_direction, faces,
                               depths=(0.5,0.5,0.5)):
    """Length-ordered analytic candidates: 3 planes, no texture samples.

    WARNING: this does NOT decide alpha validity or visibility for holes;
    it is a math test bed for deriving the source's full selection logic.
    """
    if len(faces) != len(depths):
        raise ValueError('depth count must match faces')
    result=[]
    for face,depth in zip(faces,depths):
        hit=intersect_virtual_face(ray_origin,ray_direction,face,depth)
        if hit is not None and hit['inside']:
            hit['distance']=sqrt(sum((h-o)**2 for h,o in
                                    zip(hit['point'],ray_origin)))
            result.append(hit)
    return sorted(result,key=lambda hit:(hit['distance'],hit['face']))

def nearest_three_virtual_projection(fragment_point, ray_direction,
                                     half_extent=0.5):
    """Pure-Python oracle for the independent VIRTUAL3 shader candidate rule.

    Fragment and viewer-to-fragment direction share the source frame. The
    three faces are viewer-facing axes. This does not resolve alpha holes or
    represent true mesh occlusion.
    """
    point, direction = _vector(fragment_point), _vector(ray_direction)
    if not isfinite(half_extent) or half_extent <= 0:
        raise ValueError('invalid half extent')
    candidates = []
    for axis, letter in enumerate('XYZ'):
        d = direction[axis]
        if abs(d) <= 1e-5:
            continue
        face = ('NEG_' if d > 0 else 'POS_') + letter
        _normal, right, up = FACE_BASIS[face]
        plane = half_extent if d < 0 else -half_extent
        t = (plane - point[axis]) / d
        hit = tuple(point[i] + t * direction[i] for i in range(3))
        u = 0.5 + sum(h*r for h,r in zip(hit,right))/(2*half_extent)
        v = 0.5 + sum(h*r for h,r in zip(hit,up))/(2*half_extent)
        if -1e-6 < u < 1.000001 and -1e-6 < v < 1.000001:
            candidates.append({'face':face,'uv':(u,v),'t':t,'axis':axis})
    return min(candidates, key=lambda x:(x['t'],x['axis'])) if candidates else None
