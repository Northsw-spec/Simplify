"""Pure Python validation of six orthographic-view depth corrections."""
import importlib.util
from pathlib import Path
import random
import sys
import types
import unittest

ROOT=Path(__file__).resolve().parents[1]
# Import without bpy; the geometry reference and fusion math are pure Python.
package=sys.modules.setdefault('simplify',types.ModuleType('simplify'))
package.__path__=[str(ROOT/'simplify')]
spec=importlib.util.spec_from_file_location('simplify.projection',ROOT/'simplify'/'projection.py')
p=importlib.util.module_from_spec(spec)
sys.modules['simplify.projection']=p
spec.loader.exec_module(p)
spec=importlib.util.spec_from_file_location('simplify.multiview_math',ROOT/'simplify'/'multiview_math.py')
m=importlib.util.module_from_spec(spec)
sys.modules['simplify.multiview_math']=m
spec.loader.exec_module(m)


class MultiViewMathTests(unittest.TestCase):
    def test_face_projection_matches_capture_basis(self):
        rng=random.Random(125)
        for axis in range(3):
            for sign in (-1,1):
                face=m.face_for_axis(axis,sign)
                for _ in range(600):
                    point=tuple(rng.uniform(-.3,.3) for _ in range(3))
                    ray=tuple(rng.uniform(-.3,.3) for _ in range(3))
                    t=rng.random()*2
                    q=tuple(point[i]+t*ray[i] for i in range(3))
                    self.assertEqual(m.axis_uv_at(axis,sign,point,ray,t),
                                     p.face_uv(face,q))

    def test_inward_depth_and_correction(self):
        rng=random.Random(127)
        for axis in range(3):
            for sign in (-1,1):
                for _ in range(400):
                    point=tuple(rng.uniform(-.4,.4) for _ in range(3))
                    ray=[rng.uniform(-.3,.3) for _ in range(3)]
                    ray[axis]=-sign*.8
                    t=rng.random()*.5
                    depth=m.inward_depth(axis,sign,point,ray,t)
                    shift=rng.random()*.1
                    result=m.positive_depth_correction(
                        axis,sign,point,ray,t,depth+shift,bias=0)
                    self.assertAlmostEqual(result,shift/.8,places=11)

    def test_nonforward_axis_has_no_correction(self):
        self.assertEqual(m.positive_depth_correction(
            0,+1,(0,0,0),(+.6,0,0),0,.7),0.0)

    def test_correction_never_moves_backward(self):
        self.assertEqual(m.positive_depth_correction(
            0,+1,(0,0,0),(-1,0,0),0,0.2),0)

    def test_face_threshold_handles_diagonal_and_axis(self):
        self.assertEqual(m.facing_axes((1,0,0)),(0,))
        self.assertEqual(m.facing_axes((.6,.6,.6)),(0,1,2))
        self.assertEqual(m.facing_axes((.1,.95,.25)),(1,))


if __name__=='__main__':
    unittest.main()


class MultiViewBudgetTests(unittest.TestCase):
    def test_texture_budget_with_correction(self):
        spec=importlib.util.spec_from_file_location('simplify_quality_budget',
                 ROOT/'simplify'/'quality.py')
        q=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(q)
        self.assertEqual(q.estimated_total_texture_nodes(32,3,0),37)
        self.assertEqual(q.estimated_total_texture_nodes(32,3,2),43)
        self.assertEqual(q.estimated_total_texture_nodes(32,3,4),49)
        for invalid in (-1,5,True,1.2):
            with self.assertRaises(ValueError):
                q.estimated_total_texture_nodes(32,3,invalid)
