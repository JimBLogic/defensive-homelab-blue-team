"""Portable, bounded runner for the fixed fictional storage fixtures.

Offline by default. Explicit --fetch-official downloads one pinned release
archive into a temporary directory, verifies the digest, and extracts only
promtool. It does not install software, start services or change PATH.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PureWindowsPath
from datetime import datetime, timezone

VERSION = '3.13.1'
DIGESTS = {
    ('Linux', 'amd64'): '962b812371aff838d152b6ff2d56fdb7a6396f5542f48ebf73421b9721f0d103',
    ('Linux', 'arm64'): 'fbd8e5e0f6ad2e7d053e717739186caee4fd0cab2cf9335bfc86c292fe2a2bfe',
    ('Windows', 'amd64'): '5409abdcac847984ab7869d7814e6e8cff65b4411d62e7477b960b92eadfa08a',
}
FIXTURE_DIGESTS = {
    'alert.rules.yml': '2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9',
    'alert.test.yml': '42d7f06689ec4b3cba9fb18eb8dfc309d634d48bd1170b421c0e9bbb3de42bca',
    'triage-counterexamples.test.yml': 'bfe72187a1d62fe8effb029b47d941f0e04a2093ece5562398524a8ef14a8628',
}
DECLARED_COUNTS = {
    'alert.test.yml': {'groups': 4, 'assertions': 20},
    'triage-counterexamples.test.yml': {'groups': 4, 'assertions': 23},
}
LIMIT = 240 * 1024 * 1024
FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'synthetic-capacity'
ALLOWED = {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}


def archive_spec(system, machine):
    arch = {'x86_64': 'amd64', 'amd64': 'amd64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(machine.lower())
    if (system, arch) not in DIGESTS:
        raise ValueError('No pinned official archive for this platform')
    stem = f'prometheus-{VERSION}.{system.lower()}-{arch}'
    filename = stem + ('.zip' if system == 'Windows' else '.tar.gz')
    member = stem + ('/promtool.exe' if system == 'Windows' else '/promtool')
    return filename, member, DIGESTS[(system, arch)]


def digest(path):
    if path.stat().st_size > LIMIT:
        raise ValueError('Input exceeded bounded size')
    h = hashlib.sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def copy_bounded(src, dst, deadline=None):
    total = 0
    while True:
        if deadline is not None and time.monotonic() > deadline:
            raise ValueError('Download exceeded bounded duration')
        chunk = src.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > LIMIT:
            raise ValueError('Input exceeded bounded size')
        dst.write(chunk)
    if not total:
        raise ValueError('Empty input')


def extract_verified(archive, member, expected, target):
    if digest(archive) != expected:
        raise ValueError('Official archive SHA-256 mismatch; refusing extraction')
    if archive.name.endswith('.zip'):
        with zipfile.ZipFile(archive) as z:
            matches = [i for i in z.infolist() if i.filename == member]
            if (len(matches) != 1 or matches[0].is_dir() or matches[0].file_size > LIMIT
                    or ((matches[0].external_attr >> 16) & 0o170000) == 0o120000):
                raise ValueError('Unexpected ZIP promtool member')
            with z.open(matches[0]) as src, target.open('xb') as dst:
                copy_bounded(src, dst)
    else:
        with tarfile.open(archive, 'r:gz') as t:
            matches = [i for i in t.getmembers() if i.name == member]
            if len(matches) != 1 or not matches[0].isfile() or matches[0].size > LIMIT:
                raise ValueError('Unexpected tar promtool member')
            with t.extractfile(matches[0]) as src, target.open('xb') as dst:
                copy_bounded(src, dst)
    if os.name != 'nt':
        target.chmod(0o700)
    return target


def secure_url(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or parts.hostname not in ALLOWED or parts.username or parts.password or parts.port not in (None, 443):
        raise ValueError('Unexpected official release URL')
    return url


class OfficialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, secure_url(newurl))


def fetch_official(work):
    filename, member, expected = archive_spec(platform.system(), platform.machine())
    url = secure_url(f'https://github.com/prometheus/prometheus/releases/download/v{VERSION}/{filename}')
    archive = work / filename
    opener = urllib.request.build_opener(OfficialRedirect())
    deadline = time.monotonic() + 180
    with opener.open(url, timeout=30) as src, archive.open('xb') as dst:
        secure_url(src.geturl())
        copy_bounded(src, dst, deadline)
    tool = extract_verified(archive, member, expected, work / Path(member).name)
    print(f'Verified official archive {filename}: SHA-256 {expected}')
    return tool


def verify_fixtures():
    for name, expected in FIXTURE_DIGESTS.items():
        path = FIXTURE / name
        if path.is_symlink() or not path.is_file() or digest(path) != expected:
            raise ValueError(f'Fixed synthetic fixture differs: {name}; re-review before executing')
        print(f'Verified synthetic file {name}: SHA-256 {expected}')


def run_tool(tool, args):
    result = subprocess.run([str(tool), *args], cwd=FIXTURE, shell=False,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True,
                            errors='replace', timeout=60, check=False)
    print(result.stdout, end='')
    if result.stderr:
        print(result.stderr, end='', file=sys.stderr)
    if result.returncode:
        raise ValueError(f'Promtool exited {result.returncode}')
    return result.stdout


def require_success(output, *, rule_parser=False):
    """Require the actual Promtool aggregate success marker, not only exit zero."""
    marker = r'^\s*SUCCESS: 1 rules found\s*$' if rule_parser else r'^\s*SUCCESS\s*$'
    if (len(re.findall(marker, output, re.MULTILINE)) != 1
            or re.search(r'^\s*FAILED\b', output, re.MULTILINE)):
        raise ValueError('Expected Promtool aggregate SUCCESS marker was absent or ambiguous')


def evaluate(tool, expected_platform=None):
    verify_fixtures()
    version = run_tool(tool, ['--version'])
    if not re.search(r'^promtool, version 3\.13\.1(?:\s|$)', version, re.MULTILINE):
        raise ValueError('Expected exact promtool 3.13.1')
    platform_matches = re.findall(r'^\s*platform:\s*(linux|windows|darwin)/(amd64|arm64)\s*$',
                                  version, re.MULTILINE)
    tool_platform = '/'.join(platform_matches[0]) if len(platform_matches) == 1 else None
    if expected_platform is not None and tool_platform != expected_platform:
        raise ValueError('Fetched promtool platform does not match the pinned archive platform')
    checked = run_tool(tool, ['check', 'rules', 'alert.rules.yml'])
    require_success(checked, rule_parser=True)
    file_results = {}
    for filename, counts in DECLARED_COUNTS.items():
        result = run_tool(tool, ['test', 'rules', filename])
        require_success(result)
        file_results[filename] = {'aggregate': 'SUCCESS', **counts}
    # The report must attest to the same pinned fixture bytes at completion.
    verify_fixtures()
    return {'version': VERSION, 'tool_platform': tool_platform, 'files': file_results}


def validate_windows_report_path(path):
    """Reject nonlocal/device/stream paths lexically, before filesystem resolution."""
    path = PureWindowsPath(path)
    if not re.fullmatch(r'[A-Za-z]:', path.drive) or not path.is_absolute():
        raise ValueError('Windows report must use an absolute local drive path; UNC/device paths are rejected')
    for part in path.parts[1:]:
        item = PureWindowsPath(part)
        if (item.is_reserved() or part.endswith((' ', '.'))
                or any(c in '<>:"|?*' or ord(c) < 32 for c in part)):
            raise ValueError('Windows report path contains a reserved name, alternate stream or invalid component')


def reported_platform(system, machine):
    family = {'Linux': 'linux', 'Windows': 'windows', 'Darwin': 'darwin'}.get(system)
    arch = {'x86_64': 'amd64', 'amd64': 'amd64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(machine.lower())
    return f'{family}/{arch}' if family and arch else None


def report_target(path):
    if isinstance(path, PureWindowsPath):
        validate_windows_report_path(path)
    if not path.is_absolute() or path.suffix.lower() != '.json' or '..' in path.parts:
        raise ValueError('Report must be a new absolute .json path outside the repository')
    repo = Path(__file__).resolve().parents[1]
    if path.is_relative_to(repo):
        raise ValueError('Report parent must exist outside the repository')
    junction = getattr(os.path, 'isjunction', lambda _: False)
    # Inspect ancestors from root toward the target before resolving any links.
    for part in [*reversed(path.parents), path]:
        if part.is_symlink() or junction(part):
            raise ValueError('Report path must not use a symbolic link or junction')
        if isinstance(part, PureWindowsPath):
            try:
                attributes = part.lstat().st_file_attributes
            except FileNotFoundError:
                continue
            except AttributeError as exc:
                raise ValueError('Windows report requires reparse-point detection support') from exc
            if attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError('Windows report path must not use a reparse point')
    parent = path.parent.resolve(strict=True)
    target = parent / path.name
    if not parent.is_dir() or target.is_relative_to(repo):
        raise ValueError('Report parent must exist outside the repository')
    if target.exists() or target.is_symlink():
        raise ValueError('Report already exists; refusing overwrite')
    return target


def report_payload(result, archive_digest):
    execution = reported_platform(platform.system(), platform.machine())
    if not execution or not result['tool_platform']:
        raise ValueError('Report requires recognized tool and execution platform labels')
    system, arch = execution.split('/')
    source = {'kind': 'EXISTING_OPERATOR_TRUSTED_TOOL_VERSION_ONLY'}
    if archive_digest is not None:
        if result['tool_platform'] != execution:
            raise ValueError('Fetched promtool platform does not match the pinned archive platform')
        source = {'kind': 'OFFICIAL_ARCHIVE_SHA256_VERIFIED_THIS_RUN',
                  'archive_sha256': archive_digest}
    return {
        'schema': 'homelab-synthetic-capacity-verification-v1',
        'status': 'PASS_AGGREGATE_SYNTHETIC_RULES_ONLY',
        'completed_utc': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
        'tool': {'name': 'promtool', 'version': result['version'],
                 'reported_platform': result['tool_platform'], 'provenance': source},
        'execution_platform': {'family': system, 'architecture': arch,
                               'scope': 'PYTHON_REPORTED_ENVIRONMENT_NOT_PHYSICAL_HARDWARE'},
        'fixture_sha256': FIXTURE_DIGESTS,
        'rule_parser': {'aggregate': 'SUCCESS', 'rules_found': 1},
        'unit_files': result['files'],
        'declared_groups': 8,
        'declared_assertions': 43,
        'per_assertion_observations_exported': False,
        'live_telemetry_used': False,
        'real_alerts_or_notifications_sent': False,
        'actual_host_impact_verified': False,
        'operational_exercise_completed': False,
        'fs001_closed': False,
    }


def write_report(path, payload):
    target = report_target(path)
    data = (json.dumps(payload, indent=2, sort_keys=True) + '\n').encode('utf-8')
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(target, flags, 0o600)
    # Exclusive creation preserves any existing artifact, including race-time creation.
    identity = os.fstat(fd)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        # Remove only this incomplete output, not a file substituted by another process.
        try:
            current = target.lstat()
            if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                target.unlink()
        except OSError:
            pass
        raise


def main(argv=None):
    if sys.version_info < (3, 9):
        print('STOP: Python 3.9 or newer is required for this portable runner.', file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description='Offline synthetic rule test; does not install or start anything')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--promtool', type=Path, help='Explicit path to existing trusted promtool')
    group.add_argument('--fetch-official', action='store_true', help='Opt in to official release download, hash verification and private temporary extraction')
    parser.add_argument('--report', type=Path, help='New absolute .json path outside the repository; written only on aggregate success')
    args = parser.parse_args(argv)
    try:
        if args.report is not None:
            report_target(args.report)
        archive_digest = None
        if args.fetch_official:
            # Refuse changes before spending bandwidth or running an executable.
            verify_fixtures()
            system, machine = platform.system(), platform.machine()
            archive_digest = archive_spec(system, machine)[2]
            expected_platform = reported_platform(system, machine)
            with tempfile.TemporaryDirectory(prefix='homelab-promtool-') as name:
                result = evaluate(fetch_official(Path(name)), expected_platform=expected_platform)
        else:
            candidate = args.promtool or shutil.which('promtool')
            if not candidate:
                raise ValueError('Promtool not found; supply --promtool or explicitly opt in to --fetch-official')
            tool = Path(candidate).resolve(strict=True)
            if not tool.is_file():
                raise ValueError('Promtool must be a regular file')
            print('Using existing trusted executable; archive provenance not verified by this run.')
            result = evaluate(tool)
        if args.report is not None:
            write_report(args.report, report_payload(result, archive_digest))
            print('Wrote sanitized synthetic aggregate verification report.')
        print('PASS: aggregate synthetic rule result only; 8 groups, 43 declared assertions.')
        print('No live data, device, notification, sustained recovery or operational closure verified.')
    except ValueError as exc:
        print(f'STOP: {exc}', file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, tarfile.TarError, zipfile.BadZipFile) as exc:
        print(f'STOP: preparation or evaluation failed ({type(exc).__name__})', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
