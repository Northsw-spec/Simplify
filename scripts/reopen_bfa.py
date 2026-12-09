"""Reopen a single_saved.blend test fixture with Simplify disabled.

Example:
  bforartists -b /tmp/simplify_visual/single_saved.blend \
    --factory-startup --python-exit-code 1 --python scripts/reopen_bfa.py

Set SIMPLIFY_REOPEN_OUTPUT to override reopened.png output location.
"""
import os
from pathlib import Path
import bpy

scene = bpy.context.scene
proxies = [obj for obj in bpy.data.objects if obj.get('simplify_kind')]
assert len(proxies) == 1
assert 'simplify' not in bpy.context.preferences.addons
image_nodes = [node for node in proxies[0].active_material.node_tree.nodes
               if node.type == 'TEX_IMAGE']
assert len(image_nodes) == 1
assert image_nodes[0].image.packed_file is not None
assert scene.camera is not None
output = Path(os.environ.get('SIMPLIFY_REOPEN_OUTPUT',
             str(Path(bpy.data.filepath).parent / 'reopened.png')))
output.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(output)
bpy.ops.render.render(write_still=True)
assert output.exists()
print('SIMPLIFY_REOPEN_RENDER_OK', output)
