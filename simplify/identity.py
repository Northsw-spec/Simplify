"""Persistent source references independent of Blender object names.

Does not import bpy so it can be tested without the host application.
UUIDs are managed on the original Object's custom properties. Blender's
manual object duplicate operation can copy those properties, so duplicate
UUIDs must be detected rather than silently trusted.
"""

import uuid

SOURCE_UID = 'simplify_source_uid'


def _same_source(a, b):
    if hasattr(a, 'as_pointer') and hasattr(b, 'as_pointer'):
        return a.as_pointer() == b.as_pointer()
    return a is b


def unique_source_id(source, objects):
    """Return existing globally unique ID, otherwise a new random UUID.

    This function does not mutate any object. The caller commits the value
    only after the bake successfully creates all proxy resources.
    """
    current = source.get(SOURCE_UID)
    if isinstance(current, str) and len(current) == 32:
        owners = [obj for obj in objects if obj.get(SOURCE_UID) == current]
        if len(owners) == 1 and _same_source(owners[0], source):
            return current
    used = {obj.get(SOURCE_UID) for obj in objects if obj.get(SOURCE_UID)}
    while True:
        candidate = uuid.uuid4().hex
        if candidate not in used:
            return candidate


def match_source(uid, name, objects):
    """Resolve by UUID first, with legacy name-based fallback when safe."""
    if uid:
        matches = [obj for obj in objects if obj.get(SOURCE_UID) == uid
                   and not obj.get('simplify_kind')]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            # A duplicated original may have the same custom property.
            # Name fallback is safe only when it uniquely selects an owner.
            names = [obj for obj in matches if obj.name == name]
            return names[0] if len(names) == 1 else None
    if name:
        candidates = [obj for obj in objects if obj.name == name
                      and not obj.get('simplify_kind')]
        return candidates[0] if len(candidates) == 1 else None
    return None
