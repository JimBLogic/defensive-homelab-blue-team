"""Portable runner tests: fictional archive bytes only; no network or device use."""
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path, PureWindowsPath
from unittest.mock import patch, call

import run_synthetic_capacity as runner


class SyntheticRunnerTests(unittest.TestCase):
    def test_platform_pins(self):
        for system, arch, suffix, exe in [('Linux','x86_64','.tar.gz','promtool'), ('Linux','aarch64','.tar.gz','promtool'), ('Windows','AMD64','.zip','promtool.exe')]:
            with self.subTest(system=system, arch=arch):
                archive, member, expected = runner.archive_spec(system, arch)
                self.assertIn('3.13.1', archive)
                self.assertTrue(archive.endswith(suffix))
                self.assertEqual(member.rsplit('/',1)[1], exe)
                self.assertRegex(expected, r'^[0-9a-f]{64}$')
        with self.assertRaises(ValueError):
            runner.archive_spec('Darwin', 'arm64')

    def test_digest_mismatch_precedes_unpacking(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'not-valid.tar.gz'
            archive.write_bytes(b'not an archive')
            target = root / 'promtool'
            with patch.object(runner.tarfile, 'open') as opener:
                with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                    runner.extract_verified(archive, 'fixed/promtool', '0'*64, target)
                opener.assert_not_called()
            self.assertFalse(target.exists())

    def test_single_member_extracted_tar(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'sample.tar.gz'
            with tarfile.open(archive, 'w:gz') as t:
                for name, data in [('fixed/promtool', b'fake'), ('../escape', b'other')]:
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    t.addfile(info, io.BytesIO(data))
            target = root / 'promtool'
            runner.extract_verified(archive, 'fixed/promtool', runner.digest(archive), target)
            self.assertEqual(target.read_bytes(), b'fake')
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['promtool','sample.tar.gz'])

    def test_single_member_extracted_zip(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'sample.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('fixed/promtool.exe', b'fake')
                z.writestr('../escape', b'other')
            target = root / 'promtool.exe'
            runner.extract_verified(archive, 'fixed/promtool.exe', runner.digest(archive), target)
            self.assertEqual(target.read_bytes(), b'fake')
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['promtool.exe','sample.zip'])

    def test_tar_link_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'sample.tar.gz'
            with tarfile.open(archive, 'w:gz') as t:
                info = tarfile.TarInfo('fixed/promtool')
                info.type = tarfile.SYMTYPE
                info.linkname = '../escape'
                t.addfile(info)
            with self.assertRaises(ValueError):
                runner.extract_verified(archive, 'fixed/promtool', runner.digest(archive), root/'promtool')

    def test_zip_duplicate_member_rejected(self):
        import warnings
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'sample.zip'
            with warnings.catch_warnings(), zipfile.ZipFile(archive,'w') as z:
                warnings.simplefilter('ignore', UserWarning)
                z.writestr('fixed/promtool.exe', b'fake')
                z.writestr('fixed/promtool.exe', b'other')
            with self.assertRaises(ValueError):
                runner.extract_verified(archive, 'fixed/promtool.exe', runner.digest(archive), root/'promtool.exe')

    def test_default_no_network_and_fixed_local_tool(self):
        with tempfile.TemporaryDirectory() as d:
            tool = Path(d)/'promtool'
            tool.write_bytes(b'fake')
            with patch.object(runner.shutil, 'which', return_value=str(tool)), patch.object(runner, 'fetch_official') as fetch, patch.object(runner, 'evaluate') as evaluate:
                self.assertEqual(runner.main([]),0)
                fetch.assert_not_called()
                evaluate.assert_called_once_with(tool.resolve())
        with patch.object(runner.shutil,'which',return_value=None), patch.object(runner,'fetch_official') as fetch:
            self.assertEqual(runner.main([]),1)
            fetch.assert_not_called()

    def test_version_gate_fixed_rule_files(self):
        tool=Path('fake-promtool')
        with patch.object(runner, 'verify_fixtures'), patch.object(runner, 'run_tool', side_effect=['promtool, version 3.13.0','unused']) as run:
            with self.assertRaises(ValueError): runner.evaluate(tool)
            run.assert_called_once_with(tool,['--version'])
        with patch.object(runner, 'verify_fixtures'), patch.object(runner, 'run_tool', side_effect=['promtool, version 3.13.1 (branch: HEAD)\n  platform: linux/amd64','SUCCESS: 1 rules found','SUCCESS','SUCCESS']) as run:
            runner.evaluate(tool)
            self.assertEqual(run.call_args_list,[call(tool,['--version']),call(tool,['check','rules','alert.rules.yml']),call(tool,['test','rules','alert.test.yml']),call(tool,['test','rules','triage-counterexamples.test.yml'])])

    def test_fixture_integrity_gate_precedes_executable(self):
        with patch.object(runner,'verify_fixtures',side_effect=ValueError('fixed fixture changed')), patch.object(runner,'run_tool') as run:
            with self.assertRaises(ValueError): runner.evaluate(Path('fake-promtool'))
            run.assert_not_called()
        with patch.object(runner,'verify_fixtures',side_effect=ValueError('fixed fixture changed')), patch.object(runner,'fetch_official') as fetch:
            self.assertEqual(runner.main(['--fetch-official']),1)
            fetch.assert_not_called()

    def test_actual_fixed_fixture_hashes(self):
        runner.verify_fixtures()

    def test_redirect_origin_restricted(self):
        for url in ['http://github.com/x','https://example.com/x','https://evil.github.com/x','https://user@github.com/x']:
            with self.subTest(url=url), self.assertRaises(ValueError): runner.secure_url(url)

    def test_excess_bytes_and_deadline_rejected(self):
        with patch.object(runner,'LIMIT',3):
            with self.assertRaises(ValueError): runner.copy_bounded(io.BytesIO(b'fake'),io.BytesIO())
        with self.assertRaisesRegex(ValueError,'duration'):
            runner.copy_bounded(io.BytesIO(b'fake'),io.BytesIO(),deadline=0)

    def fake_success(self):
        return {
            'version': runner.VERSION,
            'tool_platform': 'linux/amd64',
            'files': {name: {'aggregate': 'SUCCESS', **counts}
                      for name, counts in runner.DECLARED_COUNTS.items()},
        }

    def test_existing_tool_report_minimal_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            tool = root / 'trusted'
            tool.write_bytes(b'fake')
            output = root / 'proof.json'
            with patch.object(runner, 'evaluate', return_value=self.fake_success()), \
                    patch.object(runner.platform, 'system', return_value='Linux'), \
                    patch.object(runner.platform, 'machine', return_value='x86_64'):
                self.assertEqual(runner.main(['--promtool', str(tool), '--report', str(output)]), 0)
            report = json.loads(output.read_text())
            self.assertEqual(report['status'], 'PASS_AGGREGATE_SYNTHETIC_RULES_ONLY')
            self.assertEqual(report['tool']['provenance'],
                             {'kind': 'EXISTING_OPERATOR_TRUSTED_TOOL_VERSION_ONLY'})
            self.assertEqual(report['execution_platform']['architecture'], 'amd64')
            self.assertEqual((report['declared_groups'], report['declared_assertions']), (8, 43))
            self.assertEqual(report['unit_files']['alert.test.yml'],
                             {'aggregate': 'SUCCESS', 'groups': 4, 'assertions': 20})
            self.assertEqual(report['unit_files']['triage-counterexamples.test.yml'],
                             {'aggregate': 'SUCCESS', 'groups': 4, 'assertions': 23})
            self.assertEqual(report['fixture_sha256'], runner.FIXTURE_DIGESTS)
            self.assertRegex(report['completed_utc'], r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')
            self.assertNotIn(str(root), output.read_text())
            self.assertNotIn('trusted', output.read_text())
            for key in ['live_telemetry_used', 'real_alerts_or_notifications_sent',
                        'per_assertion_observations_exported', 'actual_host_impact_verified',
                        'operational_exercise_completed', 'fs001_closed']:
                self.assertIs(report[key], False)

    def test_fetched_tool_report_uses_fixed_archive_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / 'proof.json'
            with patch.object(runner, 'fetch_official', return_value=Path('fixture-promtool')), \
                    patch.object(runner, 'evaluate', return_value=self.fake_success()), \
                    patch.object(runner.platform, 'system', return_value='Linux'), \
                    patch.object(runner.platform, 'machine', return_value='x86_64'):
                self.assertEqual(runner.main(['--fetch-official', '--report', str(output)]), 0)
            self.assertEqual(json.loads(output.read_text())['tool']['provenance'], {
                'kind': 'OFFICIAL_ARCHIVE_SHA256_VERIFIED_THIS_RUN',
                'archive_sha256': runner.DIGESTS[('Linux', 'amd64')],
            })

    def test_report_target_rejects_relative_inside_existing_and_symlink(self):
        repo = Path(runner.__file__).resolve().parents[1]
        for target in [Path('proof.json'), repo / 'proof.json']:
            with self.assertRaises(ValueError):
                runner.report_target(target)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            output = root / 'proof.json'
            output.write_text('original')
            with self.assertRaises(ValueError):
                runner.report_target(output)
            self.assertEqual(output.read_text(), 'original')
            link = root / 'link.json'
            try:
                link.symlink_to(root / 'missing.json')
            except (OSError, NotImplementedError):
                return  # Windows accounts may lack symlink creation privileges.
            with self.assertRaises(ValueError):
                runner.report_target(link)
            self.assertFalse((root / 'missing.json').exists())

    def test_report_existing_fails_before_evaluation(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / 'proof.json'
            output.write_text('original')
            with patch.object(runner, 'evaluate') as evaluate:
                self.assertEqual(runner.main(['--report', str(output)]), 1)
                evaluate.assert_not_called()
            self.assertEqual(output.read_text(), 'original')

    def test_missing_engine_or_aggregate_failure_creates_no_report(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            tool = root / 'fake-promtool'
            tool.write_bytes(b'fake')
            output = root / 'proof.json'
            with patch.object(runner.shutil, 'which', return_value=None):
                self.assertEqual(runner.main(['--report', str(output)]), 1)
                self.assertFalse(output.exists())
            with patch.object(runner, 'evaluate', side_effect=ValueError('engine failed')):
                self.assertEqual(runner.main(['--promtool', str(tool), '--report', str(output)]), 1)
                self.assertFalse(output.exists())
            with patch.object(runner, 'verify_fixtures'), patch.object(
                    runner, 'run_tool', side_effect=['promtool, version 3.13.1\n platform: linux/amd64',
                                                    'SUCCESS: 1 rules found', 'SUCCESS', 'no result']):
                self.assertEqual(runner.main(['--promtool', str(tool), '--report', str(output)]), 1)
                self.assertFalse(output.exists())

    def test_aggregate_marker_rejects_false_or_duplicate_success(self):
        for text in ['SUCCESSFUL', 'SUCCESS\nFAILED:', 'SUCCESS\nSUCCESS', 'nothing']:
            with self.assertRaises(ValueError):
                runner.require_success(text)
        runner.require_success('  SUCCESS\n\n')
        runner.require_success('Checking alert.rules.yml\n  SUCCESS: 1 rules found\n', rule_parser=True)

    def test_report_write_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / 'proof.json'
            runner.write_report(output, {'synthetic': True})
            with self.assertRaises(ValueError):
                runner.write_report(output, {'synthetic': False})
            self.assertEqual(json.loads(output.read_text()), {'synthetic': True})

    def test_python_floor_stops_before_preparation(self):
        with patch.object(runner.sys, 'version_info', (3, 8, 99)), \
                patch.object(runner, 'fetch_official') as fetch, patch.object(runner, 'evaluate') as evaluate:
            self.assertEqual(runner.main(['--fetch-official']), 2)
            fetch.assert_not_called()
            evaluate.assert_not_called()

    def test_windows_lexical_report_guard(self):
        accepted = [r"C:\Users\Operator\proof.json", r"D:\evidence\sample.json"]
        for path in accepted:
            runner.validate_windows_report_path(PureWindowsPath(path))
        rejected = [
            r"\\server\share\proof.json", r"\\?\C:\evidence\proof.json",
            r"\\.\C:\evidence\proof.json", r"C:relative.json",
            r"C:\evidence\foo.json:stream.json", r"C:\evidence\CON.json",
            r"C:\NUL\proof.json", r"C:\evidence\COM1.log\proof.json",
            r"C:\evidence.\proof.json", r"C:\evidence \proof.json",
            r"C:\?data\proof.json",
        ]
        for path in rejected:
            with self.subTest(path=path), self.assertRaises(ValueError):
                runner.validate_windows_report_path(PureWindowsPath(path))

    def test_fetched_tool_wrong_platform_stops_before_rule_execution(self):
        tool = Path('mock-promtool')
        for reported in ['windows/amd64', 'linux/arm64', 'broken-platform']:
            with patch.object(runner, 'verify_fixtures'), patch.object(
                    runner, 'run_tool', return_value=f'promtool, version 3.13.1\n platform: {reported}') as call_tool:
                with self.assertRaisesRegex(ValueError, 'platform does not match'):
                    runner.evaluate(tool, expected_platform='linux/amd64')
                call_tool.assert_called_once_with(tool, ['--version'])

    def test_fetched_wrong_platform_cannot_write_report(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / 'proof.json'
            mismatched = self.fake_success()
            mismatched['tool_platform'] = 'linux/arm64'
            with patch.object(runner, 'fetch_official', return_value=Path('mock-promtool')), \
                    patch.object(runner, 'evaluate', return_value=mismatched), \
                    patch.object(runner.platform, 'system', return_value='Linux'), \
                    patch.object(runner.platform, 'machine', return_value='x86_64'):
                self.assertEqual(runner.main(['--fetch-official', '--report', str(output)]), 1)
                self.assertFalse(output.exists())
