# SPDX-License-Identifier: GPL-3.0-or-later
"""Simplify - experimental six-view impostor cards for Bforartists 3.5.1.

Install this entire 'simplify' directory as a traditional Blender add-on.
"""

bl_info = {
    'name': 'Simplify: Impostor Cards (Experimental)',
    'author': 'Simplify contributors',
    'version': (0, 3, 14),
    'blender': (3, 5, 0),
    'location': '3D View > Sidebar (N) > Simplify',
    'description': 'Generate six-view impostors with crossed-card and experimental volumetric modes',
    'category': 'Object',
}

import bpy
from bpy.props import PointerProperty

from .operators import SIMPLIFY_OT_generate, SIMPLIFY_OT_join, SIMPLIFY_OT_restore
from .ui import SIMPLIFY_PG_settings, SIMPLIFY_PT_main
from . import view_tracking

CLASSES = (
    SIMPLIFY_PG_settings,
    SIMPLIFY_OT_generate,
    SIMPLIFY_OT_join,
    SIMPLIFY_OT_restore,
    SIMPLIFY_PT_main,
)


def register():
    if bpy.app.version[:2] < (3, 5):
        raise RuntimeError('Simplify requires Bforartists/Blender 3.5 or later')
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.simplify_settings = PointerProperty(type=SIMPLIFY_PG_settings)
    view_tracking.register()


def unregister():
    view_tracking.unregister()
    if hasattr(bpy.types.Scene, 'simplify_settings'):
        del bpy.types.Scene.simplify_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == '__main__':
    register()
