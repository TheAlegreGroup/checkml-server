"""Independent CheckML releases and legacy ROBERT workers retain their identities."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import backend_versions as versions


class IndependentBackendTests(unittest.TestCase):
    def test_explicit_default_uses_checkml_distribution_and_legacy_keeps_robert(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            registry = root / 'versions.json'
            registry.write_text(json.dumps({'default': '1.0', 'versions': [
                {'id': '2.3.0'}, {'id': '1.0', 'package': 'checkml'}]}))
            with patch.object(versions, '_installed_robert_version', return_value='2.4.0'), \
                 patch.object(versions, '_installed_checkml_version', return_value='1.0'):
                manager = versions.BackendManager(registry, env_root=root/'envs')
            self.assertEqual(manager.default_id, '1.0')
            self.assertEqual(manager.version_ids, ['1.0', '2.3.0'])
            self.assertEqual(manager.get('1.0').requirement, 'checkml==1.0')
            self.assertEqual(manager.get('2.3.0').requirement, 'robert==2.3.0')
            self.assertTrue(manager.get('1.0').builtin)
            self.assertFalse(manager.get('2.3.0').builtin)
            self.assertNotEqual(manager.get('1.0').path, manager.get('2.3.0').path)

    def test_two_component_release_has_the_expected_version_key(self):
        self.assertEqual(versions.version_key('1.0'), (1, 0, 0))
        self.assertEqual(versions.version_key('1.0.1'), (1, 0, 1))
        self.assertIsNone(versions.version_key('1.0/post'))
