"""Pure reference for the P0 soft static-shell face transfer.

The far/exit face alone can disappear behind camera far clipping. Hard
near/far face switches can pop when the renderer changes physical depth.
Use a smooth camera-position transition and analytically preserve combined
alpha when the two shell surfaces sample identical virtual-ray colors.

This is NOT a guarantee that EEVEE transparency ordering/scene occlusion
matches the analytic two-layer assumption; actual renderer A/B is required.
"""
import math

DEFAULT_MARGIN=.25
DEFAULT_CLIP_GUARD=.15


def smoothstep(t):
    if not math.isfinite(t):
        raise ValueError('Non-finite blend fraction')
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def inside_weight(camera_local,half_extent,margin=DEFAULT_MARGIN,
                  clip_guard=DEFAULT_CLIP_GUARD):
    """C1 smooth weight for using the exit/backfacing shell raster side.

    1 inside the shell and the near-clip guard, 0 beyond
    shell + clip_guard + margin. C1 across each local XYZ axis.
    This guards the render-camera near clipping plane at bake time,
    not independently configured free VIEW_3D clipping.
    """
    if len(camera_local)!=3:
        raise ValueError('Expected 3D local camera position')
    if not all(math.isfinite(x) for x in
               (*camera_local,half_extent,margin,clip_guard)):
        raise ValueError('Non-finite shell transfer')
    if half_extent<=0 or margin<=0 or clip_guard<0:
        raise ValueError('Shell half extent and margin must be positive')
    weight=1.
    for coordinate in camera_local:
        t=(abs(coordinate)-(half_extent+clip_guard))/margin
        weight*=1.-smoothstep(t)
    return weight


def layer_alphas(alpha,inside):
    """Front/back alphas giving composite alpha A for same-color layers.

    alpha_back=A*w, alpha_front=A*(1-w)/(1-A*w). The two layers composite
    to A regardless of draw order if physically both survive clipping and
    sample the same color. A=1,w=1 is defined by a front alpha of 0.
    """
    if not all(math.isfinite(x) for x in (alpha,inside)):
        raise ValueError('Non-finite alpha or shell weight')
    if not (0.<=alpha<=1. and 0.<=inside<=1.):
        raise ValueError('Alpha and inside weight must be in [0,1]')
    back=alpha*inside
    front=(alpha*(1.-inside)/(1.-back)
           if (1.-back)>1e-12 else 0.)
    return front,back


def composite_alpha(a,b):
    if not all(0.<=x<=1. for x in (a,b)):
        raise ValueError('Layer alpha outside [0,1]')
    return a+b*(1.-a)
