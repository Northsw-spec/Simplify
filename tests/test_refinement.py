"""Pure Python validation for bounded depth refinement quality controls."""

import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).resolve().parents[1] / 'simplify' / 'quality.py'
spec = importlib.util.spec_from_file_location('simplify_refinement_quality', p)
quality = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quality)


class RefinementQualityTests(unittest.TestCase):
    def test_allowed_refinement_range(self):
        for count in (0, 1, 3, 6, 8):
            self.assertEqual(quality.validate_refinement_steps(count), count)

    def test_invalid_refinement_values(self):
        for count in (-1, 9, 10, 128, True, False, 1.4, '3'):
            with self.assertRaises(ValueError):
                quality.validate_refinement_steps(count)

    def test_texture_node_budget(self):
        self.assertEqual(quality.estimated_total_texture_nodes(32, 0), 34)
        self.assertEqual(quality.estimated_total_texture_nodes(32, 3), 37)
        self.assertEqual(quality.estimated_total_texture_nodes(96, 8), 106)

    def test_invalid_coarse_steps_disallowed(self):
        with self.assertRaises(ValueError):
            quality.estimated_total_texture_nodes(129, 3)


if __name__ == '__main__':
    unittest.main()
