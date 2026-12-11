"""Falsify alpha popping in the analytic two-face P0 shell transfer."""
import importlib.util
import math
from pathlib import Path
import random
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'orbit_shell_face_math.py'
spec=importlib.util.spec_from_file_location('simplify_shell_face_math',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class SoftShellTests(unittest.TestCase):
    def test_outside_front_and_inside_back_are_exact(self):
        for x in (2.91,3.,5.,100.):
            self.assertEqual(m.inside_weight((x,0.,0.),2.75,.01),0.)
        for pos in ((0.,0.,0.),(2.75,0.,0.),(0.,2.75,0.),
                    (2.5,2.0,2.5)):
            self.assertEqual(m.inside_weight(pos,2.75),1.)

    def test_render_near_clip_safety_offset(self):
        # Actual EEVEE counterexample: at x=2.800 near face distance=.05
        # and camera near clip=.1, so it CANNOT participate in a blend.
        # The alpha-conserving formula is valid only where both layers
        # survive clipping; x<2.9 must select the back layer alone.
        for distance in (2.75,2.8,2.875,2.9):
            self.assertEqual(m.inside_weight((distance,0.,0.),2.75),1.)
        self.assertAlmostEqual(
            m.inside_weight((3.025,0.,0.),2.75),.5)
        self.assertEqual(m.inside_weight((3.15,0.,0.),2.75),0.)

    def test_half_transfer_is_symmetric(self):
        self.assertAlmostEqual(m.inside_weight((3.025,0.,0.),2.75),.5)
        self.assertAlmostEqual(m.inside_weight((-3.025,0.,0.),2.75),.5)

    def test_c1_derivative_zero_at_both_transition_limits(self):
        h=1e-5
        for edge in (2.90,3.15):
            a=m.inside_weight((edge-h,0.,0.),2.75)
            b=m.inside_weight((edge,0.,0.),2.75)
            c=m.inside_weight((edge+h,0.,0.),2.75)
            self.assertLess(abs((b-a)/h),.0005)
            self.assertLess(abs((c-b)/h),.0005)

    def test_alpha_is_preserved_through_randomized_faces(self):
        rng=random.Random(2741)
        for _ in range(12000):
            a=rng.random()
            w=rng.random()
            front,back=m.layer_alphas(a,w)
            self.assertTrue(0.<=front<=1.)
            self.assertTrue(0.<=back<=1.)
            self.assertAlmostEqual(m.composite_alpha(front,back),a,places=11)
            self.assertAlmostEqual(m.composite_alpha(back,front),a,places=11)
        for a,w in ((0.,0.),(0.,1.),(1.,0.),(1.,1.),(.5,.5)):
            f,b=m.layer_alphas(a,w)
            self.assertAlmostEqual(m.composite_alpha(f,b),a,places=12)

    def test_transfer_smooth_through_three_axis_corner(self):
        h=1e-3
        for x in (2.90,2.95,3.025,3.10,3.15):
            values=[m.inside_weight((x+step,2.9,2.9),2.75)
                    for step in (-h,0.,h)]
            self.assertLess(abs(values[2]-values[0]),.02)
            for weight in values:
                f,b=m.layer_alphas(.5,weight)
                self.assertAlmostEqual(m.composite_alpha(f,b),.5,places=12)

    def test_fails_closed_on_bad_inputs(self):
        for args in (((math.nan,0,0),2.75),((0,0),2.75),
                     ((0,0,0),0.),((0,0,0),-1.)):
            with self.assertRaises(ValueError):
                m.inside_weight(*args)
        for alpha,inside in ((-1.,.5),(1.2,.5),(.5,1.2),
                             (math.nan,.2),(.5,math.inf)):
            with self.assertRaises(ValueError):
                m.layer_alphas(alpha,inside)


if __name__=='__main__':
    unittest.main()
