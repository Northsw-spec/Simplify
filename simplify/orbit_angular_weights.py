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
