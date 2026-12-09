"""Assemble, embed and materialize an atlas shared by all captured sources."""

from array import array
import os
import tempfile
import uuid

import bpy

from .layout import atlas_grid
from .edge_padding import pad_transparent_channels


def make_atlas(tiles, resolution, data=False, position=False):
    """Return a packed Blender RGBA image; no external asset path is required."""
    if position and not data:
        raise ValueError('Position atlases require floating-point storage')
    count = len(tiles)
    columns, rows = atlas_grid(count, resolution)
    width, height = columns * resolution, rows * resolution
    pixels = array('f', [0.0]) * (width * height * 4)
    row_width = resolution * 4
    for index, raw_tile in enumerate(tiles):
        tile = pad_transparent_channels(raw_tile, resolution, radius=1, data=data,
                                        position=position)
        if len(tile) != resolution * resolution * 4:
            raise ValueError("Tile %d has an invalid pixel count" % index)
        origin_x = (index % columns) * resolution
        origin_y = (index // columns) * resolution
        for y in range(resolution):
            dst = ((origin_y + y) * width + origin_x) * 4
            src = y * row_width
            pixels[dst:dst + row_width] = tile[src:src + row_width]
    image = bpy.data.images.new(("Simplify Depth " if data else "Simplify Atlas ") + uuid.uuid4().hex[:8],
                                 width=width, height=height,
                                 alpha=True, float_buffer=data)
    try:
        image.alpha_mode = 'STRAIGHT'
        if data:
            image.colorspace_settings.name = 'Non-Color'
        image['simplify_owned_atlas'] = True
        if position:
            image['simplify_atlas_kind'] = 'XYZ_FIRST_HIT_32F'
        image['simplify_atlas_storage'] = 'FLOAT32_EXR' if data else 'RGBA8_PNG'
        image.pixels.foreach_set(pixels)
        image.update()
        # Depth must retain normalized first-hit precision; 8-bit PNG
        # quantizes to ~1/255, larger than several high-quality ray steps.
        # Pack 32-bit floating point EXR depth/alpha and keep RGBA8 PNG for
        # the ordinary color atlas, preserving the original color workflow.
        with tempfile.TemporaryDirectory(prefix="simplify_atlas_") as workdir:
            extension = "exr" if data else "png"
            filepath = os.path.join(workdir, "atlas." + extension)
            image.filepath_raw = filepath
            image.file_format = 'OPEN_EXR' if data else 'PNG'
            image.save()
            image.pack()
            if image.packed_file is None:
                raise RuntimeError("Failed to pack atlas inside the .blend file")
        return image
    except Exception:
        bpy.data.images.remove(image)
        raise
