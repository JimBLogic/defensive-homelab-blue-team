"""Bounded fictional sensitivity experiment: no deployment, scrape or host inspection.

The reference model creates expected firing states only. Promtool independently
evaluates every declared expectation against the copied fixed rules in private
temporary storage. Matrix values are derived from passed expectations, not raw
per-evaluation observations. The no-gate rule uses default query lookback;
omission streaks are capped at four minutes and do not contain stale markers.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tarfile
import zipfile

import run_synthetic_capacity as runner


ROOT = Path(__file__).resolve().parent
SOURCES = {
    'original.rules.yml': (
        ROOT / 'fixtures/synthetic-capacity/alert.rules.yml',
        '2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9',
    ),
    'freshness-60.rules.yml': (
        ROOT / 'fixtures/synthetic-capacity-freshness/freshness.rules.yml',
        '60a520b877d42eb5309dff515d63386e168c5892e150541d0267cb7781691268',
    ),
}
METRIC = 'homelab_synthetic_filesystem_available_percent'
OMISSIONS = tuple(range(5))
AGES = (None, 0, 60, 120, 180)
ORIGINAL_ALERT = 'SyntheticDiskCapacityLow'
CANDIDATE_ALERT = 'SyntheticDiskCapacityLowFreshSample'
ORIGINAL_SUMMARY = 'Synthetic fixture: available capacity below 15 percent'
CANDIDATE_SUMMARY = 'Synthetic freshness candidate: available capacity below 15 percent and sample age at most 60 seconds'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_bytes():
    result = {}
    for name, (path, expected) in SOURCES.items():
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024:
            raise ValueError('Fixed comparison source is not a bounded regular file')
        data = path.read_bytes()
        if sha(data) != expected:
            raise ValueError('Fixed comparison rule changed; re-review this research matrix')
        result[name] = data
    return result


def variant(age, candidate):
    if age not in (0, 120, 180):
        raise ValueError('Not a fixed sensitivity variant')
    pairs = (
        (b'name: synthetic-capacity-freshness-fixture',
         f'name: synthetic-capacity-freshness-{age}'.encode()),
        (CANDIDATE_ALERT.encode(), f'{CANDIDATE_ALERT}{age}'.encode()),
        (b'<= 60)', f'<= {age})'.encode()),
        (b'at most 60 seconds', f'at most {age} seconds'.encode()),
    )
    for old, new in pairs:
        if candidate.count(old) != 1:
            raise ValueError('Unexpected fixed candidate template shape')
        candidate = candidate.replace(old, new)
    return candidate


def age_key(age):
    return 'original' if age is None else str(age) + 's'


def alert_info(age):
    if age is None:
        return ORIGINAL_ALERT, ORIGINAL_SUMMARY
    if age == 60:
        return CANDIDATE_ALERT, CANDIDATE_SUMMARY
    return CANDIDATE_ALERT + str(age), CANDIDATE_SUMMARY.replace('60 seconds', f'{age} seconds')


def fictional_values(omissions):
    if type(omissions) is not int or omissions not in OMISSIONS:
        raise ValueError('Only the five fixed omission streak lengths are permitted')
    return [35, 14] + [None] * omissions + [14, 14, 14, 15]


def expected_firing(values, age):
    """Simple reference model; never dispatch metrics or evaluate a PromQL query."""
    if age not in AGES or values not in [fictional_values(n) for n in OMISSIONS]:
        raise ValueError('Only the fixed study design is permitted')
    last_sample = last_minute = pending_since = None
    fired = []
    for minute, value in enumerate(values):
        if value is not None:
            last_sample, last_minute = value, minute
        sample_age = 60 * (minute - last_minute)
        # Study omits at most four consecutive scrapes; prior sample remains within
        # default Prometheus lookback. Staleness and other inputs belong to the separate
        # fixed comparison tests, not this deliberately small reference model.
        present = (
            0 <= last_sample < 15
            and (age is None or sample_age <= age)
        )
        if present:
            if pending_since is None:
                pending_since = minute
            fired.append(minute - pending_since >= 2)
        else:
            pending_since = None
            fired.append(False)
    return fired


def metric_query(scenario):
    return f'{METRIC}{{lab="synthetic",scenario="{scenario}"}}'


def sample_age_check(scenario, minute, seconds):
    return {
        'expr': f'time() - timestamp({metric_query(scenario)})',
        'eval_time': f'{minute}m',
        'exp_samples': [{'labels': f'{{lab="synthetic",scenario="{scenario}"}}', 'value': seconds}],
    }


def build_study():
    rules = ['original.rules.yml', 'freshness-60.rules.yml',
             'freshness-0.rules.yml', 'freshness-120.rules.yml', 'freshness-180.rules.yml']
    fixture = {'rule_files': rules, 'evaluation_interval': '1m', 'tests': []}
    matrix = []
    for omissions in OMISSIONS:
        values = fictional_values(omissions)
        scenario = f'omit-{omissions}'
        resume = 2 + omissions
        row = {'omitted_minutes': omissions, 'fresh_return_minute': resume, 'policies': {}}
        group = {
            'name': f'{omissions} omitted evaluations then three fresh low values and boundary',
            'interval': '1m',
            'input_series': [{
                'series': metric_query(scenario),
                'values': ' '.join('_' if value is None else str(value) for value in values),
            }],
            'alert_rule_test': [],
            'promql_expr_test': [sample_age_check(scenario, resume, 0)],
        }
        if omissions:
            group['promql_expr_test'].append(sample_age_check(scenario, resume - 1, 60 * omissions))
        for age in AGES:
            states = expected_firing(values, age)
            alert, summary = alert_info(age)
            for minute, firing in enumerate(states):
                alerts = [{
                    'exp_labels': {'lab': 'synthetic', 'scenario': scenario, 'severity': 'warning'},
                    'exp_annotations': {'summary': summary},
                }] if firing else []
                group['alert_rule_test'].append({
                    'eval_time': f'{minute}m', 'alertname': alert, 'exp_alerts': alerts,
                })
            row['policies'][age_key(age)] = {
                'firing_evaluations_during_omissions': sum(states[2:resume]),
                'minutes_from_fresh_return_to_firing': next(i for i, state in enumerate(states[resume:]) if state),
            }
        fixture['tests'].append(group)
        matrix.append(row)
    return fixture, matrix


def checked_command(tool, args, work):
    env = os.environ.copy()
    # Promtool's own disposable storage stays inside our private temporary directory.
    env.update({'TMPDIR': str(work), 'TMP': str(work), 'TEMP': str(work)})
    result = subprocess.run([str(tool), *args], cwd=work, shell=False,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, errors='replace', timeout=60, check=False, env=env)
    if result.returncode:
        raise ValueError('Promtool command failed; no sensitivity result produced')
    return result.stdout


def execute_study(tool, work, expected_platform=None, archive_digest=None):
    """Reuse a caller-verified archive only when both its platform and pinned digest are supplied.

    The orchestration caller must have verified the archive in this same run.
    Existing executables without both values retain version-only provenance.
    """
    work = work.resolve(strict=True)
    if not work.is_dir() or work.is_relative_to(ROOT.parent):
        raise ValueError('Private temporary storage must be outside the repository')
    if (expected_platform is None) != (archive_digest is None):
        raise ValueError('Archive provenance requires both platform and pinned digest')
    if expected_platform is not None:
        family, sep, arch = expected_platform.partition('/')
        system = {'linux': 'Linux', 'windows': 'Windows'}.get(family)
        pinned = runner.DIGESTS.get((system, arch)) if sep else None
        if pinned is None or archive_digest != pinned:
            raise ValueError('Unsupported archive platform or unexpected pinned digest')
    initial = source_bytes()
    version = checked_command(tool, ['--version'], work)
    if not re.search(r'^promtool, version 3\.13\.1(?:\s|$)', version, re.MULTILINE):
        raise ValueError('Expected exact Promtool 3.13.1')
    platform_matches = re.findall(r'^\s*platform:\s*(linux|windows|darwin)/(amd64|arm64)\s*$', version, re.MULTILINE)
    if len(platform_matches) != 1:
        raise ValueError('Expected recognized Promtool platform label')
    tool_platform = '/'.join(platform_matches[0])
    if expected_platform is not None and tool_platform != expected_platform:
        raise ValueError('Fetched Promtool platform does not match the pinned archive')
    tool_info = {
        'name': 'promtool', 'version': runner.VERSION, 'reported_platform': tool_platform,
        'provenance': 'EXISTING_OPERATOR_TRUSTED_TOOL_VERSION_ONLY',
    }
    if archive_digest is not None:
        tool_info.update({'provenance': 'OFFICIAL_ARCHIVE_SHA256_VERIFIED_THIS_RUN',
                          'archive_sha256': archive_digest})
    contents = initial.copy()
    for age in (0, 120, 180):
        contents[f'freshness-{age}.rules.yml'] = variant(age, initial['freshness-60.rules.yml'])
    fixture, matrix = build_study()
    contents['sensitivity.test.yml'] = (json.dumps(fixture, indent=2) + '\n').encode()
    for name, data in contents.items():
        with (work / name).open('xb') as f:
            f.write(data)
    for name in fixture['rule_files']:
        runner.require_success(checked_command(tool, ['check', 'rules', name], work), rule_parser=True)
    runner.require_success(checked_command(tool, ['test', 'rules', 'sensitivity.test.yml'], work))
    if source_bytes() != initial or any((work / name).read_bytes() != data for name, data in contents.items()):
        raise ValueError('Comparison input changed during evaluation')
    return {
        'schema': 'homelab-synthetic-freshness-sensitivity-v1',
        'status': 'PASS_AGGREGATE_SYNTHETIC_EXPECTATIONS_ONLY',
        'tool': tool_info,
        'rule_parser_aggregate_success_count': len(fixture['rule_files']),
        'named_groups': len(fixture['tests']),
        'declared_firing_expectations': sum(len(g['alert_rule_test']) for g in fixture['tests']),
        'declared_sample_age_expectations': sum(len(g['promql_expr_test']) for g in fixture['tests']),
        'source_rule_hashes_unchanged': {name: sha(data) for name, data in initial.items()},
        'generated_comparison_hashes': {name: sha(data) for name, data in contents.items()},
        'matrix_from_collectively_passed_expectations': matrix,
        'per_evaluation_observations_exported': False,
        'live_telemetry_used': False,
        'real_alerts_or_notifications_sent': False,
        'operational_exercise_completed': False,
        'fs001_closed': False,
        'limits': 'Fixed fictional percentages and omission patterns only; not a tuning recommendation. '
                  'Absence of a warning is not evidence of healthy capacity or real recovery.',
    }


def main(argv=None):
    if sys.version_info < (3, 9):
        print('STOP: Python 3.9 or newer is required.', file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description='Offline fictional sensitivity matrix; no automatic downloads or deployment')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--promtool', type=Path, help='Existing trusted Promtool 3.13.1 executable')
    group.add_argument('--fetch-official', action='store_true',
                       help='Explicitly download and verify one pinned official archive in private temporary storage')
    args = parser.parse_args(argv)
    try:
        # Refuse source drift before any execution.
        source_bytes()
        tool = None
        if not args.fetch_official:
            candidate = args.promtool or shutil.which('promtool')
            if not candidate:
                raise ValueError('Existing trusted Promtool 3.13.1 is required; see fixed-runner setup')
            tool = Path(candidate).resolve(strict=True)
            if not tool.is_file():
                raise ValueError('Promtool must be a regular file')
        temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
        if temp_root.is_relative_to(ROOT.parent):
            raise ValueError('Private temporary storage must be outside the repository')
        with tempfile.TemporaryDirectory(prefix='homelab-sensitivity-', dir=temp_root) as name:
            work = Path(name)
            if args.fetch_official:
                system, machine = platform.system(), platform.machine()
                archive_digest = runner.archive_spec(system, machine)[2]
                expected_platform = runner.reported_platform(system, machine)
                tool_dir = work / 'official-tool'
                tool_dir.mkdir()
                # Output remains one JSON document; upstream archive verification is diagnostic.
                with redirect_stdout(sys.stderr):
                    tool = runner.fetch_official(tool_dir)
                result = execute_study(tool, work, expected_platform=expected_platform,
                                       archive_digest=archive_digest)
            else:
                result = execute_study(tool, work)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError, subprocess.SubprocessError, tarfile.TarError, zipfile.BadZipFile):
        # Avoid echoing raw paths, host information or tool output into evidence.
        print('STOP: sensitivity study did not complete successfully.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
