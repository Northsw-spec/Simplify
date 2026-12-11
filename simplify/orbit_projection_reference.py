"""Reference pinhole/orthographic camera atlas projection, no bpy dependency.

Input point is a world-space offset from source center; directions are its
orthonormal capture frame. Used only as an independent shader oracle.
"""
import math

def project_to_capture(point, right, up, outward, span, distance, perspective=True):
    vals = (*point, *right, *up, *outward, span, distance)
    if not all(math.isfinite(x) for x in vals):
        raise ValueError('Non-finite camera or point')
    if span <= 0 or distance <= 0:
        raise ValueError('Capture span and distance must be positive')
    dot = lambda a, b: sum(x*y for x,y in zip(a,b))
    factor = 1.0
    if perspective:
        denominator = 1.0 - dot(point,outward)/distance
        if denominator <= 1e-8:
            raise ValueError('Point on or behind camera plane')
        factor = 1.0 / denominator
    return (.5 + factor*dot(point,right)/span,
            .5 + factor*dot(point,up)/span)
