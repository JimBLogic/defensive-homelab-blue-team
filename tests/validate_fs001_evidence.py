"""Validate a bounded fictional FS-001 evidence bundle offline; no telemetry.

This checks content hashes and one declared synthetic lifecycle. It is not a
Prometheus evaluator, proof of alert delivery, host health, authorship, or a
real incident closure. The input directory is never modified.
"""

import argparse
import hashlib
import json
import os
import re
import stat
from decimal import Decimal, InvalidOperation
from pathlib import Path


MAX_FILE_BYTES = 16_384
MAX_EVALUATIONS = 64
MAX_SAMPLE_AGE = 86_400
CASE_ID = 'FS-001-SYNTHETIC'
TARGET = 'synthetic-filesystem'
CLOCK = 'relative-seconds'
ALERT_NAME = 'SyntheticDiskCapacityLowFreshSample'
SCHEMA_PREFIX = 'homelab-fs001-'
ARTIFACTS = frozenset({'metrics.json', 'alerts.json', 'decision.json'})
FILES = ARTIFACTS | {'manifest.json'}
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
HEADER = {'schema', 'synthetic', 'case_id', 'target', 'clock'}
THRESHOLD_PERCENT = 15
DURATION_SECONDS = 120
EVALUATION_INTERVAL_SECONDS = 60
MAX_FRESH_AGE = 60
PASS_STATUS = 'PASS_SYNTHETIC_EVIDENCE_ONLY'
INCOMPLETE_STATUS = 'INCOMPLETE_SYNTHETIC_EVIDENCE'
REJECTED_STATUS = 'REJECTED_SYNTHETIC_EVIDENCE'
OPERATIONAL_FLAGS = (
    'live_verified', 'fs001_closed', 'operational_exercise_completed',
    'independent_proof', 'physical_hardware_verified',
    'notification_delivery_verified',
)
COMPLETE_REASONS = [
    'BEFORE_HEALTHY', 'SUSTAINED_LOW', 'FIRING_OBSERVED', 'ACKNOWLEDGED',
    'FRESH_RECOVERY', 'POST_RECOVERY_CONFIRMED',
]


class EvidenceError(ValueError):
    """A static rejection code; never includes untrusted path or input text."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def require(condition, code):
    # Deliberately not assert: validation must also run under python -O.
    if not condition:
        raise EvidenceError(code)


def exact_keys(value, expected, code):
    require(type(value) is dict and set(value) == expected, code)


def integer(value, minimum, maximum, code):
    require(type(value) is int and minimum <= value <= maximum, code)
    return value


def _reparse_or_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0)
        & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
    )


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode)


def _file_revision(info):
    # Compare like with like: repeated path observations or repeated fstat
    # observations preserve every available revision field, including ctime.
    return (*_identity(info), info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_nlink)


def _cross_view_revision(info, windows=None):
    # CPython Windows path stat/lstat retain creation time in deprecated
    # st_ctime, whereas fstat can expose FILE_BASIC_INFO.ChangeTime. Do not
    # compare these different meanings. Their common birth time, exact
    # volume/file identity, type/mode, size, mtime and link count still match.
    # https://github.com/python/cpython/issues/157671
    if windows is None:
        windows = os.name == 'nt'
    if windows:
        birth = getattr(info, 'st_birthtime_ns', info.st_ctime_ns)
        return (*_identity(info), info.st_size, info.st_mtime_ns, birth, info.st_nlink)
    return _file_revision(info)


class BundleReader:
    """Fixed local files only, bounded reads and revision checks.

    Linux pins a directory descriptor and rejects symlinks at open. Windows
    also rejects reparse points and compares file identity before reading.
    No cross-platform promise against a hostile concurrent filesystem agent.
    """

    def __init__(self, root):
        original = Path(root)
        # On Windows a UNC/device path is not a local offline input. Paths
        # supplied inside manifest.json are never passed to the filesystem.
        if os.name == 'nt':
            require(not original.drive.startswith('\\\\') and
                    not (original.drive and not original.is_absolute()), 'BUNDLE_PATH')
        self.root = Path(os.path.abspath(original))
        self.fd = None
        self.root_identity = None
        self.revisions = {}
        self.handles = {}

    def __enter__(self):
        try:
            # Never resolve through a symlink, junction or other reparse point.
            for path in [*reversed(self.root.parents), self.root]:
                info = path.lstat()
                require(stat.S_ISDIR(info.st_mode) and not _reparse_or_link(info),
                        'BUNDLE_PATH')
            require(os.name != 'nt' or info.st_ino != 0, 'BUNDLE_PATH')
            self.root_identity = _identity(info)
            if os.open in os.supports_dir_fd and hasattr(os, 'O_DIRECTORY'):
                self.fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY |
                                  getattr(os, 'O_NOFOLLOW', 0))
                require(_identity(os.fstat(self.fd)) == self.root_identity,
                        'BUNDLE_CHANGED')
            self._check_layout()
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        for fd, _ in self.handles.values():
            os.close(fd)
        self.handles.clear()
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __exit__(self, *_):
        self.close()

    def _check_root(self):
        info = self.root.lstat()
        require(not _reparse_or_link(info) and _identity(info) == self.root_identity,
                'BUNDLE_CHANGED')

    def _check_layout(self):
        self._check_root()
        location = self.fd if self.fd is not None and os.scandir in os.supports_fd else self.root
        found = set()
        with os.scandir(location) as entries:
            for entry in entries:
                # Reject extras/case aliases immediately, without unbounded
                # enumeration or recursive reads.
                require(entry.name in FILES and entry.name not in found,
                        'BUNDLE_LAYOUT')
                found.add(entry.name)
        require(found == FILES, 'BUNDLE_LAYOUT')

    def _lstat(self, name):
        if self.fd is not None:
            return os.stat(name, dir_fd=self.fd, follow_symlinks=False)
        return (self.root / name).lstat()

    @staticmethod
    def _check_regular(info):
        require(stat.S_ISREG(info.st_mode) and not _reparse_or_link(info)
                and info.st_nlink == 1 and (os.name != 'nt' or info.st_ino != 0),
                'ARTIFACT_TYPE')
        require(0 < info.st_size <= MAX_FILE_BYTES, 'ARTIFACT_SIZE')

    def read(self, name):
        require(name in FILES and name not in self.revisions, 'BUNDLE_LAYOUT')
        self._check_root()
        before = self._lstat(name)
        self._check_regular(before)
        flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                 getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        if self.fd is not None:
            fd = os.open(name, flags, dir_fd=self.fd)
        else:
            fd = os.open(self.root / name, flags)
        kept = False
        try:
            opened = os.fstat(fd)
            self._check_regular(opened)
            require(_cross_view_revision(before) == _cross_view_revision(opened),
                    'ARTIFACT_CHANGED')
            with os.fdopen(fd, 'rb', closefd=False) as stream:
                raw = stream.read(MAX_FILE_BYTES + 1)
            require(len(raw) == opened.st_size and 0 < len(raw) <= MAX_FILE_BYTES,
                    'ARTIFACT_CHANGED')
            require(_file_revision(os.fstat(fd)) == _file_revision(opened),
                    'ARTIFACT_CHANGED')
            end = self._lstat(name)
            require(not _reparse_or_link(end) and _file_revision(end) == _file_revision(before),
                    'ARTIFACT_CHANGED')
            self.revisions[name] = _file_revision(end)
            # Keep at most the four allowlisted handles until finish. This
            # preserves same-handle metadata-change checks after the read,
            # even on Windows where path ctime is still creation time.
            self.handles[name] = (fd, _file_revision(opened))
            kept = True
            return raw
        finally:
            if not kept:
                os.close(fd)

    def finish(self):
        self._check_layout()
        require(set(self.revisions) == FILES and set(self.handles) == FILES, 'BUNDLE_LAYOUT')
        for name, revision in self.revisions.items():
            info = self._lstat(name)
            fd, handle_revision = self.handles[name]
            opened = os.fstat(fd)
            require(not _reparse_or_link(info) and _file_revision(info) == revision and
                    _file_revision(opened) == handle_revision and
                    _cross_view_revision(info) == _cross_view_revision(opened),
                    'ARTIFACT_CHANGED')


def _reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'JSON_INVALID')
        out[key] = value
    return out


def _bounded_int(text):
    require(len(text) <= 12, 'JSON_INVALID')
    return int(text)


def _bounded_decimal(text):
    require(len(text) <= 32, 'JSON_INVALID')
    value = Decimal(text)
    # Keep the numeric domain bounded and preserve exact threshold comparisons
    # rather than rounding a JSON value such as 14.999999999999999 to 15.
    require(value.is_finite() and -24 <= value.as_tuple().exponent <= 12,
            'JSON_INVALID')
    return value


def _reject_constant(_):
    raise EvidenceError('JSON_INVALID')


def _json(raw):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_reject_duplicates,
                          parse_int=_bounded_int, parse_float=_bounded_decimal,
                          parse_constant=_reject_constant)
    except EvidenceError:
        raise
    except (ValueError, UnicodeError, InvalidOperation, RecursionError, OverflowError):
        raise EvidenceError('JSON_INVALID') from None


def _common(value, schema, fields, code, clock=True):
    expected = HEADER | fields if clock else (HEADER - {'clock'}) | fields
    exact_keys(value, expected, code)
    require(value['schema'] == SCHEMA_PREFIX + schema + '-v1' and
            value['synthetic'] is True and value['case_id'] == CASE_ID and
            value['target'] == TARGET, code)
    if clock:
        require(value['clock'] == CLOCK, code)


def _manifest(doc):
    _common(doc, 'manifest', {'artifacts'}, 'MANIFEST_SCHEMA', clock=False)
    items = doc['artifacts']
    require(type(items) is list and len(items) == len(ARTIFACTS), 'MANIFEST_SCHEMA')
    result = {}
    for item in items:
        exact_keys(item, {'path', 'bytes', 'sha256'}, 'MANIFEST_SCHEMA')
        name = item['path']
        require(type(name) is str and name in ARTIFACTS and name not in result,
                'MANIFEST_PATH')
        integer(item['bytes'], 1, MAX_FILE_BYTES, 'MANIFEST_SCHEMA')
        digest = item['sha256']
        require(type(digest) is str and HEX64.fullmatch(digest), 'MANIFEST_SCHEMA')
        result[name] = item
    require(set(result) == ARTIFACTS, 'MANIFEST_SCHEMA')
    return result


def _metric_value(value):
    require(type(value) in (int, Decimal) and 0 <= value <= 100,
            'METRIC_VALUE')
    return value


def _metrics(doc):
    _common(doc, 'metrics', {'unit', 'samples'}, 'METRIC_SCHEMA')
    require(doc['unit'] == 'percent', 'METRIC_SCHEMA')
    samples = doc['samples']
    require(type(samples) is list and 1 <= len(samples) <= MAX_EVALUATIONS,
            'METRIC_SCHEMA')
    previous_source = None
    previous_value = None
    for index, row in enumerate(samples):
        exact_keys(row, {'t_seconds', 'observation', 'available_percent',
                         'sample_age_seconds'}, 'METRIC_SCHEMA')
        t = row['t_seconds']
        require(type(t) is int and t == index * EVALUATION_INTERVAL_SECONDS,
                'METRIC_TIME')
        obs = row['observation']
        require(type(obs) is str and obs in ('fresh', 'missing', 'stale'),
                'METRIC_SCHEMA')
        age, value = row['sample_age_seconds'], row['available_percent']
        if obs == 'missing':
            require(age is None and value is None, 'METRIC_VALUE')
            continue
        value = _metric_value(value)
        if obs == 'fresh':
            integer(age, 0, MAX_FRESH_AGE, 'METRIC_AGE')
        else:
            integer(age, MAX_FRESH_AGE + 1, MAX_SAMPLE_AGE, 'METRIC_AGE')
        source = t - age
        require(source >= 0, 'METRIC_SOURCE_TIME')
        if previous_source is not None:
            require(source >= previous_source and
                    (source != previous_source or value == previous_value),
                    'METRIC_SOURCE_TIME')
        previous_source, previous_value = source, value
    return samples


def _derive_evaluations(samples):
    result = []
    low_since = None
    prior = 'inactive'
    for row in samples:
        t = row['t_seconds']
        if row['observation'] != 'fresh':
            state = 'unknown'
            low_since = None
        elif row['available_percent'] < THRESHOLD_PERCENT:
            if low_since is None:
                low_since = t
            state = 'firing' if t - low_since >= DURATION_SECONDS else 'pending'
        else:
            state = 'inactive'
            low_since = None
        if state == 'firing' and prior != 'firing':
            transition = 'firing'
        elif state == 'inactive' and prior == 'firing':
            transition = 'resolved'
        else:
            # Missing/stale observations reset evidence, not prove recovery.
            transition = 'none'
        result.append({'t_seconds': t, 'state': state, 'transition': transition})
        prior = state
    return result


def _alerts(doc, samples):
    _common(doc, 'alerts', {'alert_name', 'evaluations'}, 'ALERT_SCHEMA')
    require(doc['alert_name'] == ALERT_NAME, 'ALERT_SCHEMA')
    submitted = doc['evaluations']
    require(type(submitted) is list and len(submitted) == len(samples), 'ALERT_SCHEMA')
    expected = _derive_evaluations(samples)
    for actual, expected_row in zip(submitted, expected):
        exact_keys(actual, {'t_seconds', 'state', 'transition'}, 'ALERT_SCHEMA')
        require(type(actual['t_seconds']) is int and actual == expected_row,
                'ALERT_SEMANTICS')
    return expected


def _healthy(sample):
    return sample['observation'] == 'fresh' and sample['available_percent'] >= THRESHOLD_PERCENT


def _decision(doc, samples, evaluations):
    _common(doc, 'decision', {
        'threshold_percent', 'duration_seconds', 'evaluation_interval_seconds',
        'max_sample_age_seconds', 'acknowledged_at_seconds', 'recovered_at_seconds',
        'classification', 'disposition', 'reason_codes',
    }, 'DECISION_SCHEMA')
    for key, value in {
        'threshold_percent': THRESHOLD_PERCENT, 'duration_seconds': DURATION_SECONDS,
        'evaluation_interval_seconds': EVALUATION_INTERVAL_SECONDS,
        'max_sample_age_seconds': MAX_FRESH_AGE,
    }.items():
        require(type(doc[key]) is int and doc[key] == value, 'DECISION_POLICY')
    fires = [row['t_seconds'] for row in evaluations if row['transition'] == 'firing']
    resolves = [row['t_seconds'] for row in evaluations if row['transition'] == 'resolved']
    require(len(fires) <= 1 and len(resolves) <= 1, 'DECISION_MULTIPLE_CYCLES')
    classification = 'CAPACITY_WARNING' if fires else 'INCONCLUSIVE'
    require(doc['classification'] == classification, 'DECISION_CLASSIFICATION')
    ack = doc['acknowledged_at_seconds']
    recovery = doc['recovered_at_seconds']
    end = evaluations[-1]['t_seconds']
    if ack is not None:
        integer(ack, 0, end, 'DECISION_CHRONOLOGY')
        require(bool(fires) and fires[0] < ack and
                evaluations[ack // EVALUATION_INTERVAL_SECONDS]['state'] == 'firing' and
                (not resolves or ack < resolves[0]), 'DECISION_CHRONOLOGY')
    if recovery is not None:
        integer(recovery, 0, end, 'DECISION_CHRONOLOGY')
        require(bool(resolves) and recovery == resolves[0] and
                (ack is None or ack < recovery), 'DECISION_CHRONOLOGY')
    missing = sum(row['observation'] == 'missing' for row in samples)
    stale = sum(row['observation'] == 'stale' for row in samples)
    after_recovery = [row for row in samples if recovery is not None and row['t_seconds'] > recovery]
    corroborated = False
    if recovery is not None and after_recovery and all(_healthy(row) for row in after_recovery):
        recovery_sample = samples[recovery // EVALUATION_INTERVAL_SECONDS]
        recovery_source = recovery - recovery_sample['sample_age_seconds']
        # A later evaluation can legally reuse a fresh-enough sample. That
        # does not independently corroborate recovery: require a newer
        # source timestamp, with every later observation still healthy.
        corroborated = any(row['t_seconds'] - row['sample_age_seconds'] > recovery_source
                           for row in after_recovery)
    complete = bool(_healthy(samples[0]) and fires and ack is not None and recovery is not None
                    and corroborated and missing == 0 and stale == 0)
    disposition = 'SYNTHETIC_RESOLVED' if complete else 'INCOMPLETE_EVIDENCE'
    reasons = list(COMPLETE_REASONS if complete else ['INCOMPLETE_EVIDENCE'])
    if not complete:
        if missing:
            reasons.append('MISSING_METRIC')
        if stale:
            reasons.append('STALE_METRIC')
    require(doc['disposition'] == disposition and doc['reason_codes'] == reasons,
            'DECISION_DISPOSITION')
    return {
        'status': PASS_STATUS if complete else INCOMPLETE_STATUS,
        'classification': classification,
        'disposition': disposition,
        'reason_codes': reasons,
        'evaluations': len(evaluations),
        'unknown_evaluations': missing + stale,
        'firing_events': len(fires),
        'resolved_events': len(resolves),
        'acknowledged_at_seconds': ack,
        'recovered_at_seconds': recovery,
    }


def _base_result(anchor_supplied, hashes_verified, accepted=False):
    return {
        'synthetic': True,
        **dict.fromkeys(OPERATIONAL_FLAGS, False),
        'artifact_hashes_verified': hashes_verified,
        'manifest_digest_match': True if anchor_supplied and accepted else None,
    }


def validate_bundle(path, expected_manifest_sha256=None):
    """Return a validated synthetic result or raise a static EvidenceError."""
    supplied = expected_manifest_sha256 is not None
    if supplied:
        require(type(expected_manifest_sha256) is str and
                HEX64.fullmatch(expected_manifest_sha256), 'MANIFEST_ANCHOR_FORMAT')
    try:
        with BundleReader(path) as reader:
            raw_manifest = reader.read('manifest.json')
            digest = hashlib.sha256(raw_manifest).hexdigest()
            require(not supplied or digest == expected_manifest_sha256,
                    'MANIFEST_ANCHOR_MISMATCH')
            manifest = _manifest(_json(raw_manifest))
            docs = {}
            for name in sorted(ARTIFACTS):
                raw = reader.read(name)
                declared = manifest[name]
                require(len(raw) == declared['bytes'] and
                        hashlib.sha256(raw).hexdigest() == declared['sha256'],
                        'ARTIFACT_HASH_MISMATCH')
                docs[name] = _json(raw)
            samples = _metrics(docs['metrics.json'])
            evaluations = _alerts(docs['alerts.json'], samples)
            result = _decision(docs['decision.json'], samples, evaluations)
            reader.finish()
    except EvidenceError:
        raise
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError, OverflowError):
        raise EvidenceError('BUNDLE_UNREADABLE') from None
    return {**_base_result(supplied, len(ARTIFACTS), True),
            'manifest_sha256': digest, **result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--expected-manifest-sha256', metavar='HEX')
    args = parser.parse_args(argv)
    try:
        result = validate_bundle(args.bundle, args.expected_manifest_sha256)
    except EvidenceError as exc:
        result = {**_base_result(args.expected_manifest_sha256 is not None, None),
                  'status': REJECTED_STATUS, 'error_code': exc.code}
        if exc.code == 'MANIFEST_ANCHOR_MISMATCH':
            result['manifest_digest_match'] = False
        print(json.dumps(result, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == PASS_STATUS else 2


if __name__ == '__main__':
    raise SystemExit(main())
