"""Bpy-free regression: analytical virtual-plane choice vs. AABB entry."""

import importlib.util
import math
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ref = load('virtual_planes_reference', 'simplify/virtual_planes_reference.py')
projection = load('projection', 'simplify/projection.py')


class VirtualProjectionTests(unittest.TestCase):
    def test_six_axis_views(self):
        for face, (normal, _right, _up) in ref.FACE_BASIS.items():
            toward_center = tuple(-n for n in normal)
            result = ref.nearest_three_virtual_projection((0, 0, 0), toward_center)
            self.assertEqual(result['face'], face)
            self.assertEqual(result['uv'], (0.5, 0.5))

    def test_matches_independent_box_entry_for_interior_rays(self):
        rng = random.Random(20261209)
        for _ in range(2000):
            point = tuple(rng.uniform(-0.3, 0.3) for _ in range(3))
            direction = tuple(rng.uniform(-1, 1) for _ in range(3))
            expected = projection.ray_box_hit(point, direction)
            actual = ref.nearest_three_virtual_projection(point, direction)
            self.assertIsNotNone(actual)
            self.assertEqual(actual['face'], expected[0], (point, direction))
            for a, b in zip(actual['uv'], expected[1]):
                self.assertAlmostEqual(a, b, places=7)

    def test_interior_off_axis_perspective_changes_uv(self):
        # A non-axial ray must shift the UV on the selected virtual plane.
        hit = ref.nearest_three_virtual_projection((0.25, 0, 0), (0.1, 0, -1))
        self.assertEqual(hit['face'], 'POS_Z')
        self.assertAlmostEqual(hit['uv'][0], .70)
        self.assertAlmostEqual(hit['uv'][1], .50)

    def test_virtual3_is_cube_entry_not_real_mesh_visibility(self):
        point = (.15, .20, .10)
        direction = (-.3, -.5, -1)
        candidate = ref.nearest_three_virtual_projection(point, direction)
        entry = projection.ray_box_hit(point, direction)
        self.assertEqual(candidate['face'], entry[0])
        self.assertNotIn('sampled_alpha', candidate)
        self.assertNotIn('physical_depth', candidate)

    def test_nonfinite_and_zero_direction(self):
        self.assertIsNone(ref.nearest_three_virtual_projection((0, 0, 0), (0, 0, 0)))
        with self.assertRaises(ValueError):
            ref.nearest_three_virtual_projection((math.nan, 0, 0), (1, 0, 0))


if __name__ == '__main__':
    unittest.main()
