"""Evaluate only the separate, fictional sample-freshness comparison."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import run_synthetic_capacity as baseline

FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'synthetic-capacity-freshness'
FIXTURE_DIGESTS = {
    'freshness.rules.yml': '60a520b877d42eb5309dff515d63386e168c5892e150541d0267cb7781691268',
    'freshness.test.yml': 'd5d45a9216c8b376822d461be3b5634a76647b91d1ac5e40809d310bca5a7038',
}


def verify_inputs():
    # Keep the existing case's fixtures unchanged too, not only its shared rule.
    baseline.verify_fixtures()
    for name, expected in FIXTURE_DIGESTS.items():
        path = FIXTURE / name
        if path.is_symlink() or not path.is_file() or baseline.digest(path) != expected:
            raise ValueError(f'Fixed freshness fixture differs: {name}; re-review before executing')
        print(f'Verified fictional file {name}: SHA-256 {expected}')


def run_tool(tool, args):
    p = subprocess.run([str(tool), *args], cwd=FIXTURE, shell=False,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       errors='replace', timeout=60, check=False)
    print(p.stdout, end='')
    if p.stderr:
        print(p.stderr, end='', file=sys.stderr)
    if p.returncode:
        raise ValueError(f'Promtool exited {p.returncode}')
    return p.stdout


def evaluate(tool, expected_platform=None):
    verify_inputs()
    version = run_tool(tool, ['--version'])
    if not re.search(r'^promtool, version 3\.13\.1(?:\s|$)', version, re.MULTILINE):
        raise ValueError('Expected exact Promtool 3.13.1')
    labels = re.findall(r'^\s*platform:\s*(linux|windows|darwin)/(amd64|arm64)\s*$', version, re.MULTILINE)
    if expected_platform and (len(labels) != 1 or '/'.join(labels[0]) != expected_platform):
        raise ValueError('Fetched Promtool platform differs from pinned archive platform')
    for rule in ('../synthetic-capacity/alert.rules.yml', 'freshness.rules.yml'):
        baseline.require_success(run_tool(tool, ['check', 'rules', rule]), rule_parser=True)
    baseline.require_success(run_tool(tool, ['test', 'rules', 'freshness.test.yml']))
    verify_inputs()
    print('PASS: aggregate fictional rule comparison; 5 groups, 42 alert expectations, 27 query expectations (69 declared).')
    print('No host data, live alert, operational tuning, improved detection, or recovery verified.')



def sensitivity(tool, expected_platform=None, archive_digest=None):
    """Optional research step with the same already prepared executable."""
    import run_freshness_sensitivity as study

    with tempfile.TemporaryDirectory(prefix='homelab-sensitivity-') as name:
        result = study.execute_study(tool, Path(name), expected_platform=expected_platform,
                                     archive_digest=archive_digest)
    print(json.dumps(result, indent=2, sort_keys=True))
    print('PASS: separate fixed sensitivity matrix (25 cells, 209 declared expectations).')


def main(argv=None):
    if sys.version_info < (3, 9):
        print('STOP: Python 3.9 or newer is required.', file=sys.stderr)
        return 2
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group()
    source.add_argument('--promtool', type=Path, help='Explicit existing trusted Promtool 3.13.1')
    source.add_argument('--fetch-official', action='store_true', help='Opt in to the pinned official download')
    p.add_argument('--sensitivity', action='store_true', help='Also run the separate bounded 25-cell synthetic matrix using the same prepared tool')
    args = p.parse_args(argv)
    try:
        verify_inputs()
        if args.fetch_official:
            system, machine = baseline.platform.system(), baseline.platform.machine()
            expected = baseline.reported_platform(system, machine)
            archive_digest = baseline.archive_spec(system, machine)[2]
            with tempfile.TemporaryDirectory(prefix='homelab-freshness-') as name:
                tool = baseline.fetch_official(Path(name))
                evaluate(tool, expected_platform=expected)
                if args.sensitivity:
                    sensitivity(tool, expected_platform=expected, archive_digest=archive_digest)
        else:
            tool = args.promtool or shutil.which('promtool')
            if not tool:
                raise ValueError('Promtool not found; supply --promtool or explicitly opt in to --fetch-official')
            tool = Path(tool).resolve(strict=True)
            if not tool.is_file():
                raise ValueError('Promtool must be a regular file')
            print('Using existing trusted executable; archive provenance not verified by this run.')
            evaluate(tool)
            if args.sensitivity:
                sensitivity(tool)
    except ValueError as exc:
        print(f'STOP: {exc}', file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, baseline.tarfile.TarError, baseline.zipfile.BadZipFile) as exc:
        print(f'STOP: preparation or evaluation failed ({type(exc).__name__})', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
