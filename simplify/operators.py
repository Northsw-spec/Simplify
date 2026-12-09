"""User actions, undo safety and reversible source/proxy lifecycle."""

import json
import traceback

import bpy

from .atlas import make_atlas
from .capture import capture_sources
from .geometry import make_material, make_proxy

MAX_SOURCES = 8


def _get_sources(proxy):
    if 'simplify_sources_json' in proxy:
        try:
            return list(json.loads(proxy['simplify_sources_json']))
        except (ValueError, TypeError):
            return []
    source = proxy.get('simplify_source')
    return [source] if source else []


def _restore_source(source):
    source.hide_render = bool(source.get('simplify_prior_hide_render', False))
    source.hide_set(bool(source.get('simplify_prior_hide_viewport', False)))
    for key in ('simplify_prior_hide_render', 'simplify_prior_hide_viewport',
                'simplify_proxy'):
        if key in source:
            del source[key]


class SIMPLIFY_OT_generate(bpy.types.Operator):
    """Capture selected meshes from six sides and build atlas-backed cards"""

    bl_idname = 'simplify.generate'
    bl_label = 'Generate Impostors'
    bl_description = 'Six-view Eevee render; three physical cards; shared atlas'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and any(
            obj.type == 'MESH' and not obj.get('simplify_kind')
            for obj in context.selected_objects)

    def execute(self, context):
        sources = [obj for obj in context.selected_objects
                   if obj.type == 'MESH' and not obj.get('simplify_kind')]
        if not sources or len(sources) > MAX_SOURCES:
            self.report({'ERROR'}, "Select between 1 and %d mesh objects" % MAX_SOURCES)
            return {'CANCELLED'}
        if any('simplify_proxy' in obj for obj in sources):
            self.report({'ERROR'}, 'One or more selected objects already has an impostor')
            return {'CANCELLED'}
        if any(obj.hide_render for obj in sources):
            self.report({'ERROR'}, 'Unhide source objects for rendering before generating')
            return {'CANCELLED'}
        settings = context.scene.simplify_settings
        resolution = int(settings.tile_resolution)
        image = None
        material = None
        proxies = []
        try:
            tiles, frames = capture_sources(context, sources, resolution,
                                            settings.render_samples)
            image = make_atlas(tiles, resolution)
            material = make_material(image)
            for index, source in enumerate(sources):
                proxies.append(make_proxy(source, frames[index], material,
                                          index, len(sources), resolution))
            for source, proxy in zip(sources, proxies):
                source['simplify_prior_hide_render'] = bool(source.hide_render)
                source['simplify_prior_hide_viewport'] = bool(source.hide_get())
                source['simplify_proxy'] = proxy.name
                source.hide_render = True
                source.hide_set(True)
                source.select_set(False)
            for proxy in proxies:
                proxy.select_set(True)
            context.view_layer.objects.active = proxies[0]
            self.report({'INFO'}, 'Generated %d proxies / %d atlas tiles' %
                        (len(proxies), len(tiles)))
            return {'FINISHED'}
        except Exception as exc:
            print('Simplify capture failed:', traceback.format_exc())
            for proxy in proxies:
                if proxy.name in bpy.data.objects:
                    bpy.data.objects.remove(proxy, do_unlink=True)
            if material is not None and material.name in bpy.data.materials:
                bpy.data.materials.remove(material)
            if image is not None and image.name in bpy.data.images:
                bpy.data.images.remove(image)
            for source in sources:
                if 'simplify_prior_hide_render' in source:
                    _restore_source(source)
            self.report({'ERROR'}, 'Simplify failed: %s' % str(exc)[:180])
            return {'CANCELLED'}


class SIMPLIFY_OT_restore(bpy.types.Operator):
    """Restore original mesh visibility and remove selected impostors"""

    bl_idname = 'simplify.restore'
    bl_label = 'Restore Original Meshes'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and any(
            bool(obj.get('simplify_kind')) for obj in context.selected_objects)

    def execute(self, context):
        proxies = [obj for obj in context.selected_objects if obj.get('simplify_kind')]
        restored = []
        for proxy in proxies:
            for name in _get_sources(proxy):
                source = bpy.data.objects.get(name)
                if source is not None:
                    _restore_source(source)
                    restored.append(source)
            bpy.data.objects.remove(proxy, do_unlink=True)
        for obj in restored:
            obj.select_set(True)
        if restored:
            context.view_layer.objects.active = restored[0]
        self.report({'INFO'}, 'Restored %d source objects' % len(restored))
        return {'FINISHED'}


class SIMPLIFY_OT_join(bpy.types.Operator):
    """Combine selected same-atlas impostors into one mesh"""

    bl_idname = 'simplify.join'
    bl_label = 'Join Impostors'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and len([
            o for o in context.selected_objects if o.get('simplify_kind')]) >= 2

    def execute(self, context):
        proxies = list(context.selected_objects)
        if len(proxies) < 2 or any(not obj.get('simplify_kind') for obj in proxies):
            self.report({'ERROR'}, 'Select only Simplify impostors to join')
            return {'CANCELLED'}
        if any(len(obj.data.materials) != 1 for obj in proxies):
            self.report({'ERROR'}, 'All proxies must use a single material')
            return {'CANCELLED'}
        material = proxies[0].data.materials[0]
        if any(obj.data.materials[0] != material for obj in proxies):
            self.report({'ERROR'}, 'Join requires a shared atlas from the same batch')
            return {'CANCELLED'}
        sources = []
        for proxy in proxies:
            sources.extend(_get_sources(proxy))
        context.view_layer.objects.active = proxies[0]
        try:
            bpy.ops.object.join()
        except RuntimeError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        joined = context.view_layer.objects.active
        joined['simplify_sources_json'] = json.dumps(sources)
        for name in sources:
            source = bpy.data.objects.get(name)
            if source is not None:
                source['simplify_proxy'] = joined.name
        self.report({'INFO'}, 'Joined %d impostors into one mesh' % len(sources))
        return {'FINISHED'}
