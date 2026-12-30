"""Portable runner tests: fictional archive bytes only; no network or device use."""
import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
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
        with patch.object(runner, 'verify_fixtures'), patch.object(runner, 'run_tool', side_effect=['promtool, version 3.13.1 (branch: HEAD)','SUCCESS','SUCCESS']) as run:
            runner.evaluate(tool)
            self.assertEqual(run.call_args_list,[call(tool,['--version']),call(tool,['check','rules','alert.rules.yml']),call(tool,['test','rules','alert.test.yml','triage-counterexamples.test.yml'])])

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
