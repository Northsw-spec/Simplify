"""Unit tests for C1 orbit atlas weights, periodic seam and pole limits."""
import importlib.util
import math
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'orbit_angular_weights.py'
spec=importlib.util.spec_from_file_location('simplify_orbit_angular_weights',p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class AngularWeightTests(unittest.TestCase):
    def test_partition_of_unity_and_no_negative_weights(self):
        for az in (0.,.0001,9.9999,10.,35.,359.9999,360.,720.):
            for el in (-90.,-89.9999,-67.5,-.001,0.,22.5,89.9999,90.):
                weights=[w for a,e,w in m.orbit_neighbors(az,el)]
                self.assertAlmostEqual(sum(weights),1.,places=11)
                self.assertTrue(all(0.<=w<=1. for w in weights))

    def test_angular_bin_midpoint_unchanged_for_ab_baselines(self):
        for az in (5.,15.,315.,355.):
            a=m.orbit_neighbors(az,22.5,smooth=True)
            b=m.orbit_neighbors(az,22.5,smooth=False)
            self.assertEqual(a,b)

    def test_c1_derivative_zero_at_azimuth_boundaries(self):
        sample=lambda az,e: math.cos(2.*math.pi*az/36.)+.03*e
        h=1e-4
        for az in (0.,10.,90.,180.,270.,360.):
            left=(m.weighted_color(az,0.,sample)-
                  m.weighted_color(az-h,0.,sample))/h
            right=(m.weighted_color(az+h,0.,sample)-
                   m.weighted_color(az,0.,sample))/h
            self.assertLess(abs(left),.001)
            self.assertLess(abs(right),.001)
            self.assertLess(abs(left-right),.001)

    def test_poles_are_azimuth_independent_and_smooth(self):
        def sample(a,e):
            return .1*a + .02*e
        for pole in (-90.,90.):
            values=[m.weighted_color(az,pole,sample)
                    for az in (0.,40.,110.,180.,359.,360.)]
            self.assertTrue(all(abs(v-values[0])<1e-12
                                for v in values))
            nearby=pole+(1e-4 if pole<0 else -1e-4)
            self.assertLess(abs(
                m.weighted_color(0.,pole,sample)-
                m.weighted_color(359.9,nearby,sample)),1e-5)

    def test_smoothstep_has_zero_endpoint_slopes(self):
        h=1e-6
        self.assertAlmostEqual(m.angular_smoothstep(0),0)
        self.assertAlmostEqual(m.angular_smoothstep(1),1)
        # Exact slope at each endpoint is zero; the forward finite
        # difference is O(h), with ~1e-10 float rounding in (1-f(1-h)).
        # Do not mistake roundoff for a real C1 discontinuity.
        self.assertLess(m.angular_smoothstep(h)/h,4e-6)
        self.assertLess((1-m.angular_smoothstep(1-h))/h,4e-6)

    def test_gpu_arc_sine_roundoff_is_bounded_at_exact_poles(self):
        for z,expected in ((1.0,90.),(1.+1e-6,90.),
                           (-1.0,-90.),(-1.-1e-6,-90.),
                           (0.0,0.)):
            self.assertAlmostEqual(m.elevation_from_unit_z(z),expected)
        with self.assertRaises(ValueError):
            m.elevation_from_unit_z(float('nan'))

    def test_bad_values_are_rejected(self):
        for az,elev in ((float('nan'),0.),(0.,float('inf')),(0.,91.)):
            with self.assertRaises(ValueError):
                m.orbit_neighbors(az,elev)

if __name__=='__main__':
    unittest.main()
