"""XYZ atlas padding must preserve B position, not depth's second-hit flag."""
from array import array
import importlib.util
from pathlib import Path
import unittest

path=Path(__file__).resolve().parents[1]/'simplify'/'edge_padding.py'
spec=importlib.util.spec_from_file_location('simplify_edge_padding',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class XYZPaddingTests(unittest.TestCase):
    def make_tile(self):
        pix=array('f',[0.]*(16*16*4))
        i=4*(8*16+8)
        pix[i:i+4]=array('f',[.21,.31,.89,1.])
        return pix

    def test_xyz_extrapolates_all_three_coordinates_not_alpha(self):
        tile=m.pad_transparent_channels(self.make_tile(),16,data=True,position=True)
        for y,x in ((8,7),(8,9),(7,8),(9,8)):
            i=4*(y*16+x)
            self.assertAlmostEqual(tile[i],.21,places=5)
            self.assertAlmostEqual(tile[i+1],.31,places=5)
            self.assertAlmostEqual(tile[i+2],.89,places=5)
            self.assertEqual(tile[i+3],0.)

    def test_depth_flag_must_not_extrapolate(self):
        tile=m.pad_transparent_channels(self.make_tile(),16,data=True,position=False)
        i=4*(8*16+9)
        self.assertAlmostEqual(tile[i],.21,places=5)
        self.assertAlmostEqual(tile[i+1],.31,places=5)
        self.assertEqual(tile[i+2],0.)
        self.assertEqual(tile[i+3],0.)

    def test_source_data_is_not_changed(self):
        tile=self.make_tile()
        orig=array('f',tile)
        m.pad_transparent_channels(tile,16,data=True,position=True)
        self.assertEqual(tile,orig)

if __name__=='__main__':
    unittest.main()
