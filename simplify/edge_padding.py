"""One-texel guard-band extrapolation for packed impostor atlases.

Only RGB/depth channels outside the alpha occupancy change; alpha validity
is NEVER expanded.  This prevents linear sampling from mixing valid edge
values with zero-filled transparent pixels.  Preserve original tiles.
"""

from array import array


def pad_transparent_channels(pixels, resolution, radius=1, data=False, position=False):
    """Return a new RGBA tile, extending occupied surface values into empty RGB.

    This is a conservative post-capture extrapolation.  Extrapolated pixels
    are never visible directly: alpha and secondary-hit validity are unchanged.
    """
    if resolution < 2 or len(pixels) != resolution * resolution * 4:
        raise ValueError('invalid RGBA tile')
    if isinstance(radius,bool) or not isinstance(radius,int) or not 0 <= radius <= 2:
        raise ValueError('padding radius must be 0..2')
    result=array('f',pixels)
    if not radius:
        return result
    # Always derive from the original occupied mask; do not extend alpha.
    # This avoids accidental silhouette dilation across thin holes.
    original=pixels  # Input is read-only; avoid a second full-tile allocation.
    for y in range(resolution):
        for x in range(resolution):
            at=4*(y*resolution+x)
            if original[at+3] != 0:
                continue
            best=-1.0; src=-1
            for dy in range(-radius,radius+1):
                iy=y+dy
                if iy<0 or iy>=resolution:
                    continue
                for dx in range(-radius,radius+1):
                    ix=x+dx
                    if ix<0 or ix>=resolution or (not dx and not dy):
                        continue
                    dest=4*(iy*resolution+ix)
                    alpha=original[dest+3]
                    if alpha <= 0:
                        continue
                    # closest source texel, then most coverage for stability.
                    score=1.0/(dx*dx+dy*dy) + alpha*0.0001
                    if score>best:
                        src=dest;best=score
            if src>=0:
                result[at]=original[src]
                result[at+1]=original[src+1]
                if not data or position:
                    # In XYZ atlases B contains a real spatial coordinate.
                    # Depth's B is a SECOND-HIT validity flag: do not copy it.
                    result[at+2]=original[src+2]
                # For depth EXR, B is second-surface validity (must not be
                # expanded). Copy first/second depths but not hit flags.
    return result
