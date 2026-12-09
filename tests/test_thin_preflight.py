"""Pure Python thin-feature source-view diagnostics."""
from array import array
import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'thin_preflight.py'
spec=importlib.util.spec_from_file_location('simplify_thin_preflight',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def tile(n=16,occupied=()):
    rgba=array('f',[0])*(n*n*4)
    for x,y in occupied:
        offset=4*(y*n+x)
        rgba[offset:offset+4]=array('f',[.2,.7,1.,1.])
    return rgba


class ThinPreflightTests(unittest.TestCase):
    def test_solid_area_no_false_warning(self):
        block=tile(16,[(x,y) for y in range(3,13) for x in range(3,13)])
        r=m.analyze_depth_tile(block,16)
        self.assertEqual((r['occupied'],r['thin'],r['thin_ratio']),(100,0,0))

    def test_vertical_one_pixel_line_detected(self):
        shape=tile(16,[(6,y) for y in range(16)])
        r=m.analyze_depth_tile(shape,16)
        self.assertEqual(r['thin_ratio'],1.)
        self.assertEqual(r['horizontal_narrow'],16)
        self.assertEqual(r['vertical_narrow'],0)

    def test_horizontal_two_pixel_line_detected(self):
        shape=tile(16,[(x,y) for x in range(1,15) for y in (5,6)])
        self.assertEqual(m.analyze_depth_tile(shape,16)['thin_ratio'],1.)

    def test_thick_nonrectangular_shape_edge_only(self):
        coords=[(x,y) for y in range(16) for x in range(16) if (x-7.5)**2+(y-7.5)**2<=30]
        r=m.analyze_depth_tile(tile(16,coords),16)
        self.assertLess(r['thin_ratio'],.25)

    def test_empty_tile_no_risk(self):
        empty=tile()
        self.assertEqual(m.analyze_depth_tile(empty,16)['occupied'],0)
        self.assertFalse(m.analyze_source_depths([empty]*6,16)['risk'])

    def test_only_suspect_faces_flagged(self):
        slim=tile(16,[(6,y) for y in range(16)]+[(10,y) for y in range(16)])
        cube=tile(16,[(x,y) for y in range(3,13) for x in range(3,13)])
        result=m.analyze_source_depths([cube,slim,cube,cube,cube,cube],16)
        self.assertEqual(result['suspect_faces'],[1])
        self.assertEqual(result['max_suspect_thin_ratio'],1.)

    def test_low_occupancy_does_not_trigger_without_enough_evidence(self):
        tiny=tile(16,[(1,1)])
        self.assertFalse(m.analyze_source_depths([tiny]*6,16)['risk'])
        self.assertTrue(m.analyze_source_depths([tiny]*6,16,min_occupied=1)['risk'])

    def test_alpha_mask_only(self):
        shape=tile(16,[(6,y) for y in range(16)])
        shape[3]=0.5  # <=.5 is empty
        # All RGB/B flags untouched; a second surface does not create occupancy
        shape[4*3]=1
        self.assertEqual(m.analyze_depth_tile(shape,16)['occupied'],16)

    def test_source_data_not_modified(self):
        rgba=tile(16,[(6,y) for y in range(16)])
        before=rgba[:]
        m.analyze_depth_tile(rgba,16)
        self.assertEqual(rgba,before)

    def test_corrupt_inputs_rejected(self):
        with self.assertRaises(ValueError): m.analyze_depth_tile(tile(),32)
        with self.assertRaises(ValueError): m.analyze_depth_tile(tile(),16,max_run=0)
        with self.assertRaises(ValueError): m.analyze_depth_tile(tile(),True)
        with self.assertRaises(ValueError): m.analyze_source_depths([tile()]*5,16)
        with self.assertRaises(ValueError): m.analyze_source_depths([tile()]*6,16,ratio_threshold=float('nan'))
        corrupt=tile();corrupt[3]=float('inf')
        with self.assertRaises(ValueError):m.analyze_depth_tile(corrupt,16)


if __name__=='__main__':unittest.main()
