"""Offline tests for the finite-state sensitivity study, no live metrics or network."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_freshness_sensitivity as study


# Independently hand-checked: entries are (firing during omissions, return-to-firing delay).
EXPECTED = [
    [(0, 1), (0, 1), (0, 1), (0, 1), (0, 1)],
    [(0, 0), (0, 2), (0, 0), (0, 0), (0, 0)],
    [(1, 0), (0, 2), (0, 2), (1, 0), (1, 0)],
    [(2, 0), (0, 2), (0, 2), (1, 2), (2, 0)],
    [(3, 0), (0, 2), (0, 2), (1, 2), (2, 2)],
]


class SensitivityTests(unittest.TestCase):
    def test_all_25_matrix_cells_match_hand_checked_expectations(self):
        fixture, matrix = study.build_study()
        self.assertEqual(len(fixture['tests']), 5)
        for k, row in enumerate(matrix):
            self.assertEqual(row['fresh_return_minute'], 2 + k)
            observed = [
                (row['policies'][study.age_key(age)]['firing_evaluations_during_omissions'],
                 row['policies'][study.age_key(age)]['minutes_from_fresh_return_to_firing'])
                for age in study.AGES
            ]
            self.assertEqual(observed, EXPECTED[k])

    def test_fixed_rule_and_expectation_count(self):
        fixture, matrix = study.build_study()
        self.assertEqual(len(fixture['rule_files']), 5)
        self.assertEqual(sum(len(x['alert_rule_test']) for x in fixture['tests']), 200)
        self.assertEqual(sum(len(x['promql_expr_test']) for x in fixture['tests']), 9)
        self.assertEqual(study.build_study(), (fixture, matrix))

    def test_boundary_and_restart_are_not_firing(self):
        values = study.fictional_values(2)
        original = study.expected_firing(values, None)
        candidate = study.expected_firing(values, 60)
        self.assertEqual(original, [False, False, False, True, True, True, True, False])
        self.assertEqual(candidate, [False, False, False, False, False, False, True, False])

    def test_design_not_user_configurable(self):
        with self.assertRaises(ValueError):
            study.fictional_values(5)
        with self.assertRaises(ValueError):
            study.expected_firing(study.fictional_values(0), 999)
        with self.assertRaises(ValueError):
            study.expected_firing([35, 14], None)
        with self.assertRaises(ValueError):
            study.variant(999, b'anything')

    def test_fixed_inputs_and_variant_bytes(self):
        bases = study.source_bytes()
        for name, (_, expected) in study.SOURCES.items():
            self.assertEqual(hashlib.sha256(bases[name]).hexdigest(), expected)
        for gate in (0, 120, 180):
            variant = study.variant(gate, bases['freshness-60.rules.yml'])
            self.assertIn(f'<= {gate})'.encode(), variant)
            self.assertIn(f'at most {gate} seconds'.encode(), variant)
            self.assertIn(f'{study.CANDIDATE_ALERT}{gate}'.encode(), variant)
        self.assertEqual(study.source_bytes(), bases)

    def test_default_missing_tool_never_downloads(self):
        with patch.object(study.shutil, 'which', return_value=None), \
                patch.object(study.runner, 'fetch_official') as fetch, \
                patch.object(study.subprocess, 'run') as command:
            self.assertEqual(study.main([]), 1)
            fetch.assert_not_called()
            command.assert_not_called()

    def test_success_only_after_actual_aggregate_marker_contract(self):
        initial = study.source_bytes()
        with tempfile.TemporaryDirectory() as name:
            work = Path(name)
            outputs = ['promtool, version 3.13.1\n  platform: linux/amd64'] + [
                'SUCCESS: 1 rules found'
            ] * 5 + ['SUCCESS']
            with patch.object(study, 'checked_command', side_effect=outputs) as command:
                report = study.execute_study(Path('mock'), work)
            self.assertEqual(command.call_count, 7)
            self.assertEqual(report['status'], 'PASS_AGGREGATE_SYNTHETIC_EXPECTATIONS_ONLY')
            self.assertEqual(report['declared_firing_expectations'], 200)
            self.assertEqual(report['declared_sample_age_expectations'], 9)
            self.assertEqual(report['source_rule_hashes_unchanged'],
                             {name: study.sha(data) for name, data in initial.items()})
            self.assertEqual((work / 'original.rules.yml').read_bytes(), initial['original.rules.yml'])
            self.assertEqual((work / 'freshness-60.rules.yml').read_bytes(), initial['freshness-60.rules.yml'])
            self.assertEqual(set(x.name for x in work.iterdir()),
                             set(report['generated_comparison_hashes']))
            self.assertFalse(report['per_evaluation_observations_exported'])
            self.assertFalse(report['live_telemetry_used'])
            self.assertFalse(report['operational_exercise_completed'])
            self.assertNotIn(str(work), json.dumps(report))
        self.assertEqual(study.source_bytes(), initial)

    def test_missing_aggregate_marker_refuses_result(self):
        with tempfile.TemporaryDirectory() as name:
            outputs = ['promtool, version 3.13.1\n  platform: linux/amd64'] + [
                'SUCCESS: 1 rules found'
            ] * 5 + ['not an aggregate success marker']
            with patch.object(study, 'checked_command', side_effect=outputs):
                with self.assertRaises(ValueError):
                    study.execute_study(Path('mock'), Path(name))

    def test_explicit_download_reuses_verified_archive_provenance(self):
        pinned = study.runner.DIGESTS[('Linux', 'amd64')]
        with patch.object(study.platform, 'system', return_value='Linux'), \
                patch.object(study.platform, 'machine', return_value='x86_64'), \
                patch.object(study.runner, 'fetch_official', return_value=Path('mock')) as fetch, \
                patch.object(study, 'execute_study', return_value={}) as evaluate:
            self.assertEqual(study.main(['--fetch-official']), 0)
            fetch.assert_called_once()
            self.assertEqual(evaluate.call_args.kwargs, {
                'expected_platform': 'linux/amd64', 'archive_digest': pinned,
            })

    def test_orchestrated_verified_platform_provenance(self):
        pinned = study.runner.DIGESTS[('Linux', 'amd64')]
        with tempfile.TemporaryDirectory() as name:
            outputs = ['promtool, version 3.13.1\n  platform: linux/amd64'] + [
                'SUCCESS: 1 rules found'
            ] * 5 + ['SUCCESS']
            with patch.object(study, 'checked_command', side_effect=outputs):
                result = study.execute_study(Path('mock'), Path(name),
                                             expected_platform='linux/amd64', archive_digest=pinned)
            self.assertEqual(result['tool']['provenance'], 'OFFICIAL_ARCHIVE_SHA256_VERIFIED_THIS_RUN')
            self.assertEqual(result['tool']['archive_sha256'], pinned)

    def test_incomplete_or_wrong_pinned_provenance_refuses_execution(self):
        pinned = study.runner.DIGESTS[('Linux', 'amd64')]
        with tempfile.TemporaryDirectory() as name:
            for platform, digest in [('linux/amd64', None), (None, pinned),
                                     ('linux/amd64', '0'*64), ('darwin/amd64', pinned)]:
                with self.subTest(platform=platform, digest=digest), \
                        patch.object(study, 'checked_command') as command:
                    with self.assertRaises(ValueError):
                        study.execute_study(Path('mock'), Path(name),
                                            expected_platform=platform, archive_digest=digest)
                    command.assert_not_called()

    def test_missing_platform_wrong_version_and_fetched_platform_mismatch(self):
        pinned = study.runner.DIGESTS[('Linux', 'amd64')]
        for version in ['promtool, version 3.13.0\n platform: linux/amd64',
                        'promtool, version 3.13.1',
                        'promtool, version 3.13.1\n platform: windows/amd64']:
            with self.subTest(version=version), tempfile.TemporaryDirectory() as name, \
                    patch.object(study, 'checked_command', return_value=version) as command:
                with self.assertRaises(ValueError):
                    study.execute_study(Path('mock'), Path(name),
                                        expected_platform='linux/amd64', archive_digest=pinned)
                command.assert_called_once()
                self.assertEqual(list(Path(name).iterdir()), [])
