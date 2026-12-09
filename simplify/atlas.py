"""Assemble, embed and materialize an atlas shared by all captured sources."""

from array import array
import os
import tempfile
import uuid

import bpy

from .layout import atlas_grid


def make_atlas(tiles, resolution, data=False):
    """Return a packed Blender RGBA image; no external asset path is required."""
    count = len(tiles)
    columns, rows = atlas_grid(count, resolution)
    width, height = columns * resolution, rows * resolution
    pixels = array('f', [0.0]) * (width * height * 4)
    row_width = resolution * 4
    for index, tile in enumerate(tiles):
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
                                 alpha=True, float_buffer=False)
    try:
        image.alpha_mode = 'STRAIGHT'
        if data:
            image.colorspace_settings.name = 'Non-Color'
        image['simplify_owned_atlas'] = True
        image.pixels.foreach_set(pixels)
        image.update()
        # Pack from an actual PNG so that the texture survives a saved .blend.
        with tempfile.TemporaryDirectory(prefix="simplify_atlas_") as workdir:
            filepath = os.path.join(workdir, "atlas.png")
            image.filepath_raw = filepath
            image.file_format = 'PNG'
            image.save()
            image.pack()
            if image.packed_file is None:
                raise RuntimeError("Failed to pack atlas inside the .blend file")
        return image
    except Exception:
        bpy.data.images.remove(image)
        raise
