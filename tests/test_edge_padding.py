"""Deterministic CPU atlas border extrapolation; no bpy needed."""

from array import array
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('simplify_edge_padding',
    Path(__file__).resolve().parents[1] / 'simplify' / 'edge_padding.py')
edge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(edge)


class EdgePaddingTests(unittest.TestCase):
    @staticmethod
    def tile(n=8):
        return array('f', [0]) * (n * n * 4)

    def test_only_transparent_neighbors_receive_color(self):
        src = self.tile()
        i = 4*(3*8+3)
        src[i:i+4] = array('f', (.7, .2, .4, 1))
        result = edge.pad_transparent_channels(src,8)
        self.assertAlmostEqual(result[4*(3*8+4)], .7, places=6)
        self.assertAlmostEqual(result[4*(3*8+4)+1], .2, places=6)
        self.assertEqual(result[4*(3*8+4)+3], 0)
        self.assertEqual(result[4*(3*8+5)],0)  # No two-pixel color dilation
        self.assertEqual(src[4*(3*8+4)],0)  # Source is never mutated

    def test_preserves_partial_alpha_and_existing_rgba(self):
        src = self.tile()
        i=4*(3*8+3)
        src[i:i+4]=array('f',(.12,.34,.56,.27))
        result=edge.pad_transparent_channels(src,8)
        self.assertEqual(result[i:i+4],src[i:i+4])
        self.assertEqual(result[4*(3*8+4)+3],0)

    def test_depth_keeps_second_hit_flag_empty(self):
        src=self.tile()
        i=4*(3*8+3)
        src[i:i+4]=array('f',(.31,.77,1.0,1.0))
        result=edge.pad_transparent_channels(src,8,data=True)
        j=4*(3*8+4)
        self.assertAlmostEqual(result[j],.31,places=6)
        self.assertAlmostEqual(result[j+1],.77,places=6)
        self.assertEqual(result[j+2],0)  # Do not fake 2nd surface!
        self.assertEqual(result[j+3],0)  # Do not fake any occupancy!
        self.assertEqual(result[i:i+4],src[i:i+4])

    def test_separate_clusters_not_padded_across_holes(self):
        src=self.tile()
        left=4*(4*8+1);right=4*(4*8+6)
        src[left:left+4]=array('f',(.25,.25,.25,1.0))
        src[right:right+4]=array('f',(.75,.75,.75,1.0))
        result=edge.pad_transparent_channels(src,8)
        self.assertEqual(result[4*(4*8+3)],0)
        self.assertEqual(result[4*(4*8+4)],0)

    def test_zero_radius_exact_copy(self):
        src=self.tile()
        src[7:12]=array('f',[.1,.2,.3,.4,.5])
        result=edge.pad_transparent_channels(src,8,radius=0)
        self.assertEqual(src,result)
        self.assertIsNot(src,result)

    def test_invalid_args_rejected(self):
        src=self.tile()
        for r in (-1,3,True,1.5,'1'):
            with self.assertRaises(ValueError):
                edge.pad_transparent_channels(src,8,radius=r)
        with self.assertRaises(ValueError):
            edge.pad_transparent_channels(src,7)


if __name__ == '__main__':
    unittest.main()
