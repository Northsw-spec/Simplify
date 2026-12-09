"""Pure numerical depth-layer packing tests, no bpy dependency."""
import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'depth_layers.py'
spec=importlib.util.spec_from_file_location('simplify_depth_layers_test',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class DepthLayerTests(unittest.TestCase):
    def test_existing_one_layer_rgba_exactly_preserved(self):
        self.assertEqual(m.pack_depth_layers(.375),(.375,.375,.375,1.))
        self.assertEqual(m.unpack_depth_layers(m.pack_depth_layers(.375),1),(.375,None))
        self.assertEqual(m.pack_depth_layers(None),(0.,0.,0.,0.))

    def test_two_layers_share_one_rgba_texel(self):
        rgba=m.pack_depth_layers(.125,.875,layers=2)
        self.assertEqual(rgba,(.125,.875,1.,1.))
        self.assertEqual(m.unpack_depth_layers(rgba),(.125,.875))

    def test_single_surface_has_no_spurious_second(self):
        rgba=m.pack_depth_layers(.125,layers=2)
        self.assertEqual(rgba,(.125,0.,0.,1.))
        self.assertEqual(m.unpack_depth_layers(rgba),(.125,None))

    def test_empty_texel(self):
        self.assertEqual(m.unpack_depth_layers(m.pack_depth_layers(None,layers=2)),(None,None))

    def test_bad_values_are_rejected(self):
        cases=[(-1,None,2),(1.1,None,2),(.4,.1,2),(.5,.5,2),
               (.7,1.1,2),(None,.2,2),(.2,.8,1),
               (.2,None,3),(.2,None,True)]
        for first,second,layers in cases:
            with self.subTest(first=first,second=second,layers=layers):
                with self.assertRaises(ValueError):
                    m.pack_depth_layers(first,second,layers=layers)

    def test_unpacked_depth_must_be_ordered(self):
        for rgba in [(0.,1.,1.,0.),(.8,.2,1.,1.)]:
            with self.assertRaises(ValueError):
                m.unpack_depth_layers(rgba)


if __name__=='__main__':unittest.main()
