"""Portable, bounded runner for the fixed fictional storage fixtures.

Offline by default. Explicit --fetch-official downloads one pinned release
archive into a temporary directory, verifies the digest, and extracts only
promtool. It does not install software, start services or change PATH.
"""
import argparse
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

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


def evaluate(tool):
    verify_fixtures()
    version = run_tool(tool, ['--version'])
    if not re.search(r'^promtool, version 3\.13\.1(?:\s|$)', version, re.MULTILINE):
        raise ValueError('Expected exact promtool 3.13.1')
    run_tool(tool, ['check', 'rules', 'alert.rules.yml'])
    run_tool(tool, ['test', 'rules', 'alert.test.yml', 'triage-counterexamples.test.yml'])
    print('PASS: aggregate synthetic rule result only; 8 groups, 43 declared assertions.')
    print('No live data, device, notification, sustained recovery or operational closure verified.')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline synthetic rule test; does not install or start anything')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--promtool', type=Path, help='Explicit path to existing trusted promtool')
    group.add_argument('--fetch-official', action='store_true', help='Opt in to official release download, hash verification and private temporary extraction')
    args = parser.parse_args(argv)
    try:
        if args.fetch_official:
            # Refuse changes before spending bandwidth or running an executable.
            verify_fixtures()
            with tempfile.TemporaryDirectory(prefix='homelab-promtool-') as name:
                evaluate(fetch_official(Path(name)))
        else:
            candidate = args.promtool or shutil.which('promtool')
            if not candidate:
                raise ValueError('Promtool not found; supply --promtool or explicitly opt in to --fetch-official')
            tool = Path(candidate).resolve(strict=True)
            if not tool.is_file():
                raise ValueError('Promtool must be a regular file')
            print('Using existing trusted executable; archive provenance not verified by this run.')
            evaluate(tool)
    except ValueError as exc:
        print(f'STOP: {exc}', file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, tarfile.TarError, zipfile.BadZipFile) as exc:
        print(f'STOP: preparation or evaluation failed ({type(exc).__name__})', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
