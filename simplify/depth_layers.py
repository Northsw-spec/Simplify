"""Pure numerical packing contract for optional two-layer depth atlases.

One layer (existing behavior): R/G/B = nearest depth, A = first occupancy.
Two layers: R=first depth, G=second depth, B=second occupancy,
A=first occupancy. Both depths are normalized to [0,1] and are ordered.

Current EEVEE shader samples only R/A. The second layer is stored data,
NOT an implemented layered visibility or multiview reconstruction method.
"""

FIRST_DEPTH_R = 0
SECOND_DEPTH_G = 1
SECOND_OCCUPIED_B = 2
FIRST_OCCUPIED_A = 3


def _valid_depth(z):
    return isinstance(z, (int, float)) and 0.0 <= z <= 1.0


def pack_depth_layers(first, second=None, layers=1):
    """Return one encoded float RGBA texel, including explicit hit flags."""
    if layers not in (1, 2) or isinstance(layers, bool):
        raise ValueError('depth layers must be 1 or 2')
    if first is None:
        if second is not None:
            raise ValueError('second hit cannot exist without first hit')
        return (0.0, 0.0, 0.0, 0.0)
    if not _valid_depth(first):
        raise ValueError('invalid first surface depth')
    if layers == 1:
        if second is not None:
            raise ValueError('second surface requires layers=2')
        return (float(first), float(first), float(first), 1.0)
    if second is None:
        return (float(first), 0.0, 0.0, 1.0)
    if not _valid_depth(second) or second <= first:
        raise ValueError('second surface must be deeper than first')
    return (float(first), float(second), 1.0, 1.0)


def unpack_depth_layers(rgba, layers=2):
    """Return first/second depths (None for absent hits)."""
    if layers not in (1, 2) or isinstance(layers, bool) or len(rgba) != 4:
        raise ValueError('invalid depth RGBA data')
    first = rgba[FIRST_DEPTH_R] if rgba[FIRST_OCCUPIED_A] >= .5 else None
    if layers == 1:
        return first, None
    second = rgba[SECOND_DEPTH_G] if rgba[SECOND_OCCUPIED_B] >= .5 else None
    if second is not None and (first is None or second <= first):
        raise ValueError('invalid layered-depth ordering')
    return first, second
