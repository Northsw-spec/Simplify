"""Verify EEVEE sample budget selection without running Bforartists."""
import importlib.util
import pathlib
import sys
import types
import unittest
from contextlib import contextmanager

ROOT=pathlib.Path(__file__).resolve().parents[1]
# Do not import simplify/__init__.py; it requires Blender.
if 'simplify' not in sys.modules:
    pkg=types.ModuleType('simplify');pkg.__path__=[str(ROOT/'simplify')]
    sys.modules['simplify']=pkg
for name in ('quality','depth_profile_selection'):
    fullname='simplify.'+name
    if fullname not in sys.modules:
        spec=importlib.util.spec_from_file_location(fullname,ROOT/'simplify'/(name+'.py'))
        m=importlib.util.module_from_spec(spec)
        sys.modules[fullname]=m
        spec.loader.exec_module(m)
from simplify.depth_profile_selection import select_depth_profile


def sample():
    return {
        16: {'diag': {'rgb_mae':.833,'silhouette_iou':.50},
             'front':{'rgb_mae':1.019,'silhouette_iou':.57}},
        24: {'diag': {'rgb_mae':.682,'silhouette_iou':.632},
             'front':{'rgb_mae':.977,'silhouette_iou':.609}},
        32: {'diag': {'rgb_mae':.668,'silhouette_iou':.664},
             'front':{'rgb_mae':.851,'silhouette_iou':.674}},
        64: {'diag': {'rgb_mae':.719,'silhouette_iou':.686},
             'front':{'rgb_mae':.831,'silhouette_iou':.712}},
    }


class SelectionTests(unittest.TestCase):
    def test_selects_lowest_cost_passing_both_metrics_in_all_views(self):
        value=select_depth_profile(sample(),.65,.90,3,2)
        self.assertEqual(value['recommended_depth_steps'],32)
        self.assertEqual([x['estimated_texture_nodes'] for x in value['profiles']],[27,35,43,75])
        self.assertEqual([x['feasible'] for x in value['profiles']],[False,False,True,True])

    def test_lower_tolerance_allows_cheaper_profile(self):
        self.assertEqual(select_depth_profile(sample(),.60,1.0)['recommended_depth_steps'],24)

    def test_unachievable_targets_return_none(self):
        self.assertIsNone(select_depth_profile(sample(),.90,.1)['recommended_depth_steps'])

    def test_all_views_required_even_if_one_good(self):
        sparse=sample();del sparse[24]['front']
        with self.assertRaisesRegex(ValueError,'Missing or extra'):
            select_depth_profile(sparse,.65,.9)

    def test_missing_metric_rejected(self):
        bad=sample();del bad[32]['front']['rgb_mae']
        with self.assertRaisesRegex(ValueError,'Missing quality metric'):
            select_depth_profile(bad,.65,.9)

    def test_nan_rejected(self):
        bad=sample();bad[32]['front']['rgb_mae']=float('nan')
        with self.assertRaisesRegex(ValueError,'Nonfinite'):
            select_depth_profile(bad,.65,.9)

    def test_invalid_budget_rejected(self):
        bad=sample();bad[2]=bad.pop(16)
        with self.assertRaisesRegex(ValueError,'Custom depth steps'):
            select_depth_profile(bad,.65,.9)

    def test_invalid_quality_target_rejected(self):
        for iou,rgb in [(-.1,1),(1.1,1),(.5,256),(.5,float('nan'))]:
            with self.assertRaises(ValueError):
                select_depth_profile(sample(),iou,rgb)

    def test_shader_cost_not_claimed_to_be_gpu_benchmark(self):
        info=select_depth_profile(sample(),.65,.9)
        self.assertIn('not actual GPU',info['cost_metric'])


if __name__=='__main__':unittest.main()
