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

    def test_selector_is_defined_at_exact_opposed_eye_plane(self):
        r=1.7875
        n=(1.,0.,0.)
        at=m.near_center_direction((-.5*r,0.,0.),n,r)
        self.assertEqual(at,n)
        self.assertEqual(m.eye_plane_visibility((-.5*r,0.,0.),n,r),0.)

    def test_selector_guard_does_not_just_move_zero(self):
        r=1.7875
        n=(1.,0.,0.)
        for fraction in (.495,.4999,.5,.50001,.5001,.501,.51,.75):
            direction=m.near_center_direction((-fraction*r,0.,0.),n,r)
            self.assertTrue(all(math.isfinite(x) for x in direction))
            self.assertAlmostEqual(sum(x*x for x in direction),1.)
            self.assertEqual(direction,n)
        self.assertEqual(m.near_center_direction((-2*r,0.,0.),n,r),
                         (-1.,0.,0.))

    def test_guard_does_not_modify_visible_nonopposed_view(self):
        r=1.7875
        n=(1.,0.,0.)
        for d in (0.,.1*r,.5*r,.9*r,2*r):
            self.assertEqual(m.near_center_direction((d,0.,0.),n,r),n)
        p=(.3*r,.2*r,0.)
        ext=m.near_center_extension(math.hypot(p[0],p[1]),r)
        v=(p[0]+ext,p[1],0.)
        l=math.hypot(v[0],v[1])
        actual=m.near_center_direction(p,n,r)
        for actual_axis,expected_axis in zip(actual,(v[0]/l,v[1]/l,0.)):
            self.assertAlmostEqual(actual_axis,expected_axis,places=12)

    def test_opposed_eye_plane_crossing_fades_instead_of_flipping(self):
        r=1.7875
        n=(1.,0.,0.)
        before=m.eye_plane_visibility((-.49*r,0.,0.),n,r)
        at=m.eye_plane_visibility((-.50*r,0.,0.),n,r)
        after=m.eye_plane_visibility((-.51*r,0.,0.),n,r)
        self.assertTrue(0 < before < .2)
        self.assertEqual(at,0.0)
        self.assertEqual(after,0.0)
        # Eye plane can pass precisely through the camera at d=R/2.
        self.assertAlmostEqual(m.near_center_extension(.5*r,r),.5*r)

    def test_source_facing_eye_plane_has_no_alpha_regression(self):
        r=1.7875;n=(1.,0.,0.)
        for d in (0.,.1,.49*r,.5*r,.51*r,1.0,6.0):
            self.assertEqual(
                m.eye_plane_visibility((d,0.,0.),n,r),1.0)

    def test_looking_away_far_from_source_is_hidden(self):
        r=1.7875;n=(1.,0.,0.)
        for d in (.5*r,.51*r,.9*r,2*r,10*r):
            self.assertEqual(
                m.eye_plane_visibility((-d,0.,0.),n,r),0.0)

    def test_invalid_visibility_parameters_rejected(self):
        with self.assertRaises(ValueError):
            m.eye_plane_visibility((0.,0.,0.),(1.,0.,0.),0.)
        with self.assertRaises(ValueError):
            m.eye_plane_visibility((0.,0.,0.),(1.,0.,0.),1.,0.)
        with self.assertRaises(ValueError):
            m.eye_plane_visibility((float('nan'),0.,0.),(1.,0.,0.),1.)

    def test_invalid_fails_closed(self):
        for d,r in ((-1,1),(0,0),(math.inf,1)):
            with self.assertRaises(ValueError):
                m.near_center_extension(d,r)

if __name__=='__main__':
    unittest.main()
