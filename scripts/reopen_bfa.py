"""Reopen saved .blend without Simplify; verify packed color/depth textures."""
import os
from pathlib import Path
import bpy
scene=bpy.context.scene
proxies=[o for o in bpy.data.objects if o.get('simplify_kind')]
assert len(proxies)==1
assert 'simplify' not in bpy.context.preferences.addons
image_nodes=[n for n in proxies[0].active_material.node_tree.nodes
             if n.type=='TEX_IMAGE']
assert image_nodes
assert all(n.image is not None and n.image.packed_file is not None
           for n in image_nodes)
method=proxies[0].get('simplify_projection_method')
if method=='DEPTH_MARCH':
    assert len({n.image.name for n in image_nodes})==2
    assert len(image_nodes)>=2
else:
    assert len(image_nodes)==1
assert scene.camera is not None
path=Path(os.environ.get('SIMPLIFY_REOPEN_OUTPUT',
                         str(Path(bpy.data.filepath).parent/'reopened.png')))
path.parent.mkdir(parents=True,exist_ok=True)
scene.render.filepath=str(path)
bpy.ops.render.render(write_still=True)
assert path.exists()
print('SIMPLIFY_REOPEN_RENDER_OK',method,len(image_nodes),path)
