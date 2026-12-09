"""Pure-Python contract for a conservative cuboid optimization."""

def can_use_box_projection(depth_tiles, tolerance=0.005):
    """Use one-lookup box shader only when every six-view front is fully covered."""
    if len(depth_tiles) != 6:
        raise ValueError('exactly six depth tiles are required')
    for tile in depth_tiles:
        if not tile or len(tile) % 4:
            raise ValueError('depth tiles must be nonempty RGBA arrays')
        for index in range(0,len(tile),4):
            if tile[index+3] < .99 or tile[index] > tolerance:
                return False
    return True
