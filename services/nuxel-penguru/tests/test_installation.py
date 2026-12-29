import importlib.util
from pathlib import Path
import sys
import unittest
import tempfile
from unittest.mock import patch

SERVICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVICE))
from common.registry import ModelRegistry
from model_store.downloader import start_download

spec = importlib.util.spec_from_file_location('installer', SERVICE / 'tools/install-device.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallationTests(unittest.TestCase):
    def test_atomic_upgrade(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            target = root / 'settings'
            installer.atomic_install(target, b'original', 0o600)
            with patch.object(Path, 'replace', side_effect=OSError('full')):
                with self.assertRaises(OSError):
                    installer.atomic_install(target, b'new', 0o600)
            self.assertEqual(list(root.iterdir()), [target])
            self.assertEqual(target.read_bytes(), b'original')
            link = root / 'linked'
            link.symlink_to(root)
            with self.assertRaises(ValueError):
                installer.atomic_install(link / 'settings', b'new', 0o600)

    def test_unsigned_download_refused_before_network(self):
        registry = ModelRegistry(str(SERVICE / 'manifests'), '/nonexistent', trusted_key='/nonexistent/key')
        with patch('model_store.downloader.threading.Thread') as thread:
            for manifest in registry.manifests():
                result = start_download(registry, manifest['model_id'], manifest['variant_id'], True, manifest['source_revision'])
                self.assertEqual(result['error'], 'manifest_untrusted')
            thread.assert_not_called()
        for card in registry.cards():
            for variant in card['variants']:
                self.assertFalse(variant['download_allowed'])
                self.assertTrue(variant['download_reason'])

    def test_test_signature_cannot_enable_download(self):
        registry = ModelRegistry(str(SERVICE / 'manifests'), '/nonexistent')
        manifest = registry.manifests()[0]
        manifest['trust'] = 'test_signed'
        with patch('common.registry.verify_signature', return_value=(True, 'signature ok')):
            allowed, reason = registry.download_eligibility(manifest)
            self.assertFalse(allowed)
            self.assertIn('authorization', reason)

    def test_registry_merge_preserves_unrelated_apps(self):
        existing = {'apps': [{'id': 'owner-app', 'custom': True}], 'custom': 1}
        incoming = {'apps': [{'id': 'org.nuxel.PenGuru', 'name': 'PenGuru'}]}
        result = installer.merge_registry(existing, incoming)
        self.assertEqual(result['apps'][0], {'id': 'owner-app', 'custom': True})
        self.assertEqual(result['custom'], 1)
        self.assertEqual(len(installer.merge_registry(result, incoming)['apps']), 2)

    def test_settings_merge_is_scoped_and_idempotent(self):
        incoming = (SERVICE.parents[1] / 'pwa/nuxel-apps/settings/index.html').read_text()
        existing = '<body><button class="tab active" data-tab="display">Display</button>\n  <section id="tab-display">Owner settings</section></body>'
        merged = installer.merge_settings(existing, incoming)
        self.assertIn('Owner settings', merged)
        self.assertIn('penguru-models', merged)
        self.assertEqual(installer.merge_settings(merged, incoming), merged)

    def test_replaces_legacy_panel_once_without_losing_other_tabs(self):
        incoming = (SERVICE.parents[1] / 'pwa/nuxel-apps/settings/index.html').read_text()
        old = ('<body><button data-tab="penguru">PenGuru</button>\n'
               '  <section id="tab-penguru">Legacy</section>\n'
               '  <section id="tab-display">Owner settings</section></body>')
        merged = installer.merge_settings(old, incoming)
        self.assertNotIn('Legacy',merged)
        self.assertIn('Owner settings',merged)
        self.assertEqual(merged.count('id="penguru-beak"'),1)
        self.assertEqual(installer.merge_settings(merged,incoming),merged)

    def test_api_merge_preserves_existing_routes(self):
        original = "    def _handle_rpc(self, app_id, body):\n        namespace = body.get('namespace', '')\n        params = body.get('params', {}) or {}\n        return 'owner-route'\n"
        result = installer.merge_api(original)
        self.assertIn("return 'owner-route'", result)
        self.assertEqual(installer.merge_api(result), result)


if __name__ == '__main__':
    unittest.main()
