"""Independent 12,000-point pinhole ray projection tests (no bpy)."""
import importlib.util
import math
from pathlib import Path
import random
import unittest

path = Path(__file__).resolve().parents[1] / 'simplify' / 'orbit_projection_reference.py'
spec = importlib.util.spec_from_file_location('simplify_orbit_projection_reference', path)
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

def basis(a,e):
    az,el = map(math.radians,(a,e))
    outward = (math.cos(el)*math.cos(az),
               math.cos(el)*math.sin(az), math.sin(el))
    right = (-math.sin(az),math.cos(az),0)
    up = (-math.sin(el)*math.cos(az),
          -math.sin(el)*math.sin(az),math.cos(el))
    return right,up,outward

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

class OrbitPinholeTests(unittest.TestCase):
    def test_pinhole_intersection_matches_formula(self):
        rng = random.Random(20261209)
        for _ in range(12000):
            right,up,out = basis(rng.uniform(-720,720),rng.uniform(-90,90))
            span = rng.uniform(1,8)
            distance = rng.uniform(span*1.1,span*7)
            point = tuple(rng.uniform(-.45*span,.45*span) for _ in range(3))
            camera = tuple(v*distance for v in out)
            ray = tuple(p-v for p,v in zip(point,camera))
            t = -dot(camera,out)/dot(ray,out)
            hit = tuple(x+t*y for x,y in zip(camera,ray))
            expected = (.5+dot(hit,right)/span,.5+dot(hit,up)/span)
            actual = ref.project_to_capture(point,right,up,out,span,distance)
            for x,y in zip(expected,actual):
                self.assertAlmostEqual(x,y,places=11)

    def test_ortho_is_depth_invariant(self):
        right,up,out = basis(25,70)
        for z in (0,1,3):
            p = tuple(right[i]*.7 +up[i]*.4 +out[i]*z for i in range(3))
            for actual, expected in zip(
                ref.project_to_capture(p,right,up,out,4,10,False),
                (.5+.7/4,.5+.4/4)
            ):
                self.assertAlmostEqual(actual,expected,places=12)

    def test_matching_camera_plane_is_identity(self):
        right,up,out = basis(70,-40)
        p = tuple(right[i]*.8+up[i]*(-.4) for i in range(3))
        u,v = ref.project_to_capture(p,right,up,out,4,8)
        self.assertAlmostEqual(u,.7)
        self.assertAlmostEqual(v,.4)

    def test_invalid_depth_is_rejected(self):
        right,up,out = basis(0,0)
        with self.assertRaises(ValueError):
            ref.project_to_capture(out,right,up,out,1,1)

    def test_perspective_differs_at_oblique_angles(self):
        right,up,out = basis(45,22.5)
        p = (1,1,0)
        self.assertNotEqual(ref.project_to_capture(p,right,up,out,4,6),
                            ref.project_to_capture(p,right,up,out,4,6,False))

if __name__ == '__main__':
    unittest.main()
