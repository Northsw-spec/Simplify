"""Run in Bforartists 3.5.1 or Blender 3.5.1: bforartists -b --python scripts/smoke_bpy.py"""

import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import simplify

if bpy.app.version[:2] != (3, 5):
    raise RuntimeError('Expected Blender/Bforartists 3.5.x; got %s' % (bpy.app.version,))

simplify.register()
try:
    bpy.ops.mesh.primitive_cube_add()
    cube = bpy.context.object
    cube.name = 'SimplifySmokeCube'
    bpy.context.scene.simplify_settings.tile_resolution = '128'
    bpy.context.scene.simplify_settings.render_samples = 8
    result = bpy.ops.simplify.generate()
    if result != {'FINISHED'}:
        raise AssertionError('generate returned ' + repr(result))
    proxy = bpy.context.object
    assert proxy.get('simplify_kind') == 'TRIPLANAR_PROTOTYPE'
    assert len(proxy.data.polygons) == 3
    assert len(proxy.data.uv_layers) == 2
    assert cube.hide_render
    image_nodes = [n for n in proxy.active_material.node_tree.nodes
                   if n.type == 'TEX_IMAGE']
    assert len(image_nodes) == 1
    assert image_nodes[0].image.packed_file is not None
    assert bpy.ops.simplify.restore() == {'FINISHED'}
    assert not cube.hide_render
    print('SIMPLIFY_SMOKE_OK')
finally:
    simplify.unregister()
