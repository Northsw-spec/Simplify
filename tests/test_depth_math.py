"""Pure-Python tests for conservative six-view depth classification."""
import importlib.util
from pathlib import Path
import unittest

path=Path(__file__).resolve().parents[1]/'simplify'/'depth_math.py'
spec=importlib.util.spec_from_file_location('simplify_depth_math_test',path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class DepthContractTests(unittest.TestCase):
    def tiles(self):
        return [[0.0,0.0,0.0,1.0]*16 for _ in range(6)]
    def test_six_opaque_faces_use_fast_shader(self):
        self.assertTrue(module.can_use_box_projection(self.tiles()))
    def test_depth_inside_volume_uses_march(self):
        data=self.tiles();data[0][0]=.25
        self.assertFalse(module.can_use_box_projection(data))
    def test_face_with_hole_uses_march(self):
        data=self.tiles();data[4][3]=0.0
        self.assertFalse(module.can_use_box_projection(data))
    def test_malformed_depth_data_rejected(self):
        with self.assertRaises(ValueError):
            module.can_use_box_projection([[]]*6)
        with self.assertRaises(ValueError):
            module.can_use_box_projection(self.tiles()[:5])

if __name__=='__main__':
    unittest.main()
