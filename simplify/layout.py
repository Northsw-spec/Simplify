"""Pure atlas layout mathematics (no bpy dependency)."""

import math

FACES = ("POS_X", "NEG_X", "POS_Y", "NEG_Y", "POS_Z", "NEG_Z")
MAX_ATLAS_EDGE = 8192


def atlas_grid(tile_count, resolution, max_edge=MAX_ATLAS_EDGE):
    """Return (columns, rows) for a bounded, square-ish atlas."""
    if not isinstance(tile_count, int) or tile_count < 1:
        raise ValueError("tile_count must be a positive integer")
    if not isinstance(resolution, int) or resolution < 16:
        raise ValueError("resolution must be an integer >= 16")
    capacity = max_edge // resolution
    if capacity < 1 or tile_count > capacity * capacity:
        raise ValueError("atlas would exceed the maximum texture dimensions")
    columns = min(capacity, math.ceil(math.sqrt(tile_count)))
    rows = math.ceil(tile_count / columns)
    if rows > capacity:
        columns = capacity
        rows = math.ceil(tile_count / columns)
    return columns, rows


def tile_rect(tile_index, tile_count, resolution, max_edge=MAX_ATLAS_EDGE):
    """Return the pixel rectangle (x, y, width, height), origin at bottom left."""
    if not 0 <= tile_index < tile_count:
        raise IndexError("atlas tile out of range")
    columns, _ = atlas_grid(tile_count, resolution, max_edge)
    return ((tile_index % columns) * resolution,
            (tile_index // columns) * resolution,
            resolution, resolution)


def atlas_uv(u, v, tile_index, tile_count, resolution, inset_pixels=0.5):
    """Map a unit-square UV into one atlas tile with a subpixel inset."""
    x, y, _, _ = tile_rect(tile_index, tile_count, resolution)
    columns, rows = atlas_grid(tile_count, resolution)
    u = min(1.0, max(0.0, float(u)))
    v = min(1.0, max(0.0, float(v)))
    px = x + (inset_pixels + u * (resolution - 2.0 * inset_pixels))
    py = y + (inset_pixels + v * (resolution - 2.0 * inset_pixels))
    return (px / (columns * resolution), py / (rows * resolution))
