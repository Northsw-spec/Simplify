"""Independent continuity/geometry contracts for the near-center shader."""
import importlib.util
import math
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'orbit_near_center_math.py'
spec=importlib.util.spec_from_file_location('simplify_orbit_near_center_math',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class NearCenterShaderMathTests(unittest.TestCase):
    def test_outside_transition_is_exactly_unchanged(self):
        for d in (1.0,2.0,6.0,100.0):
            self.assertEqual(m.near_center_extension(d,1.0),0.0)
            self.assertEqual(m.near_center_direction((d,0.,0.),
                             (1.,0.,0.),1.0),(1.,0.,0.))

    def test_center_direction_tracks_camera_not_undefined_position(self):
        for vec in ((1.,0.,0.),(0.,1.,0.),(-1.,0.,0.),
                    (0.,0.,1.),(0.,0.,-1.)):
            self.assertEqual(m.near_center_direction(
                (0.,0.,0.),vec,1.0),vec)
        self.assertEqual(m.near_center_extension(0.0,1.0),1.0)

    def test_c1_fade_has_no_velocity_jump_at_outer_boundary(self):
        eps=1e-5
        a=m.near_center_extension(1.0-eps,1.0)
        b=m.near_center_extension(1.0,1.0)
        c=m.near_center_extension(1.0+eps,1.0)
        self.assertLess(abs((b-a)/eps),.0001)
        self.assertEqual((c-b)/eps,0.0)

    def test_virtual_plane_does_not_pass_camera_at_source_center(self):
        n=(1.,0.,0.)
        # Stationary far shell at x=-2.75, eye at source center.
        p=(-2.75,.4,-.2)
        incoming=(1.,0.,0.)
        extension=m.near_center_extension(0.0,1.5)
        q=m.intersect_virtual_plane(p,incoming,n,(0.,0.,0.),
                                   -extension)
        self.assertAlmostEqual(q[0],-1.5)
        self.assertAlmostEqual(q[1],.4)
        self.assertAlmostEqual(q[2],-.2)

    def test_eye_side_crossing_does_not_flip_at_center(self):
        r=1.5;n=(1.,0.,0.)
        values=[m.near_center_direction((d,0.,0.),n,r)[0]
                for d in (-.01,0.,.01)]
        self.assertTrue(all(v>.99 for v in values))

    def test_invalid_fails_closed(self):
        for d,r in ((-1,1),(0,0),(math.inf,1)):
            with self.assertRaises(ValueError):
                m.near_center_extension(d,r)

if __name__=='__main__':
    unittest.main()
