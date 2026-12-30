"""Read back a bounded, unsigned synthetic report; no evaluation or network."""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from run_synthetic_capacity import DECLARED_COUNTS, DIGESTS, FIXTURE_DIGESTS, VERSION

MAX_BYTES = 16_384
PLATFORMS = {'linux-amd64': ('linux', 'amd64'), 'linux-arm64': ('linux', 'arm64'),
             'windows-amd64': ('windows', 'amd64')}
FALSE_FLAGS = {
    'per_assertion_observations_exported', 'live_telemetry_used',
    'real_alerts_or_notifications_sent', 'actual_host_impact_verified',
    'operational_exercise_completed', 'fs001_closed',
}
BASE_FIELDS = {
    'schema', 'status', 'completed_utc', 'tool', 'execution_platform',
    'fixture_sha256', 'rule_parser', 'unit_files', 'declared_groups',
    'declared_assertions', *FALSE_FLAGS,
}


def require(condition, label):
    if not condition:
        raise ValueError(f'Unexpected report field or value: {label}')


def object_keys(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), label)


def reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('Report contains duplicate JSON keys')
        out[key] = value
    return out


def equal_exact(value, expected):
    # JSON booleans are not integer counts, despite Python bool inheriting int.
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(value) == set(expected) and all(equal_exact(value[k], v) for k, v in expected.items())
    return value == expected


def read_report(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError('Report must be a regular file')
    with path.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError('Report size outside bounded range')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=reject_duplicates)


def verify_report(doc, platform_label, provenance):
    object_keys(doc, BASE_FIELDS, 'root')
    require(doc['schema'] == 'homelab-synthetic-capacity-verification-v1', 'schema')
    require(doc['status'] == 'PASS_AGGREGATE_SYNTHETIC_RULES_ONLY', 'status')
    require(type(doc['completed_utc']) is str and
            re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', doc['completed_utc']),
            'completed_utc')
    datetime.strptime(doc['completed_utc'], '%Y-%m-%dT%H:%M:%SZ')
    family, arch = PLATFORMS[platform_label]
    require(equal_exact(doc['execution_platform'], {
        'family': family, 'architecture': arch,
        'scope': 'PYTHON_REPORTED_ENVIRONMENT_NOT_PHYSICAL_HARDWARE',
    }), 'execution_platform')
    object_keys(doc['tool'], {'name', 'version', 'reported_platform', 'provenance'}, 'tool')
    tool = doc['tool']
    require(tool['name'] == 'promtool' and tool['version'] == VERSION and
            tool['reported_platform'] == f'{family}/{arch}', 'tool identity or reported platform')
    if provenance == 'official':
        expected = {'kind': 'OFFICIAL_ARCHIVE_SHA256_VERIFIED_THIS_RUN',
                    'archive_sha256': DIGESTS[(family.capitalize(), arch)]}
    else:
        expected = {'kind': 'EXISTING_OPERATOR_TRUSTED_TOOL_VERSION_ONLY'}
    require(equal_exact(tool['provenance'], expected), 'provenance')
    require(equal_exact(doc['fixture_sha256'], FIXTURE_DIGESTS), 'fixture_sha256')
    require(equal_exact(doc['rule_parser'], {'aggregate': 'SUCCESS', 'rules_found': 1}), 'rule_parser')
    expected_files = {name: {'aggregate': 'SUCCESS', **counts} for name, counts in DECLARED_COUNTS.items()}
    require(equal_exact(doc['unit_files'], expected_files), 'unit_files')
    require(equal_exact(doc['declared_groups'], 8) and equal_exact(doc['declared_assertions'], 43),
            'declared totals')
    require(all(doc[name] is False for name in FALSE_FLAGS), 'operational boundary flags')
    return {
        'status': 'PASS_UNSIGNED_REPORT_READBACK_ONLY',
        'platform': platform_label,
        'provenance': provenance,
        'declared_groups': 8,
        'declared_assertions': 43,
        'unit_file_aggregates': 2,
        'evaluation_repeated': False,
        'independent_proof': False,
        'physical_hardware_verified': False,
        'operational_closure': False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--platform', required=True, choices=PLATFORMS)
    parser.add_argument('--provenance', choices=('official', 'existing'), default='official')
    args = parser.parse_args(argv)
    try:
        result = verify_report(read_report(args.report), args.platform, args.provenance)
    except (ValueError, OSError, UnicodeError, RecursionError):
        print('STOP: unsigned report failed bounded schema, platform or evidence-scope checks.',
              file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
