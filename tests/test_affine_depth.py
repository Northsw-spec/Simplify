"""Check the affine source-space depth projection against independent face bases.

The shader can factor UV and normalized depth as origin + t * slope.
This test deliberately compares the factored shader coefficients against
the independently defined six-direction basis in projection.py.
"""
import importlib.util
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'simplify'


def load(name):
    spec = importlib.util.spec_from_file_location('affine_test_' + name,
                                                  ROOT / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


projection = load('projection')
layout = load('layout')


def shader_uv_coefficients(face, point, direction):
    """Pure-Python mirror of the factored axis/side shader coefficients."""
    axis = 'XYZ'.index(face[-1])
    sign = 1 if face.startswith('POS_') else -1
    cx, cy, cz = (int(axis == i) for i in range(3))
    x_weight = cy + cz * sign
    z_weight = -cx * sign
    y_weight = cx + cz
    vz_weight = -cy * sign
    x, y, z = point
    dx, dy, dz = direction
    return ((.5 + x_weight * x + z_weight * z,
             .5 + y_weight * y + vz_weight * z),
            (x_weight * dx + z_weight * dz,
             y_weight * dy + vz_weight * dz))


class AffineDepthTests(unittest.TestCase):
    def test_six_faces_against_independent_orthographic_basis(self):
        random_source = random.Random(603)
        for face in projection.FACES:
            for _ in range(1500):
                p = tuple(random_source.uniform(-.6,.6) for _ in range(3))
                d = tuple(random_source.uniform(-1.5,1.5) for _ in range(3))
                t = random_source.uniform(-4,4)
                base, slope = shader_uv_coefficients(face,p,d)
                factor = tuple(base[i]+t*slope[i] for i in range(2))
                hit = tuple(p[i]+t*d[i] for i in range(3))
                reference = projection.face_uv(face,hit)
                for got,expected in zip(factor,reference):
                    self.assertAlmostEqual(got,expected,places=11, msg=face)

    def test_affine_atlas_mapping_equals_original_tile_mapping(self):
        rng = random.Random(607)
        for count,res in ((6,128),(12,256),(48,512)):
            cols,rows = layout.atlas_grid(count,res)
            inset=.5/res
            width=1.0-2*inset
            for _ in range(700):
                face=rng.choice(projection.FACES)
                i=rng.randrange(count)
                p=tuple(rng.uniform(-.4,.4) for _ in range(3))
                d=tuple(rng.uniform(-.1,.1) for _ in range(3))
                t=rng.uniform(-.7,.7)
                base,slope=shader_uv_coefficients(face,p,d)
                uv=tuple(base[k]+t*slope[k] for k in range(2))
                if any(c<0 or c>1 for c in uv):
                    continue
                col,row = i%cols,i//cols
                orig=((col+inset+width*base[0])/cols,
                      (row+inset+width*base[1])/rows)
                deriv=(width*slope[0]/cols,width*slope[1]/rows)
                affine=tuple(orig[k]+t*deriv[k] for k in range(2))
                expected=layout.atlas_uv(*uv,i,count,res)
                for got,want in zip(affine,expected):
                    self.assertAlmostEqual(got,want,places=11)

    def test_normalized_depth_affine(self):
        rng=random.Random(619)
        for face in projection.FACES:
            axis='XYZ'.index(face[-1])
            sign=1 if face.startswith('POS_') else -1
            for _ in range(500):
                p=tuple(rng.uniform(-.6,.6) for _ in range(3))
                d=tuple(rng.uniform(-1.5,1.5) for _ in range(3))
                t=rng.uniform(-3,3)
                affine=(.5-sign*p[axis])+t*(-sign*d[axis])
                direct=.5-sign*(p[axis]+t*d[axis])
                self.assertAlmostEqual(affine,direct,places=11)


if __name__ == '__main__':
    unittest.main()
