"""Depth interval guard truth table without importing bpy."""
import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'visibility_math.py'
spec=importlib.util.spec_from_file_location('simplify_visibility_math',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class DepthWindowTests(unittest.TestCase):
    def test_closed_interval(self):
        v=m.plausible_first_interval
        self.assertFalse(v(.1,.2,.6))
        self.assertTrue(v(.3,.2,.6))
        self.assertTrue(v(.5,.2,.6))
        self.assertFalse(v(.8,.2,.6))

    def test_open_mesh_has_no_far_bound(self):
        self.assertTrue(m.plausible_first_interval(.95,.2,None))
        self.assertFalse(m.plausible_first_interval(.1,.2,None))

    def test_empty_pixel(self):
        self.assertFalse(m.plausible_first_interval(.4,.1,.9,occupied=False))

    def test_invalid_depth_order_rejected(self):
        for value in (0.0, .1, .2):
            with self.assertRaises(ValueError):
                m.plausible_first_interval(.3,.2,value)

    def test_tolerance_is_controlled(self):
        self.assertTrue(m.plausible_first_interval(.605,.2,.6))
        self.assertFalse(m.plausible_first_interval(.615,.2,.6))
        with self.assertRaises(ValueError):
            m.plausible_first_interval(.4,.2,.6,tolerance=-.1)


if __name__=='__main__':
    unittest.main()
