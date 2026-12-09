"""Pure-Python reference math for experimental orthographic-depth consistency.

For q(t)=p+t*d along a camera ray, source-facing axis sign s:
z(t)=0.5-s*q_axis(t). Given depth D(u,v), a point in front of this source
surface satisfies z<D. Continue inward by max(0,D-z-bias)/(-s*d_axis)
when ray speed is not grazing. Depth lookup varies along t, so iteration is
only an approximation; this is not multi-layer depth reconstruction.
"""
from .projection import face_uv

MIN_INWARD_SPEED = 0.05


def face_for_axis(axis, view_component):
    if axis not in (0, 1, 2):
        raise ValueError('axis must be 0,1,2')
    return ('POS_' if view_component >= 0 else 'NEG_') + 'XYZ'[axis]


def axis_uv_at(axis, view_component, point, direction, t):
    q = tuple(point[i] + t * direction[i] for i in range(3))
    return face_uv(face_for_axis(axis, view_component), q)


def inward_depth(axis, view_component, point, direction, t):
    sign = 1 if view_component >= 0 else -1
    return .5 - sign * (point[axis] + t * direction[axis])


def positive_depth_correction(axis, view_component, point, direction,
                              t, sampled_depth, bias=0.007):
    if not isinstance(sampled_depth, (int, float)):
        raise ValueError('sampled depth must be numeric')
    sign = 1 if view_component >= 0 else -1
    inward_speed = -sign * direction[axis]
    if inward_speed < MIN_INWARD_SPEED:
        return 0.0
    deficiency = sampled_depth - inward_depth(axis, view_component,
                                               point, direction, t) - bias
    return max(0.0, deficiency) / inward_speed


def facing_axes(view_normal, threshold=0.3):
    """Omit near-grazing axes; always retain the dominant axis."""
    if threshold < 0 or threshold >= 1:
        raise ValueError('invalid threshold')
    dominant = max(range(3), key=lambda i: abs(view_normal[i]))
    return tuple(i for i in range(3) if abs(view_normal[i]) >= threshold
                 or i == dominant)
