"""Independent periodic C2 B-spline contract; no Blender needed."""
import importlib.util
import math
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'orbit_angular_weights.py'
spec=importlib.util.spec_from_file_location('simplify_orbit_weights',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class BSplineAzimuthTests(unittest.TestCase):
    def test_partition_of_unity_8_taps(self):
        for az in (-360.01,-.00001,0.,.00001,9.9999,10.,89.3,
                   179.99,350.,359.99999,360.,720.):
            for el in (-90.,-89.999,0.,22.5,89.999,90.):
                taps=m.orbit_neighbors_bspline(az,el)
                self.assertEqual(len(taps),8)
                self.assertAlmostEqual(sum(w for _a,_e,w in taps),1.,places=12)
                self.assertTrue(all(w>=-1e-14 for _a,_e,w in taps))

    def test_c2_continuity_at_every_azimuth_bin_and_seam(self):
        f=lambda a,e: (.5+.3*math.sin(5*2*math.pi*a/36)+.1*e)
        g=lambda angle:m.weighted_color_bspline(angle,0.,f)
        h=.001
        for angle in range(0,361,10):
            left=(g(angle)-g(angle-h))/h
            right=(g(angle+h)-g(angle))/h
            self.assertLess(abs(left-right),3e-4,(angle,left,right))
            if angle in (0,10,20,30):
                self.assertGreater(max(abs(left),abs(right)),.001)
            sec_left=(g(angle)-2*g(angle-h)+g(angle-2*h))/(h*h)
            sec_right=(g(angle+2*h)-2*g(angle+h)+g(angle))/(h*h)
            self.assertLess(abs(sec_left-sec_right),.005,
                            (angle,sec_left,sec_right))

    def test_legacy_c1_weight_stalls_where_spline_moves(self):
        f=lambda a,e: math.sin(2*math.pi*a/36)+.25*e
        h=1e-3
        for angle in (0.,10.,20.,30.):
            legacy=(m.weighted_color(angle+h,0.,f)-
                    m.weighted_color(angle-h,0.,f))/(2*h)
            spline=(m.weighted_color_bspline(angle+h,0.,f)-
                    m.weighted_color_bspline(angle-h,0.,f))/(2*h)
            self.assertLess(abs(legacy),.00001)
            self.assertGreater(abs(spline),.005)

    def test_poles_remain_single_canonical_capture(self):
        f=lambda a,e: .03*a+.4*e
        for pole in (-90.,90.):
            expected=f(0,0 if pole<0 else 8)
            for az in (-360.,0.,13.,173.,360.,719.):
                self.assertAlmostEqual(
                    m.weighted_color_bspline(az,pole,f),expected,places=11)

    def test_invalid_nonfinite_rejected(self):
        for az,el in ((float('nan'),0.),(0.,float('nan')),
                      (0.,float('inf')),(0.,91.)):
            with self.assertRaises(ValueError):
                m.orbit_neighbors_bspline(az,el)


if __name__=='__main__':
    unittest.main()
