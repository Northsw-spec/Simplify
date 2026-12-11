"""Catch missing/incorrect P0 kernel API plumbing without importing bpy.

A previous EEVEE run failed at runtime because a new keyword was added to
make_volumetric_material instead of make_volumetric_proxy. Python compileall
cannot detect that undefined local; AST wiring tests catch it before the
costly Bforartists binary is downloaded.
"""
import ast
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

def function(path,name):
    tree=ast.parse((ROOT/path).read_text(encoding='utf-8'))
    return next(node for node in tree.body
                if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))
                and node.name==name)

class OrbitKernelWiringTests(unittest.TestCase):
    def test_proxy_has_kernel_not_non_orbit_material(self):
        proxy=function(Path('simplify/volumetric.py'),'make_volumetric_proxy')
        generic=function(Path('simplify/volumetric.py'),'make_volumetric_material')
        orbit=function(Path('simplify/orbit.py'),'make_orbit_material')
        self.assertIn('p0_angular_kernel',[a.arg for a in proxy.args.args])
        self.assertIn('p0_shell_face_policy',[a.arg for a in proxy.args.args])
        self.assertNotIn('p0_angular_kernel',[a.arg for a in generic.args.args])
        self.assertIn('angular_kernel',[a.arg for a in orbit.args.args])
        self.assertIn('shell_face_policy',[a.arg for a in orbit.args.args])

    def test_keyword_is_forwarded_to_orbit_material_only(self):
        proxy=function(Path('simplify/volumetric.py'),'make_volumetric_proxy')
        calls=[node for node in ast.walk(proxy)
               if isinstance(node,ast.Call)
               and isinstance(node.func,ast.Name)
               and node.func.id=='make_orbit_material']
        self.assertEqual(len(calls),1)
        kwargs={kw.arg:kw.value for kw in calls[0].keywords}
        self.assertIn('angular_kernel',kwargs)
        self.assertIsInstance(kwargs['angular_kernel'],ast.Name)
        self.assertEqual(kwargs['angular_kernel'].id,'p0_angular_kernel')
        self.assertIn('shell_face_policy',kwargs)
        self.assertIsInstance(kwargs['shell_face_policy'],ast.Name)
        self.assertEqual(kwargs['shell_face_policy'].id,'p0_shell_face_policy')

if __name__=='__main__':
    unittest.main()
