"""Pipeline calibration binding without model calls."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from skillshift.calibration import calibrated_selector
from selector_helpers import record


class CalibratedSelectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = self.root / 'manifest.json'
        self.manifest.write_text(json.dumps({'dev': ['task-A'], 'val': ['v'], 'test': ['t']}))
        self.path = self.root / 'calibration.json'
        self.artifact = dict(status='development_pair_calibrated', threshold=.89,
                             embedding_model='fixture@revision', synthetic=False,
                             manifest_sha256=hashlib.sha256(self.manifest.read_bytes()).hexdigest(),
                             label_source='model_assisted')
        self.path.write_text(json.dumps(self.artifact))
        self.rows = [dict(record(1), embedding_model='fixture@revision')]

    def factory(self, method='source_behavior', **overrides):
        args = dict(method=method, threshold=.89, calibration=str(self.path),
                    calibration_sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
                    task_manifest=str(self.manifest))
        args.update(overrides)
        return calibrated_selector(**args)

    def test_both_semantic_methods_keep_binding_in_metadata(self):
        for method in ['source_behavior', 'semantic_dedup']:
            result = self.factory(method)(self.rows, 100)
            self.assertEqual(result.metadata['label_source'], 'model_assisted')
            self.assertEqual(result.metadata['calibration_sha256'], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_config_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError, 'threshold differs'):
            self.factory(threshold=.9)
        with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
            self.factory(calibration_sha256='bad')

    def test_artifact_and_manifest_changes_after_loading_rejected(self):
        selector = self.factory()
        self.path.write_text(json.dumps(self.artifact) + ' ')
        with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
            selector(self.rows, 100)
        selector = self.factory()
        self.manifest.write_text(self.manifest.read_text() + ' ')
        with self.assertRaisesRegex(ValueError, 'manifest checksum'):
            selector(self.rows, 100)

    def test_wrong_model_and_nondev_records_rejected(self):
        selector = self.factory()
        self.rows[0]['embedding_model'] = 'different'
        with self.assertRaisesRegex(ValueError, 'model does not match'):
            selector(self.rows, 100)
        self.rows[0]['embedding_model'] = 'fixture@revision'
        self.rows[0]['task_id'] = 't'
        with self.assertRaisesRegex(ValueError, 'Non-development'):
            selector(self.rows, 100)

    def test_synthetic_artifact_rejected_for_real_pool(self):
        self.artifact['synthetic'] = True
        self.path.write_text(json.dumps(self.artifact))
        with self.assertRaisesRegex(ValueError, 'Synthetic calibration'):
            self.factory()(self.rows, 100)
