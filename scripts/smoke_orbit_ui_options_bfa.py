"""Real Bforartists 3.5.1 P0 A/B selector UI property smoke.

Check that the optional color C2 and shell-face hypotheses can be selected
from the actual registered addon settings without changing legacy defaults.
This is NOT a free-viewport P0 orbit acceptance.
"""
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import simplify

bpy.ops.wm.read_factory_settings(use_empty=True)
simplify.register()
try:
    settings=bpy.context.scene.simplify_settings
    assert settings.geometry_mode=='SINGLE'
    assert settings.p0_angular_kernel=='C1'
    assert settings.p0_shell_face_policy=='LEGACY_SWITCH'
    settings.geometry_mode='ORBIT_ENVELOPE'
    settings.p0_angular_kernel='BSPLINE_AZ'
    settings.p0_shell_face_policy='BACKFACE_ONLY'
    assert settings.p0_angular_kernel=='BSPLINE_AZ'
    assert settings.p0_shell_face_policy=='BACKFACE_ONLY'
    settings.p0_shell_face_policy='SOFT_SWITCH'
    assert settings.p0_shell_face_policy=='SOFT_SWITCH'
    settings.geometry_mode='ORBIT_XYZ_ENVELOPE'
    # The operator explicitly passes C1 for XYZ regardless of the stored
    # option. Switching back to color P0 must preserve the user's A/B choice.
    assert settings.p0_angular_kernel=='BSPLINE_AZ'
    print('P0_OPTIONAL_EEVEE_UI_SELECTOR_PASS',{
        'user_selectable_c2_azimuth':True,
        'user_selectable_static_backface':True,
        'user_selectable_soft_shell_alpha':True,
        'defaults_unchanged':True,
        'full_360_viewport_p0_verified':False},flush=True)
finally:
    simplify.unregister()
