"""Boundary and launcher behavior for the fixed, fictional comparison."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call

import run_synthetic_capacity as baseline
import run_synthetic_freshness as freshness

VERSION = 'promtool, version 3.13.1\n  platform: linux/amd64\n'
PARSER = 'SUCCESS: 1 rules found\n'
TEST_OK = 'SUCCESS\n'


class SyntheticFreshnessTests(unittest.TestCase):
    def quiet(self, function, *args, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return function(*args, **kwargs)

    def test_exact_inputs(self):
        self.quiet(freshness.verify_inputs)

    def test_modified_fixed_inputs_fail(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for path in freshness.FIXTURE.glob('*.yml'):
                (folder / path.name).write_bytes(path.read_bytes())
            with patch.object(freshness, 'FIXTURE', folder):
                self.quiet(freshness.verify_inputs)
                (folder / 'freshness.test.yml').write_bytes(b'different fictional fixture')
                with self.assertRaises(ValueError):
                    self.quiet(freshness.verify_inputs)

    def test_exact_only_command_sequence(self):
        tool = Path('trusted-promtool')
        with patch.object(freshness, 'run_tool', side_effect=[VERSION, PARSER, PARSER, TEST_OK]) as run:
            self.quiet(freshness.evaluate, tool, 'linux/amd64')
        self.assertEqual(run.call_args_list, [
            call(tool, ['--version']),
            call(tool, ['check', 'rules', '../synthetic-capacity/alert.rules.yml']),
            call(tool, ['check', 'rules', 'freshness.rules.yml']),
            call(tool, ['test', 'rules', 'freshness.test.yml']),
        ])

    def test_wrong_version_or_platform_stops_before_rules(self):
        for version in ('promtool, version 0.0.1\n', VERSION.replace('linux/amd64', 'linux/arm64')):
            with patch.object(freshness, 'run_tool', return_value=version) as run:
                with self.assertRaises(ValueError):
                    self.quiet(freshness.evaluate, Path('trusted-promtool'), 'linux/amd64')
                self.assertEqual(run.call_count, 1)

    def test_missing_aggregate_success_fails(self):
        with patch.object(freshness, 'run_tool',
                          side_effect=[VERSION, PARSER, PARSER, 'not a result']):
            with self.assertRaises(ValueError):
                self.quiet(freshness.evaluate, Path('trusted-promtool'))

    def test_default_no_fetch_when_tool_missing(self):
        with patch.object(freshness.shutil, 'which', return_value=None), \
                patch.object(baseline, 'fetch_official') as fetch:
            self.assertEqual(self.quiet(freshness.main, []), 1)
            fetch.assert_not_called()

    def test_explicit_download_not_reached_on_input_change(self):
        with patch.object(freshness, 'verify_inputs', side_effect=ValueError('fixture differs')), \
                patch.object(baseline, 'fetch_official') as fetch:
            self.assertEqual(self.quiet(freshness.main, ['--fetch-official']), 1)
            fetch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
