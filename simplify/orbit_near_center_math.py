"""Reference for the P0 near-center virtual billboard interpolation.

A virtual plane through the viewer collapses the image at d=0. Keep it
in front by moving the plane along the true camera-back direction with
C1-smooth falloff. At normal camera distances both corrections are
EXACTLY zero. This no-bpy module is an oracle for the shader math.
"""
import math

RADIUS_FACTOR = 0.65
# Clamp the selector's signed projection; a constant bias merely moves
# the zero-vector singularity to a different camera distance.
SELECTION_GUARD_FRACTION = 1e-4


def smoothstep(t):
    if not math.isfinite(t):
        raise ValueError('Non-finite near-center value')
    t = min(1.0, max(0.0, t))
    return t*t*(3.0-2.0*t)


def near_center_extension(distance, radius):
    if not all(math.isfinite(x) for x in (distance,radius)):
        raise ValueError('Non-finite camera distance/radius')
    if distance<0 or radius<=0:
        raise ValueError('Invalid camera distance/radius')
    return radius*smoothstep(1.0 - distance/radius)


def near_center_direction(camera_relative, camera_back, radius):
    if len(camera_relative)!=3 or len(camera_back)!=3:
        raise ValueError('Expected three-vector')
    if not all(math.isfinite(x) for x in (*camera_relative,*camera_back)):
        raise ValueError('Non-finite vector')
    d=math.sqrt(sum(x*x for x in camera_relative))
    extension=near_center_extension(d,radius)
    mixed=tuple(camera_relative[i]+camera_back[i]*extension
                for i in range(3))
    if extension > 0.0:
        # The eye-plane opacity gate masks the opposed case, but the
        # corresponding shader should not normalize an exact zero vector.
        projection=sum(mixed[i]*camera_back[i] for i in range(3))
        guard=max(0.0,SELECTION_GUARD_FRACTION*extension-projection)
        mixed=tuple(mixed[i]+camera_back[i]*guard for i in range(3))
    length=math.sqrt(sum(x*x for x in mixed))
    if length <= 1e-10:
        raise ValueError('Degenerate camera orientation')
    return tuple(x/length for x in mixed)


def intersect_virtual_plane(position, incoming, camera_back, center, offset):
    if not all(len(v)==3 for v in (position,incoming,camera_back,center)):
        raise ValueError('Expected 3D world-space vectors')
    data=(*position,*incoming,*camera_back,*center,offset)
    if not all(math.isfinite(x) for x in data):
        raise ValueError('Non-finite ray')
    dot=lambda a,b: sum(x*y for x,y in zip(a,b))
    denominator=dot(incoming,camera_back)
    if abs(denominator)<1e-10:
        raise ValueError('Ray parallel to virtual plane')
    d=tuple(position[i]-center[i] for i in range(3))
    t=(offset-dot(d,camera_back))/denominator
    return tuple(position[i]+t*incoming[i] for i in range(3))



def eye_plane_visibility(camera_relative, camera_back, radius,
                         fade_fraction=.15):
    """C1 alpha confidence for a virtual plane in front of the camera.

    A camera looking away from the source may have its virtual eye-facing
    image plane cross the eye at d=radius/2; the source can change from
    the opposite to the forward capture in one instant if not masked.
    This attenuation is deliberately *not* a geometry/occlusion solution.
    """
    if len(camera_relative)!=3 or len(camera_back)!=3:
        raise ValueError('Expected three-vector')
    if not all(math.isfinite(x) for x in
               (*camera_relative,*camera_back,radius,fade_fraction)):
        raise ValueError('Non-finite camera or fade input')
    if radius<=0 or fade_fraction<=0:
        raise ValueError('Invalid radius or fade fraction')
    distance=math.sqrt(sum(x*x for x in camera_relative))
    extension=near_center_extension(distance,radius)
    separation=(sum(a*b for a,b in zip(camera_relative,camera_back))+
                extension)
    return smoothstep(separation/(radius*fade_fraction))
