"""Independent perspective, orientation and ordering regression tests."""
import importlib.util
from pathlib import Path
import unittest
from math import sqrt

path=Path(__file__).resolve().parents[1]/'simplify'/'virtual_planes_reference.py'
spec=importlib.util.spec_from_file_location('virtual_planes_reference',path)
ref=importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)


class VirtualPlanesTests(unittest.TestCase):
    def test_six_face_centers_have_half_uv(self):
        for face,(normal,_,__) in ref.FACE_BASIS.items():
            ray=tuple(2*n for n in normal)
            direction=tuple(-n for n in normal)
            h=ref.intersect_virtual_face(ray,direction,face)
            self.assertTrue(h['inside'],face)
            self.assertEqual(h['uv'],(.5,.5),face)
            self.assertAlmostEqual(h['t'],1.5)

    def test_perspective_parallax_changes_uv(self):
        h=ref.intersect_virtual_face((1,0,2),(-1,0,-2),'POS_Z')
        self.assertAlmostEqual(h['t'],.75)
        self.assertAlmostEqual(h['point'][0],.25)
        self.assertEqual(h['uv'],(.75,.5))

    def test_six_faces_correct_u_handedness(self):
        for face,(normal,right,up) in ref.FACE_BASIS.items():
            for vector, uv_idx in ((right,0),(up,1)):
                cam=tuple(2*n+.25*vec for n,vec in zip(normal,vector))
                direction=tuple(-n for n in normal)
                hit=ref.intersect_virtual_face(cam,direction,face)
                self.assertIsNotNone(hit)
                self.assertAlmostEqual(hit['uv'][uv_idx],.75)
                self.assertTrue(hit['inside'])

    def test_parallel_ray_returns_none(self):
        self.assertIsNone(ref.intersect_virtual_face((0,0,1),(1,0,0),'POS_Z'))

    def test_backwards_ray_returns_none(self):
        self.assertIsNone(ref.intersect_virtual_face((0,0,2),(0,0,1),'POS_Z'))

    def test_outside_face_reports_no_coverage(self):
        h=ref.intersect_virtual_face((2,0,2),(0,0,-1),'POS_Z')
        self.assertIsNotNone(h)
        self.assertFalse(h['inside'])

    def test_facing_triplet(self):
        self.assertEqual(ref.camera_facing_virtual_faces((1,-3,2)),
                         ('POS_X','NEG_Y','POS_Z'))

    def test_distance_order_uses_nearest_virtual_surface(self):
        ray=(2,2,2); direction=(-1,-1,-1)
        hits=ref.sort_nearest_intersections(ray,direction,
                                             ('POS_X','POS_Y','POS_Z'),
                                             (.25,.35,.45))
        self.assertEqual(len(hits),3)
        self.assertEqual([x['face'] for x in hits],
                         ['POS_Z','POS_Y','POS_X'])
        self.assertEqual([round(x['t'],2) for x in hits],
                         [1.55,1.65,1.75])

    def test_rejects_nonfinite_and_bad_dimensions(self):
        for p in ((0,0,float('nan')),(0,0),('x',0,0)):
            with self.assertRaises((ValueError,TypeError)):
                ref.intersect_virtual_face(p,(0,0,-1),'POS_Z')

    def test_does_not_claim_alpha_or_hidden_surface(self):
        hits=ref.sort_nearest_intersections((0,0,2),(0,0,-1),
                                            ('POS_Z','NEG_Z'),(.5,.5))
        self.assertEqual(len(hits),2)
        self.assertEqual(hits[0]['face'],'POS_Z')
        self.assertLess(hits[0]['distance'], hits[1]['distance'])
        self.assertNotIn('sampled_alpha',hits[0])

    def test_rigid_scale_ray_coordinate_invariance(self):
        # For affine scaling S, (S p + t S d) intersects transformed plane
        # at the same t; no camera-distance-dependent shape stretching.
        p=(1,0,2);d=(-1,0,-2)
        h=ref.intersect_virtual_face(p,d,'POS_Z')
        scale=(2,.5,3)
        world_origin=tuple(a*b for a,b in zip(p,scale))
        world_direction=tuple(a*b for a,b in zip(d,scale))
        world_hit=tuple(world_origin[i]+h['t']*world_direction[i]
                        for i in range(3))
        self.assertAlmostEqual(world_hit[2],.5*scale[2])
        self.assertAlmostEqual(world_hit[0],h['point'][0]*scale[0])


if __name__=='__main__':
    unittest.main()
