"""Exercises ID restoration after source rename/duplicate without bpy."""

import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).resolve().parents[1] / 'simplify' / 'identity.py'
spec = importlib.util.spec_from_file_location('simplify_identity', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Fake(dict):
    def __init__(self, name, uid=None):
        super().__init__()
        self.name = name
        if uid:
            self[m.SOURCE_UID] = uid


class IdentityTests(unittest.TestCase):
    def test_uid_created_and_reused(self):
        original = Fake('Original')
        uid = m.unique_source_id(original, [original])
        self.assertEqual(len(uid), 32)
        original[m.SOURCE_UID] = uid
        self.assertEqual(uid, m.unique_source_id(original, [original]))

    def test_duplicate_custom_id_not_accepted(self):
        original = Fake('Original', 'a' * 32)
        duplicate = Fake('Copy', 'a' * 32)
        new = m.unique_source_id(duplicate, [original, duplicate])
        self.assertNotEqual(new, original[m.SOURCE_UID])

    def test_resolve_renamed_source(self):
        original = Fake('Original', 'a' * 32)
        original.name = 'Renamed'
        self.assertIs(m.match_source('a' * 32, 'Original', [original]), original)

    def test_ambiguous_duplicate_fails_closed(self):
        original = Fake('Renamed', 'a' * 32)
        duplicate = Fake('Duplicate', 'a' * 32)
        self.assertIsNone(m.match_source('a' * 32, 'Original', [original, duplicate]))
        self.assertIs(m.match_source('a' * 32, 'Duplicate', [original, duplicate]), duplicate)

    def test_legacy_name_fallback(self):
        original = Fake('Legacy')
        self.assertIs(m.match_source(None, 'Legacy', [original]), original)


if __name__ == '__main__':
    unittest.main()
