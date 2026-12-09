"""Run in Bforartists 3.5.1 / Blender 3.5.1, with write access to temp.

bforartists -b --python-exit-code 1 --python scripts/smoke_bpy.py

This intentionally tests BOTH geometry modes and restores original data.
Visual correctness (rendering, camera orbit, opacity, depth) needs separate
image checks; PASS here alone does not establish F-005 or PBR fidelity.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import simplify

# The user-provided Bforartists-3.5.1.AppImage embeds Blender 3.6.0 Alpha.
# Both 3.5 and 3.6 contain the legacy Eevee/node APIs used in this prototype.
if bpy.app.version[:2] not in {(3, 5), (3, 6)}:
    raise RuntimeError('Expected Blender/Bforartists 3.5-3.6 API; got %s' % (bpy.app.version,))

simplify.register()
try:
    bpy.ops.mesh.primitive_cube_add()
    cube = bpy.context.object
    cube.name = 'SimplifySmokeCube'
    camera_data = bpy.data.cameras.new('SimplifySmokeCamera')
    camera = bpy.data.objects.new('SimplifySmokeCamera', camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = (4, -5, 3)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = camera
    settings = bpy.context.scene.simplify_settings
    settings.tile_resolution = '128'
    settings.render_samples = 8
    for mode, expected_polygons in (('TRIPLANAR', 3), ('SINGLE', 1)):
        settings.geometry_mode = mode
        bpy.ops.object.select_all(action='DESELECT')
        cube.hide_set(False)
        cube.select_set(True)
        bpy.context.view_layer.objects.active = cube
        result = bpy.ops.simplify.generate()
        assert result == {'FINISHED'}, '%s generation returned %r' % (mode, result)
        proxy = bpy.context.object
        assert proxy.get('simplify_kind')
        assert len(proxy.data.polygons) == expected_polygons
        assert cube.hide_render
        if mode == 'SINGLE':
            assert proxy.get('simplify_projection_method') == 'RAYBOX'
        assert len([n for n in proxy.active_material.node_tree.nodes
                    if n.type == 'TEX_IMAGE']) == 1
        image_node = next(n for n in proxy.active_material.node_tree.nodes
                          if n.type == 'TEX_IMAGE')
        assert image_node.image.packed_file is not None
        if mode == 'SINGLE':
            assert proxy.get('simplify_anchor') in bpy.data.objects
            assert len(proxy.constraints) == 1
        # Rename source while it is hidden: UUID restoration must still work.
        cube.name = 'RenamedAfterBake_' + mode
        saved_proxy_name = proxy.name
        assert bpy.ops.simplify.restore() == {'FINISHED'}
        assert not cube.hide_render
        assert saved_proxy_name not in bpy.data.objects
        assert not any(obj.get('simplify_owned_anchor') for obj in bpy.data.objects)
        assert not any(img.get('simplify_owned_atlas') for img in bpy.data.images)
    print('SIMPLIFY_SMOKE_OK')
finally:
    simplify.unregister()
