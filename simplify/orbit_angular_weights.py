"""Independent 36x9 spherical atlas weight oracle, no Blender dependency.

Cubic Hermite easing is C1 across the sample-cell edges, unlike linear
weights. This does not make the *images* geometrically equivalent, eliminate
disocclusions or prove all 360-degree orbit motion is snap-free.
"""
import math

AZIMUTH_COUNT=36
ELEVATION_COUNT=9


def angular_smoothstep(x):
    if not math.isfinite(x):
        raise ValueError('Non-finite view weight')
    x=max(0.0,min(1.0,x))
    return x*x*(3.0-2.0*x)


def orbit_neighbors(azimuth_deg, elevation_deg, *, smooth=True):
    """Return four (azimuth_index,elevation_index,weight) entries.

    The canonical north/south pole image is at azimuth 0 for each pole.
    Capture tiles can remain a 36x9 atlas while those duplicated poles
    share the same source image orientation.
    """
    if not (math.isfinite(azimuth_deg) and math.isfinite(elevation_deg)):
        raise ValueError('Non-finite view direction')
    if not -90.0 <= elevation_deg <= 90.0:
        raise ValueError('Elevation outside the sphere')
    az=(azimuth_deg % 360.0)/360.0*AZIMUTH_COUNT
    a0=int(math.floor(az))
    a1=(a0+1)%AZIMUTH_COUNT
    af=az-a0
    ev=(elevation_deg+90.0)/180.0*(ELEVATION_COUNT-1)
    e0=min(ELEVATION_COUNT-1,int(math.floor(ev)))
    e1=min(ELEVATION_COUNT-1,e0+1)
    ef=max(0.0,min(1.0,ev-math.floor(ev)))
    if smooth:
        af=angular_smoothstep(af)
        ef=angular_smoothstep(ef)
    return (
        (a0,e0,(1-af)*(1-ef)),
        (a1,e0,af*(1-ef)),
        (a0,e1,(1-af)*ef),
        (a1,e1,af*ef),
    )


def weighted_color(azimuth_deg,elevation_deg, sample, *, smooth=True):
    """Evaluate scalar synthetic atlas where all polar columns are the same."""
    value=0.
    for a,e,w in orbit_neighbors(azimuth_deg,elevation_deg,smooth=smooth):
        if e==0 or e==ELEVATION_COUNT-1:
            a=0
        value+=w*sample(a,e)
    return value



def elevation_from_unit_z(z):
    """Reference oracle for GPU-safe arcsine at zenith and nadir."""
    if not math.isfinite(z):
        raise ValueError('Non-finite view elevation')
    return math.degrees(math.asin(max(-1., min(1., z))))

def bspline_azimuth_taps(azimuth_deg):
    """Four periodic C2 B-spline taps (i-1,i,i+1,i+2), non-negative.

    An angular lookup has generally nonzero velocity at capture centers;
    unlike the current 2-tap C1 smoothstep it does not forcibly stall there.
    This kernel also softens images, so it remains opt-in research.
    """
    if not math.isfinite(azimuth_deg):
        raise ValueError('Non-finite longitude')
    a=(azimuth_deg % 360.0)/360.0*AZIMUTH_COUNT
    index=int(math.floor(a))
    t=a-index
    q=1.-t
    weights=(q*q*q/6.,
             (3.*t*t*t-6.*t*t+4.)/6.,
             (-3.*t*t*t+3.*t*t+3.*t+1.)/6.,
             t*t*t/6.)
    return tuple(((index+delta)%AZIMUTH_COUNT,weight)
                 for delta,weight in zip((-1,0,1,2),weights))


def orbit_neighbors_bspline(azimuth_deg,elevation_deg):
    """8 nonnegative azimuth-C2/elevation-C1 atlas contributions."""
    if not math.isfinite(elevation_deg) or not -90. <= elevation_deg <= 90.:
        raise ValueError('Invalid elevation')
    ev=(elevation_deg+90.)/180.*(ELEVATION_COUNT-1)
    e0=min(ELEVATION_COUNT-1,int(math.floor(ev)))
    e1=min(ELEVATION_COUNT-1,e0+1)
    ef=angular_smoothstep(ev-math.floor(ev))
    result=[]
    for az,weight in bspline_azimuth_taps(azimuth_deg):
        result.extend(((az,e0,weight*(1.-ef)),(az,e1,weight*ef)))
    return tuple(result)


def weighted_color_bspline(azimuth_deg,elevation_deg,sample):
    value=0.
    for a,e,w in orbit_neighbors_bspline(azimuth_deg,elevation_deg):
        value+=w*sample(0 if e in (0,ELEVATION_COUNT-1) else a,e)
    return value
