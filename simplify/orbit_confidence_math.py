"""Reference confidence math shared by XYZ shader and independent unit tests.

Only 2D screen-space reprojection uncertainty is used for this fallback.
This does not solve disocclusion, occlusion ordering or P0 viewport timing.
"""
import math

XYZ_ERROR_FADE_PIXELS = 4.0
XYZ_EDGE_FEATHER_PIXELS = 2.0


def smooth_unit(value):
    """Continuous smoothstep with zero slope at 0 and 1."""
    t = max(0.0, min(1.0, float(value)))
    return t * t * (3.0 - 2.0 * t)


def residual_confidence(error_u, error_v, tile_resolution):
    """Continuous [0,1] confidence, zero at >=4 source-pixel error."""
    if tile_resolution <= 0 or not all(math.isfinite(x) for x in (error_u,error_v)):
        raise ValueError('Invalid error or resolution')
    err = math.hypot(error_u,error_v)
    return smooth_unit(1.0 - err * tile_resolution / XYZ_ERROR_FADE_PIXELS)


def edge_confidence(u, v, tile_resolution):
    """Reject corrected UV outside its own tile without a hard transition."""
    if tile_resolution <= 0 or not all(math.isfinite(x) for x in (u,v)):
        raise ValueError('Invalid texture coordinates or resolution')
    scale = tile_resolution/XYZ_EDGE_FEATHER_PIXELS
    return (smooth_unit(u*scale) * smooth_unit((1.0-u)*scale) *
            smooth_unit(v*scale) * smooth_unit((1.0-v)*scale))
