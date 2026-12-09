"""Reference world-ray to static-envelope virtual billboard plane math.

The closed envelope is merely a conservative rasterization volume. Each
fragment of its six static front-facing surfaces is reprojected along its
actual eye ray onto a VIEW-FACING virtual plane through the source center.
The depth of the envelope surface does NOT affect the resulting virtual UV.
This works for perspective AND orthographic eye rays, in the same shader.
"""

import math


def dot(a,b):
    if len(a)!=3 or len(b)!=3:
        raise ValueError('Expected 3D vectors')
    return sum(x*y for x,y in zip(a,b))


def virtual_plane_hit(position, eye_ray_toward_camera, view_back, center=(0.,0.,0.)):
    """Intersect the line through P pointing to the eye with the center plane.

    Caller must provide normalized view-backwards vector n and the EEVEE
    Geometry.Incoming vector, which points from P TOWARD the eye. Returns
    world-space Q. No frame selection or original mesh is involved.
    """
    for vec in (position,eye_ray_toward_camera,view_back,center):
        if len(vec)!=3 or not all(math.isfinite(x) for x in vec):
            raise ValueError('Invalid non-finite or non-3D vector')
    d=dot(eye_ray_toward_camera,view_back)
    if d<=1e-6:
        raise ValueError('Viewing ray parallel/backwards to virtual plane')
    t=-dot(tuple(position[i]-center[i] for i in range(3)),view_back)/d
    return tuple(position[i]+eye_ray_toward_camera[i]*t for i in range(3))


def virtual_uv(q,center,right,up,span):
    if span<=0 or not math.isfinite(span):
        raise ValueError('Capture span must be positive finite')
    delta=tuple(q[i]-center[i] for i in range(3))
    return (.5+dot(delta,right)/span,.5+dot(delta,up)/span)
