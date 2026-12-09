"""Mathematical contract for the single-plane shader; no Blender needed."""

import importlib.util
import math
from pathlib import Path
import random
import unittest

p = Path(__file__).resolve().parents[1] / 'simplify' / 'projection.py'
spec = importlib.util.spec_from_file_location('simplify_projection', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ProjectionTests(unittest.TestCase):
    def test_face_order_and_handedness(self):
        self.assertEqual(len(m.FACES), 6)
        for face, (normal, right, up) in m.FACE_BASIS.items():
            cross = (right[1]*up[2]-right[2]*up[1],
                     right[2]*up[0]-right[0]*up[2],
                     right[0]*up[1]-right[1]*up[0])
            self.assertEqual(normal, cross, face)
            self.assertEqual(m.face_uv(face, (0,0,0)), (.5,.5))

    def test_all_six_camera_directions(self):
        scenarios = [
            ((-1, 0, 0), 'POS_X'), ((1, 0, 0), 'NEG_X'),
            ((0, -1, 0), 'POS_Y'), ((0, 1, 0), 'NEG_Y'),
            ((0, 0, -1), 'POS_Z'), ((0, 0, 1), 'NEG_Z'),
        ]
        for ray, face in scenarios:
            hit = m.ray_box_hit((0,0,0), ray)
            self.assertIsNotNone(hit)
            self.assertEqual(hit[0], face)
            self.assertEqual(hit[1], (.5,.5))
            self.assertAlmostEqual(hit[2], -.5)

    def test_camera_line_not_just_forward_ray(self):
        # Fragment is within the front face of the projected cuboid.
        hit = m.ray_box_hit((0, 0, 0), (0.25, 0.4, -1))
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0], 'POS_Z')
        self.assertAlmostEqual(hit[3][2], .5)
        self.assertTrue(all(0 <= v <= 1 for v in hit[1]))

    def test_outside_and_parallel_miss(self):
        self.assertIsNone(m.ray_box_hit((1, 0, 0), (0, 0, 1)))
        self.assertIsNone(m.ray_box_hit((0, 0, 0), (0, 0, 0)))
        self.assertIsNone(m.ray_box_hit((math.nan,0,0), (1,0,0)))

    def test_asymmetric_uv_orientation(self):
        self.assertEqual(m.face_uv('POS_X', (0, .2, .3)), (.2,.7))
        self.assertEqual(m.face_uv('NEG_X', (0, .2, .3)), (.8,.7))
        self.assertEqual(m.face_uv('POS_Y', (.3, 0, .2)), (.8,.3))
        self.assertEqual(m.face_uv('NEG_Y', (.3, 0, .2)), (.8,.7))
        self.assertEqual(m.face_uv('POS_Z', (.3, .2, 0)), (.8,.7))
        self.assertEqual(m.face_uv('NEG_Z', (.3, .2, 0)), (.2,.7))

    def test_random_oblique_rays_enter_correct_surface(self):
        r = random.Random(72)
        for _ in range(500):
            direction = tuple(r.uniform(-2,2) for _ in range(3))
            hit = m.ray_box_hit((0,0,0),direction)
            self.assertIsNotNone(hit)
            face, uv, t, xyz = hit
            self.assertLessEqual(t, 0)
            normal = m.FACE_BASIS[face][0]
            self.assertAlmostEqual(m.dot(normal, xyz), .5, places=7)
            self.assertTrue(all(-1e-8 <= x <= 1 + 1e-8 for x in uv))

    def test_shader_formula_matches_slabs_on_many_perspective_rays(self):
        r = random.Random(253)
        for _ in range(5000):
            point = (r.uniform(-1.3,1.3), r.uniform(-1.3,1.3), r.uniform(-1.3,1.3))
            direction = tuple(r.uniform(-2,2) for _ in range(3))
            true_hit = m.ray_box_hit(point, direction)
            shader_hit = m.shader_equivalent_hit(point, direction)
            self.assertEqual(shader_hit is None, true_hit is None)
            if true_hit is not None:
                self.assertEqual(shader_hit[0], true_hit[0], (point, direction))
                for value, reference in zip(shader_hit[1], true_hit[1]):
                    self.assertAlmostEqual(value, reference, places=5)

    def test_edge_touch_and_invalid_geometry(self):
        with self.assertRaises(ValueError):
            m.ray_box_hit((0,0,0),(1,0,0),0)
        with self.assertRaises(ValueError):
            m.ray_box_hit((0,0),(1,0,0))
        hit = m.ray_box_hit((1, 0, 0),(-1,0,0))
        self.assertEqual(hit[0], 'POS_X')


if __name__ == '__main__':
    unittest.main()
