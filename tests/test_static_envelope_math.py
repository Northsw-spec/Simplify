"""Envelope ray invariance proof across perspective/orthographic rotations."""
import importlib.util
import math
from pathlib import Path
import random
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'static_envelope_math.py'
spec=importlib.util.spec_from_file_location('simplify_static_envelope_math',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class EnvelopeRayTests(unittest.TestCase):
    def test_perspective_projections_do_not_depend_on_shell_hit_depth(self):
        r=random.Random(9265)
        for _ in range(12000):
            az=r.uniform(-math.pi,math.pi)
            el=r.uniform(-1.48,1.48)
            n=(math.cos(el)*math.cos(az),
               math.cos(el)*math.sin(az),math.sin(el))
            right=(-math.sin(az),math.cos(az),0)
            up=(-math.sin(el)*math.cos(az),
                -math.sin(el)*math.sin(az),math.cos(el))
            center=(r.uniform(-12,12),r.uniform(-12,12),r.uniform(-12,12))
            distance=r.uniform(5,20)
            c=tuple(center[i]+distance*n[i] for i in range(3))
            target=tuple(center[i]+r.uniform(-1,1)*right[i]+r.uniform(-1,1)*up[i] for i in range(3))
            d=tuple(c[i]-target[i] for i in range(3))
            length=math.sqrt(sum(x*x for x in d))
            incoming=tuple(x/length for x in d)
            values=[]
            for t in (0.25,0.35,0.55,0.75):
                p=tuple(c[i]-t*d[i] for i in range(3))
                q=m.virtual_plane_hit(p,incoming,n,center)
                uv=m.virtual_uv(q,center,right,up,4.0)
                values.append(uv)
            for u,v in values[1:]:
                self.assertAlmostEqual(u,values[0][0],places=11)
                self.assertAlmostEqual(v,values[0][1],places=11)

    def test_ortho_all_shell_depths_project_to_same_uv(self):
        center=(2.,-3.,5.)
        n=(0.,0.,1.)
        right=(1.,0.,0.)
        up=(0.,1.,0.)
        for depth in (0.,.5,2.,4.,8.):
            p=(center[0]+1.,center[1]-.5,center[2]+depth)
            q=m.virtual_plane_hit(p,n,n,center)
            self.assertEqual(m.virtual_uv(q,center,right,up,4.),(.75,.375))

    def test_bidirectional_ray_parameterization_is_invariant(self):
        for incoming in ((1.,0.,0.),(-1.,0.,0.)):
            q=m.virtual_plane_hit((2.,.4,-.8),incoming,(1.,0.,0.))
            self.assertAlmostEqual(q[0],0.)
            self.assertAlmostEqual(q[1],.4)
            self.assertAlmostEqual(q[2],-.8)

    def test_invalid_rays_rejected(self):
        with self.assertRaises(ValueError):
            m.virtual_plane_hit((0,0,0),(1,0,0),(0,0,1))
        # Reversing line parameterization must not alter the intersection.
        self.assertEqual(
            m.virtual_plane_hit((0,0,2),(0,0,-1),(0,0,1)),
            (0.,0.,0.))
        with self.assertRaises(ValueError):
            m.virtual_plane_hit((math.nan,0,0),(0,0,1),(0,0,1))
        with self.assertRaises(ValueError):
            m.virtual_uv((0,0,0),(0,0,0),(1,0,0),(0,1,0),0.)

if __name__=='__main__':
    unittest.main()
