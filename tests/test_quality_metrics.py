"""Golden image metrics without bpy, Pillow or GPU dependencies."""
import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'quality_metrics.py'
spec=importlib.util.spec_from_file_location('simplify_quality_metrics',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class QualityMetricsTests(unittest.TestCase):
    def test_exact_images(self):
        pix=bytes([40,70,100,255,255,0,0,0])
        result=m.compare_rgba(pix,pix)
        self.assertEqual(result['rgb_mae'],0)
        self.assertEqual(result['silhouette_iou'],1)

    def test_background_pixels_are_ignored_by_composite(self):
        a=bytes([255,0,0,0]);b=bytes([0,255,0,0])
        self.assertEqual(m.compare_rgba(a,b)['rgb_mae'],0)
        self.assertEqual(m.compare_rgba(a,b)['silhouette_iou'],1)

    def test_mismatch_and_silhouette_are_both_counted(self):
        a=bytes([0,0,0,255,0,0,0,0])
        b=bytes([0,0,0,0,0,0,0,255])
        got=m.compare_rgba(a,b)
        self.assertEqual(got['rgb_mae'],255)
        self.assertEqual(got['silhouette_iou'],0)
        self.assertEqual(got['missing_pixels'],1)
        self.assertEqual(got['extra_pixels'],1)

    def test_partial_alpha_white_composite(self):
        a=bytes([0,0,0,128]);b=bytes([0,0,0,0])
        self.assertAlmostEqual(m.compare_rgba(a,b)['rgb_mae'],128)

    def test_one_of_two_foreground_pixels_overlap(self):
        a=bytes([0,0,0,255,0,0,0,255,0,0,0,0])
        b=bytes([0,0,0,255,0,0,0,0,0,0,0,255])
        got=m.compare_rgba(a,b)
        self.assertAlmostEqual(got['silhouette_iou'],1/3)

    def test_color_gain_does_not_hide_silhouette_regression(self):
        baseline={'rgb_mae':2,'silhouette_iou':0.97}
        worse={'rgb_mae':1,'silhouette_iou':0.95}
        self.assertEqual(m.regression_reasons(baseline,worse),['silhouette IoU decreased'])
        self.assertEqual(m.regression_reasons(baseline,{'rgb_mae':3,'silhouette_iou':.98}),['RGB MAE increased'])
        self.assertFalse(m.regression_reasons(baseline,{'rgb_mae':1,'silhouette_iou':.98}))

    def test_own_temporal_transition_subtracted(self):
        ra=bytes([0,0,0,255]);rb=bytes([255,255,255,255])
        self.assertEqual(m.temporal_residual_mae(ra,rb,ra,rb),0)
        self.assertEqual(m.temporal_residual_mae(ra,ra,ra,rb),255)

    def test_midpoint_ignores_invisible_rgb_jumps(self):
        a=bytes([0,0,0,0]);b=bytes([255,37,177,0])
        c=bytes([4,200,30,0])
        mtr=m.midpoint_visible_rgba_mae(a,b,c)
        self.assertEqual(mtr['visible_rgba_mae'],0)
        self.assertEqual(mtr['peak_pixel_rgba_mae'],0)

    def test_midpoint_detects_visible_color_pop(self):
        a=bytes([0,0,0,255]);b=bytes([255,0,0,255])
        got=m.midpoint_visible_rgba_mae(a,b,a)
        self.assertAlmostEqual(got['visible_rgba_mae'],255/4)
        self.assertAlmostEqual(got['peak_pixel_rgba_mae'],255/4)

    def test_midpoint_detects_alpha_pop(self):
        a=bytes([255,0,0,255]);b=bytes([255,0,0,0])
        got=m.midpoint_visible_rgba_mae(a,b,a)
        self.assertAlmostEqual(got['visible_rgba_mae'],510/4)
        self.assertEqual(got['alpha_mae'],255)

    def test_linear_motion_only_has_small_quantization_residual(self):
        a=bytes([0,0,0,255]);b=bytes([128,128,128,255])
        c=bytes([255,255,255,255])
        self.assertLess(m.midpoint_visible_rgba_mae(
            a,b,c)['visible_rgba_mae'],.4)

    def test_temporal_buffers_must_match(self):
        with self.assertRaises(ValueError):
            m.midpoint_visible_rgba_mae(bytes(4),bytes(8),bytes(4))
        with self.assertRaises(ValueError):
            m.midpoint_visible_rgba_mae(bytes(0),bytes(0),bytes(0))

    def test_invalid_images_rejected(self):
        with self.assertRaises(ValueError):m.compare_rgba(b'',b'')
        with self.assertRaises(ValueError):m.compare_rgba(bytes(4),bytes(8))
        with self.assertRaises(ValueError):m.compare_rgba(bytes(3),bytes(3))
        with self.assertRaises(ValueError):m.compare_rgba(bytes(4),bytes(4),alpha_threshold=0)
        with self.assertRaises(ValueError):m.regression_reasons({'rgb_mae':0,'silhouette_iou':1},{'rgb_mae':0,'silhouette_iou':1},iou_tolerance=-1)

if __name__=='__main__':unittest.main()
