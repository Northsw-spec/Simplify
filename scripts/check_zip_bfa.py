"""Manual install/enable/disable check for package.py ZIP in target AppImage."""
from pathlib import Path
import bpy
archive=Path(__file__).resolve().parents[1]/'Simplify_Bforartists_3.5.1.zip'
assert archive.exists()
assert bpy.ops.preferences.addon_install(filepath=str(archive),overwrite=True)=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='simplify')=={'FINISHED'}
import simplify
assert simplify.bl_info['version']==(0,3,13)
assert hasattr(bpy.context.scene.simplify_settings,'depth_steps')
assert hasattr(bpy.context.scene.simplify_settings,'depth_refine_steps')
assert hasattr(bpy.context.scene.simplify_settings,'multiview_steps')
assert hasattr(bpy.context.scene.simplify_settings,'capture_secondary_depth')
assert hasattr(bpy.context.scene.simplify_settings,'use_layered_visibility')
assert hasattr(bpy.context.scene.simplify_settings,'warn_thin_features')
assert hasattr(bpy.context.scene.simplify_settings,'abort_on_thin_risk')
print('SIMPLIFY_ZIP_INSTALL_V0313_OK',bpy.app.version_string)
assert bpy.ops.preferences.addon_disable(module='simplify')=={'FINISHED'}
assert 'simplify' not in bpy.context.preferences.addons
print('SIMPLIFY_ZIP_DISABLE_V0313_OK')
