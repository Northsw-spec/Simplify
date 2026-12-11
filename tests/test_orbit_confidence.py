"""No-bpy contracts for continuous XYZ residual and atlas edge confidence."""
import importlib.util
import math
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'simplify' / 'orbit_confidence_math.py'
spec = importlib.util.spec_from_file_location('simplify_orbit_confidence_math',path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class XYZConfidenceTests(unittest.TestCase):
    def test_exact_correspondence_is_full_weight(self):
        for resolution in (16,64,128):
            self.assertEqual(m.residual_confidence(0.,0.,resolution),1.)

    def test_four_pixel_mismatch_uses_no_wrong_surface_color(self):
        for resolution in (16,64,128):
            self.assertEqual(m.residual_confidence(4./resolution,0.,resolution),0.)
            self.assertEqual(m.residual_confidence(.1,10./resolution,resolution),0.)

    def test_residual_confidence_is_continuous_across_error_boundary(self):
        for resolution in (16,64,128):
            near = 4./resolution
            self.assertLess(abs(m.residual_confidence(near-1.e-6,0.,resolution) -
                                m.residual_confidence(near+1.e-6,0.,resolution)),1.e-4)

    def test_monotonic_and_bounded(self):
        for resolution in (16,64,128):
            vals=[m.residual_confidence(i/(100*resolution),0,resolution)
                  for i in range(0,600)]
            self.assertEqual(vals[0],1.)
            self.assertEqual(vals[-1],0.)
            self.assertTrue(all(0 <= v <= 1 for v in vals))
            self.assertTrue(all(a>=b for a,b in zip(vals,vals[1:])))

    def test_corrected_uv_outside_tile_fades_to_baseline(self):
        for resolution in (16,64,128):
            for point in ((-.01,.5),(1.01,.5),(.5,-.001),(.5,1.001),
                          (0.,.5),(1.,.5)):
                self.assertEqual(m.edge_confidence(*point,resolution),0.)
            self.assertEqual(m.edge_confidence(.5,.5,resolution),1.)

    def test_edge_transition_has_no_binary_switch(self):
        for resolution in (16,64,128):
            a=m.edge_confidence(-1e-6,.5,resolution)
            b=m.edge_confidence(+1e-6,.5,resolution)
            self.assertLess(abs(a-b),1e-4)
            self.assertTrue(0 < m.edge_confidence(1./resolution,.5,resolution)<1)

    def test_bad_values_are_fail_closed(self):
        for f, args in (
            (m.residual_confidence,(math.nan,0,128)),
            (m.residual_confidence,(0,0,0)),
            (m.edge_confidence,(math.inf,.5,128)),
            (m.edge_confidence,(0,.5,-1))):
            with self.assertRaises(ValueError): f(*args)

if __name__ == '__main__':
    unittest.main()
