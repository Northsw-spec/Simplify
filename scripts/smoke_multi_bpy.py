"""Bforartists runtime integration: shared atlas, two-source join and restore.

Run from repository root with:
  bforartists -b --factory-startup --python-exit-code 1 --python scripts/smoke_multi_bpy.py
"""
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import simplify

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
sources = []
for index in range(2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(index * 2.7, 0, 0))
    obj = bpy.context.object
    obj.name = "SimplifyMultiSource%d" % index
    sources.append(obj)
bpy.ops.object.select_all(action='DESELECT')
for source in sources:
    source.select_set(True)
bpy.context.view_layer.objects.active = sources[0]

simplify.register()
try:
    settings = bpy.context.scene.simplify_settings
    settings.geometry_mode = 'TRIPLANAR'
    settings.tile_resolution = '128'
    settings.render_samples = 8
    assert bpy.ops.simplify.generate() == {'FINISHED'}
    proxies = [obj for obj in bpy.context.selected_objects if obj.get('simplify_kind')]
    assert len(proxies) == 2
    assert all(src.hide_render for src in sources)
    assert proxies[0].active_material == proxies[1].active_material
    bpy.context.view_layer.objects.active = proxies[0]
    assert bpy.ops.simplify.join() == {'FINISHED'}
    joined = bpy.context.view_layer.objects.active
    assert len(joined.data.polygons) == 6
    assert bpy.ops.simplify.restore() == {'FINISHED'}
    assert all(not src.hide_render for src in sources)
    assert not any(obj.get('simplify_kind') for obj in bpy.data.objects)
    assert not any(img.get('simplify_owned_atlas') for img in bpy.data.images)
    assert not any(mesh.name.startswith('Simplify Cards') and mesh.users == 0
                   for mesh in bpy.data.meshes)
    print('SIMPLIFY_MULTI_JOIN_RESTORE_OK')
finally:
    simplify.unregister()
