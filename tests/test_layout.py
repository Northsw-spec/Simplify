"""Pure-Python checks; import without the Blender bpy runtime."""

import importlib.util
import pathlib
import unittest

MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / 'simplify' / 'layout.py'
SPEC = importlib.util.spec_from_file_location('simplify_layout_test', MODULE_PATH)
layout = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(layout)


class AtlasLayoutTests(unittest.TestCase):
    def test_six_faces(self):
        self.assertEqual(len(layout.FACES), 6)
        self.assertEqual(set(layout.FACES),
                         {'POS_X', 'NEG_X', 'POS_Y', 'NEG_Y', 'POS_Z', 'NEG_Z'})

    def test_grid_size(self):
        self.assertEqual(layout.atlas_grid(6, 256), (3, 2))
        self.assertEqual(layout.atlas_grid(24, 256), (5, 5))

    def test_tile_rectangles_do_not_overlap(self):
        rectangles = [layout.tile_rect(i, 23, 128) for i in range(23)]
        self.assertEqual(len({(r[0], r[1]) for r in rectangles}), 23)
        self.assertEqual(rectangles[0], (0, 0, 128, 128))
        self.assertEqual(rectangles[5], (0, 128, 128, 128))

    def test_uv_boundaries_inside_tiles(self):
        res, count = 256, 6
        for i in range(count):
            x, y, _, _ = layout.tile_rect(i, count, res)
            cols, rows = layout.atlas_grid(count, res)
            for u, v in ((0, 0), (1, 1), (.5, .5)):
                ax, ay = layout.atlas_uv(u, v, i, count, res)
                self.assertGreater(ax * cols * res, x)
                self.assertLess(ax * cols * res, x + res)
                self.assertGreater(ay * rows * res, y)
                self.assertLess(ay * rows * res, y + res)

    def test_rejects_bad_dimensions(self):
        with self.assertRaises(ValueError):
            layout.atlas_grid(0, 256)
        with self.assertRaises(ValueError):
            layout.atlas_grid(400, 512, max_edge=4096)
        with self.assertRaises(IndexError):
            layout.tile_rect(6, 6, 256)


if __name__ == '__main__':
    unittest.main()
