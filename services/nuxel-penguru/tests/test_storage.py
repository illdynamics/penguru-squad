import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model_store import downloader as d
from common.storage import write_json


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.registry = Mock(models_root=str(self.root / 'models'))
        self.package = self.root / 'models' / 'bird'
        self.registry.package_dir.return_value = str(self.package)
        self.manifest = dict(model_id='bird', variant_id='a', format='GGUF',
                             files=[dict(path='weights', inline_utf8='GGUF', size_bytes=4, sha256='bad')])
        self.registry.manifests.return_value = [self.manifest]

    def attempt(self, free):
        job = dict(job_id='test', total_bytes=4)
        with patch.object(d.paths, 'DOWNLOAD_ROOT', str(self.root)), patch.object(d, '_free_bytes', return_value=free):
            d._run(job, self.registry, self.manifest)
        self.assertEqual(job['state'], 'error')
        self.assertFalse((self.root / 'test').exists())
        self.assertFalse(self.package.exists())
        return job['detail']

    def test_capacity(self):
        self.assertIn('storage', self.attempt(0))

    def test_corruption(self):
        self.assertIn('sha256', self.attempt(2**32))

    def test_linked_package(self):
        self.package.parent.mkdir()
        self.package.symlink_to(self.root)
        keep = self.root / 'keep'
        keep.touch()
        self.assertEqual(d.delete_model(self.registry, 'bird', 'a')['error'], 'refused_path')
        self.assertTrue(keep.exists())

    def test_atomic_record_failure(self):
        record = self.root / 'record'
        write_json(record, {'old': True})
        with self.assertRaises(TypeError):
            write_json(record, object())
        self.assertEqual(record.read_text(), '{"old": true}')
        self.assertEqual(list(self.root.iterdir()), [record])

    def test_strict_consent(self):
        self.assertEqual(d.start_download(self.registry, 'bird', 'a', 'false', '')['error'], 'license_ack_required')


if __name__ == '__main__':
    unittest.main()
