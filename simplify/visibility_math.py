"""Pure first-interval visibility predicate for an opt-in two-layer depth gate.

For orthographic inward depth z and the first two geometric intersections
D0 and D1, accept z in [D0,D1] with tolerance. Missing D1 on an open mesh
must NOT imply an exit at zero. This is not a full scene visibility model.
"""


def plausible_first_interval(z, first, second=None, occupied=True,
                             tolerance=0.007):
    """Return whether z plausibly intersects the first captured solid interval."""
    if not occupied:
        return False
    if not (0 <= first <= 1):
        raise ValueError('first depth must lie in [0,1]')
    if second is not None and not (first < second <= 1):
        raise ValueError('second depth must be deeper than first')
    if tolerance < 0:
        raise ValueError('negative tolerance')
    return z > first - tolerance and (second is None or z < second + tolerance)
