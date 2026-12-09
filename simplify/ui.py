"""Conservative Blender-3.5-era UI. No Blender 4.x extension API required."""

import bpy
from bpy.props import EnumProperty, IntProperty


class SIMPLIFY_PG_settings(bpy.types.PropertyGroup):
    tile_resolution: EnumProperty(
        name='Tile Resolution',
        description='Pixels per source-view; six views per object',
        items=[('128', '128 px', 'Fast preview'),
               ('256', '256 px', 'Balanced'),
               ('512', '512 px', 'Higher texture quality')],
        default='256',
    )
    render_samples: IntProperty(
        name='Eevee Samples',
        description='Samples used for each orthographic capture',
        default=32, min=8, max=128,
    )


class SIMPLIFY_PT_main(bpy.types.Panel):
    bl_label = 'Simplify (Prototype)'
    bl_idname = 'SIMPLIFY_PT_main'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Simplify'

    def draw(self, context):
        layout = self.layout
        settings = context.scene.simplify_settings
        column = layout.column(align=True)
        column.label(text='Six-view atlas capture')
        column.prop(settings, 'tile_resolution')
        column.prop(settings, 'render_samples')
        column.separator()
        column.operator('simplify.generate', icon='RENDER_RESULT')
        column.operator('simplify.join', icon='AUTOMERGE_ON')
        column.operator('simplify.restore', icon='LOOP_BACK')
        layout.separator()
        layout.label(text='3 intersecting cards (experimental)', icon='INFO')
        layout.label(text='Single-plane parallax / PBR planned')
