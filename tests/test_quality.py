"""Test depth quality presets independently of bpy."""
import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).resolve().parents[1] / 'simplify' / 'quality.py'
spec = importlib.util.spec_from_file_location('simplify_quality_test', p)
quality = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quality)


class QualityTests(unittest.TestCase):
    def test_quality_presets(self):
        self.assertEqual(quality.resolve_depth_steps('PREVIEW', 4), 8)
        self.assertEqual(quality.resolve_depth_steps('HIGH', 4), 32)
        self.assertEqual(quality.resolve_depth_steps('EXTREME', 4), 96)

    def test_custom_quality(self):
        for count in (4, 17, 64, 128):
            self.assertEqual(quality.resolve_depth_steps('CUSTOM', count), count)

    def test_reject_bad_quality(self):
        for name, count in (('UNKNOWN', 8), ('CUSTOM', 2),
                            ('CUSTOM', 129), ('CUSTOM', True),
                            ('CUSTOM', 1.5)):
            with self.assertRaises(ValueError):
                quality.resolve_depth_steps(name, count)

    def test_sample_node_count(self):
        for count in (8, 16, 32, 64, 96, 128):
            self.assertEqual(quality.estimated_texture_nodes(count), count + 2)
        with self.assertRaises(ValueError):
            quality.estimated_texture_nodes(0)


if __name__ == '__main__':
    unittest.main()
