"""Conservative image-space thin-feature *risk* diagnostic for depth tiles.

This never alters geometry, alpha or depth, and never claims image-space
quality has been measured. A run <=2 texels across either horizontal or
vertical scanline is potentially undersampled in a six-view impostor.

Scanline occupancy measures are a heuristic: depth discontinuities,
overlapping source geometry and texture color can invalidate predictions.
"""

from math import isfinite


def analyze_depth_tile(tile, resolution, max_run=2):
    """Measure fraction of occupied texels in narrow horizontal/vertical runs.

    ``tile`` is packed RGBA float depth, with A first-hit occupancy. RGB may
    contain first/second depths. No new BVH rays, atlas allocations or shaders.
    """
    if (isinstance(resolution, bool) or not isinstance(resolution, int)
            or resolution < 4):
        raise ValueError('resolution must be an integer >=4')
    if (isinstance(max_run, bool) or not isinstance(max_run, int)
            or not 1 <= max_run <= resolution):
        raise ValueError('invalid max_run')
    if len(tile) != resolution * resolution * 4:
        raise ValueError('RGBA depth tile length mismatch')
    n = resolution
    mask = bytearray(n*n)
    occupied=0
    for i in range(n*n):
        alpha = tile[4*i+3]
        if not isfinite(alpha) or alpha < 0 or alpha > 1:
            raise ValueError('non-finite or out-of-range occupancy alpha')
        valid = alpha > .5
        mask[i] = valid
        occupied += valid
    if not occupied:
        return {'occupied':0, 'thin':0, 'thin_ratio':0.0,
                'horizontal_narrow':0, 'vertical_narrow':0}
    horiz=bytearray(n*n)
    vert=bytearray(n*n)
    for y in range(n):
        x=0
        while x<n:
            if not mask[y*n+x]:
                x+=1
                continue
            first=x
            while x<n and mask[y*n+x]:
                x+=1
            if x-first <= max_run:
                for col in range(first,x):
                    horiz[y*n+col] = 1
    for x in range(n):
        y=0
        while y<n:
            if not mask[y*n+x]:
                y+=1
                continue
            first=y
            while y<n and mask[y*n+x]:
                y+=1
            if y-first <= max_run:
                for row in range(first,y):
                    vert[row*n+x] = 1
    h=sum(horiz);v=sum(vert)
    thin=sum(bool(horiz[i] or vert[i]) for i in range(n*n))
    return {'occupied':occupied,'thin':thin,'thin_ratio':thin/occupied,
            'horizontal_narrow':h,'vertical_narrow':v}


def analyze_source_depths(face_tiles, resolution, ratio_threshold=.25, min_occupied=32):
    """Report risk per six-view source without falsely claiming correctness.

    Don't let a one-pixel speck produce a high-risk warning for an otherwise
    unpopulated view. Other views can still trigger the source-level warning.
    """
    if len(face_tiles) != 6:
        raise ValueError('exactly 6 ordered source-face tiles are required')
    if (not isinstance(ratio_threshold,(float,int)) or isinstance(ratio_threshold,bool)
            or not isfinite(ratio_threshold) or not 0 <= ratio_threshold <= 1):
        raise ValueError('invalid ratio_threshold')
    if (isinstance(min_occupied,bool) or not isinstance(min_occupied,int)
            or min_occupied < 1):
        raise ValueError('invalid min_occupied')
    faces=[analyze_depth_tile(tile,resolution) for tile in face_tiles]
    suspect=[index for index,result in enumerate(faces) if
             result['occupied'] >= min_occupied and
             result['thin_ratio'] >= ratio_threshold]
    max_ratio=max((faces[i]['thin_ratio'] for i in suspect),default=0.0)
    return {'risk':bool(suspect),'suspect_faces':suspect,
            'max_suspect_thin_ratio':max_ratio,'faces':faces,
            'threshold':float(ratio_threshold),
            'meaning':'potential projection undersampling; NOT measured render fidelity'}
