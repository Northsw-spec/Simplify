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
        self.assertIn('capture_camera_clip_start',[a.arg for a in orbit.args.args])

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
        self.assertIn('capture_camera_clip_start',kwargs)
        clip=kwargs['capture_camera_clip_start']
        self.assertIsInstance(clip,ast.Attribute)
        self.assertEqual(clip.attr,'clip_start')
        self.assertIsInstance(clip.value,ast.Attribute)
        self.assertEqual(clip.value.attr,'data')

    def test_ui_exposes_both_opt_in_p0_hypotheses(self):
        tree=ast.parse((ROOT/'simplify/ui.py').read_text(encoding='utf-8'))
        settings=next(c for c in tree.body if isinstance(c,ast.ClassDef)
                      and c.name=='SIMPLIFY_PG_settings')
        properties={n.target.id for n in settings.body
                    if isinstance(n,ast.AnnAssign)
                    and isinstance(n.target,ast.Name)}
        self.assertTrue({'p0_angular_kernel','p0_shell_face_policy'}<=properties)

    def test_operator_forwards_opt_in_values_to_proxy_constructor(self):
        tree=ast.parse((ROOT/'simplify/operators.py').read_text(encoding='utf-8'))
        calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call)
               and isinstance(node.func,ast.Name)
               and node.func.id=='make_volumetric_proxy']
        self.assertEqual(len(calls),1)
        keywords={k.arg:k.value for k in calls[0].keywords}
        self.assertIn('p0_angular_kernel',keywords)
        self.assertIn('p0_shell_face_policy',keywords)
        # Both selectors are explicitly conditioned: do not accidentally
        # pass C2 into unsupported XYZ or legacy non-orbit geometries.
        self.assertIsInstance(keywords['p0_angular_kernel'],ast.IfExp)
        self.assertIsInstance(keywords['p0_shell_face_policy'],ast.IfExp)

if __name__=='__main__':
    unittest.main()
