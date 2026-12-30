"""Schema/readback regressions over fictional reports, never host telemetry."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run_synthetic_capacity as runner
import verify_synthetic_report as readback


class SyntheticReportReadbackTests(unittest.TestCase):
    def make_report(self, label='linux-amd64', provenance='official'):
        family, arch = readback.PLATFORMS[label]
        result = {
            'version': runner.VERSION,
            'tool_platform': f'{family}/{arch}',
            'files': {name: {'aggregate': 'SUCCESS', **counts}
                      for name, counts in runner.DECLARED_COUNTS.items()},
        }
        digest = runner.DIGESTS[(family.capitalize(), arch)] if provenance == 'official' else None
        with patch.object(runner.platform, 'system', return_value=family.capitalize()), \
                patch.object(runner.platform, 'machine', return_value=arch):
            return runner.report_payload(result, digest)

    def test_all_supported_official_platform_labels(self):
        for label in readback.PLATFORMS:
            with self.subTest(platform=label):
                output = readback.verify_report(self.make_report(label), label, 'official')
                self.assertEqual(output['status'], 'PASS_UNSIGNED_REPORT_READBACK_ONLY')
                self.assertFalse(output['evaluation_repeated'])
                self.assertFalse(output['independent_proof'])
                self.assertFalse(output['physical_hardware_verified'])

    def test_existing_operator_trusted_tool_is_not_archive_verified(self):
        doc = self.make_report(provenance='existing')
        readback.verify_report(doc, 'linux-amd64', 'existing')
        with self.assertRaises(ValueError):
            readback.verify_report(doc, 'linux-amd64', 'official')

    def test_platform_mismatch(self):
        doc = self.make_report('linux-arm64')
        with self.assertRaises(ValueError):
            readback.verify_report(doc, 'linux-amd64', 'official')

    def test_each_scope_flag_must_be_boolean_false(self):
        for flag in readback.FALSE_FLAGS:
            for replacement in (True, 0, 'false', None):
                with self.subTest(flag=flag, replacement=replacement):
                    doc = self.make_report()
                    doc[flag] = replacement
                    with self.assertRaises(ValueError):
                        readback.verify_report(doc, 'linux-amd64', 'official')

    def test_unknown_fields_refused_at_each_level(self):
        for level in ('root', 'tool', 'execution_platform', 'rule_parser',
                      'fixture_sha256', 'unit_files'):
            with self.subTest(level=level):
                doc = copy.deepcopy(self.make_report())
                (doc if level == 'root' else doc[level])['unexpected'] = 'fictional'
                with self.assertRaises(ValueError):
                    readback.verify_report(doc, 'linux-amd64', 'official')

    def test_fictional_digest_mismatch_and_markers(self):
        changes = (
            ('fixture_sha256', 'alert.rules.yml', '0' * 64),
            ('rule_parser', 'rules_found', True),
            ('rule_parser', 'aggregate', 'FAIL'),
            ('declared_assertions', None, '43'),
            ('declared_groups', None, 7),
            ('completed_utc', None, '2026-02-31T12:00:00Z'),
        )
        for field, nested, value in changes:
            with self.subTest(field=field, nested=nested):
                doc = copy.deepcopy(self.make_report())
                if nested is None:
                    doc[field] = value
                else:
                    doc[field][nested] = value
                with self.assertRaises(ValueError):
                    readback.verify_report(doc, 'linux-amd64', 'official')

    def test_non_success_file_or_incorrect_count_refused(self):
        for key, value in (('aggregate', 'FAIL'), ('assertions', 19), ('groups', 0)):
            doc = copy.deepcopy(self.make_report())
            doc['unit_files']['alert.test.yml'][key] = value
            with self.assertRaises(ValueError):
                readback.verify_report(doc, 'linux-amd64', 'official')

    def test_bounded_report_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'fictional.json'
            path.write_text(json.dumps(self.make_report()), encoding='utf-8')
            readback.verify_report(readback.read_report(path), 'linux-amd64', 'official')
            for raw in (b'', b' ' * (readback.MAX_BYTES + 1), b'{"a":1,"a":2}'):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    readback.read_report(path)


if __name__ == '__main__':
    unittest.main()
