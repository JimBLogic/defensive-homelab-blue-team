"""Run four clearly fictional evidence-pack examples; never collect live data."""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


TESTS = Path(__file__).resolve().parent
VALIDATOR = TESTS / "validate_fs001_evidence.py"
FIXTURE = TESTS / "fixtures" / "fs001-evidence"
ARTIFACTS = ("metrics.json", "alerts.json", "decision.json")
FILES = ("manifest.json", *ARTIFACTS)
MAX_FILE_BYTES = 16_384
REVIEWED_MANIFEST_SHA256 = "6826ff82bfdba6f4501b792b82dfb6b51e94eb11343480ef7610bdc666c1c997"
STATUS = {
    0: "PASS_SYNTHETIC_EVIDENCE_ONLY",
    1: "REJECTED_SYNTHETIC_EVIDENCE",
    2: "INCOMPLETE_SYNTHETIC_EVIDENCE",
}
FALSE_FLAGS = (
    "live_verified", "fs001_closed", "operational_exercise_completed",
    "independent_proof", "physical_hardware_verified",
    "notification_delivery_verified",
)
TIMEOUT_SECONDS = 10


def _link_or_reparse(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def _revision(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)


def _require_layout(folder):
    # All directories and all direct file names must match the reviewed
    # local layout; no symlink/junction or extra entry is accepted.
    for directory in [*reversed(folder.parents), folder]:
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or _link_or_reparse(info):
            raise ValueError("Unsafe fixture directory")
    if set(entry.name for entry in folder.iterdir()) != set(FILES):
        raise ValueError("Unexpected fixture layout")
    # Inspect all four entries before opening even the manifest.
    for name in FILES:
        _require_regular((folder / name).lstat())


def _require_regular(info):
    if (not stat.S_ISREG(info.st_mode) or _link_or_reparse(info)
            or info.st_nlink != 1 or not 0 < info.st_size < MAX_FILE_BYTES):
        raise ValueError("Unsafe fixture file")


def read_local_file(folder, name):
    """Fixed local file names, bounded binary reads, no link traversal."""
    if name not in FILES:
        raise ValueError("Unexpected fixture filename")
    path = folder / name
    before = path.lstat()
    _require_regular(before)
    flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0)
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        _require_regular(opened)
        if _revision(opened) != _revision(before):
            raise ValueError("Fixture changed")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(MAX_FILE_BYTES)
        if (len(raw) != opened.st_size or len(raw) >= MAX_FILE_BYTES
                or _revision(os.fstat(fd)) != _revision(opened)):
            raise ValueError("Fixture changed")
    finally:
        os.close(fd)
    after = path.lstat()
    _require_regular(after)
    if _revision(after) != _revision(before):
        raise ValueError("Fixture changed")
    return raw


def manifest_artifacts(manifest):
    """Never use a path from a manifest until all three names are allowlisted."""
    if type(manifest) is not dict:
        raise ValueError("Invalid fixture manifest")
    items = manifest.get("artifacts")
    if type(items) is not list or len(items) != len(ARTIFACTS):
        raise ValueError("Invalid fixture manifest")
    validated = {}
    for item in items:
        if type(item) is not dict or set(item) != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid fixture manifest")
        name = item["path"]
        if type(name) is not str or name not in ARTIFACTS or name in validated:
            raise ValueError("Invalid fixture manifest")
        validated[name] = item
    if set(validated) != set(ARTIFACTS):
        raise ValueError("Invalid fixture manifest")
    return validated


def snapshot(folder, reviewed=False):
    """Pin the committed manifest first; never read unknown paths."""
    _require_layout(folder)
    manifest_raw = read_local_file(folder, "manifest.json")
    if reviewed and hashlib.sha256(manifest_raw).hexdigest() != REVIEWED_MANIFEST_SHA256:
        raise ValueError("Reviewed fixture manifest changed")
    declared = manifest_artifacts(json.loads(manifest_raw)) if reviewed else None
    result = {"manifest.json": manifest_raw}
    for name in ARTIFACTS:
        raw = read_local_file(folder, name)
        if reviewed:
            item = declared[name]
            if item["bytes"] != len(raw) or item["sha256"] != hashlib.sha256(raw).hexdigest():
                raise ValueError("Reviewed fixture artifact changed")
        result[name] = raw
    return result


def read_json(folder, name):
    return json.loads(read_local_file(folder, name))


def write_json(folder, name, value):
    if name not in FILES:
        raise ValueError("Unexpected fixture filename")
    (folder / name).write_bytes(
        (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode("ascii")
    )


def rehash(folder):
    """Update only the three allowlisted artifacts in a private case copy."""
    manifest = read_json(folder, "manifest.json")
    items = manifest_artifacts(manifest)
    for name in ARTIFACTS:
        raw = read_local_file(folder, name)
        items[name]["bytes"] = len(raw)
        items[name]["sha256"] = hashlib.sha256(raw).hexdigest()
    write_json(folder, "manifest.json", manifest)


def unchanged_positive(_folder):
    pass


def missing_at_recovery(folder):
    metrics = read_json(folder, "metrics.json")
    metrics["samples"][4].update(
        observation="missing", available_percent=None, sample_age_seconds=None
    )
    write_json(folder, "metrics.json", metrics)
    alerts = read_json(folder, "alerts.json")
    alerts["evaluations"][4].update(state="unknown", transition="none")
    alerts["evaluations"][5].update(state="inactive", transition="none")
    write_json(folder, "alerts.json", alerts)
    decision = read_json(folder, "decision.json")
    decision.update(
        recovered_at_seconds=None,
        disposition="INCOMPLETE_EVIDENCE",
        reason_codes=["INCOMPLETE_EVIDENCE", "MISSING_METRIC"],
    )
    write_json(folder, "decision.json", decision)
    rehash(folder)


def cached_recovery_forgery(folder):
    # At t=300 reuse the same 15% source sample at t=240. Its age is
    # allowed, but it does not corroborate recovery with a newer sample.
    # Retain the deliberately false original SYNTHETIC_RESOLVED decision.
    metrics = read_json(folder, "metrics.json")
    metrics["samples"][5].update(available_percent=15, sample_age_seconds=60)
    write_json(folder, "metrics.json", metrics)
    rehash(folder)


def byte_tamper(folder):
    # The extra newline leaves JSON semantics unchanged, but bytes differ.
    # Deliberately do not update the manifest.
    path = folder / "metrics.json"
    path.write_bytes(read_local_file(folder, "metrics.json") + b"\n")


def run_case(original, mutate, expected_code, checks):
    """Use a fresh private copy, actual CLI, and bounded subprocess only."""
    with tempfile.TemporaryDirectory(prefix="fs001-demo-") as temp:
        folder = Path(temp)
        for name in FILES:
            (folder / name).write_bytes(original[name])
        mutate(folder)
        before = snapshot(folder)
        completed = subprocess.run(
            [sys.executable, "-B", str(VALIDATOR), str(folder)],
            cwd=folder, capture_output=True, text=True, encoding="utf-8",
            timeout=TIMEOUT_SECONDS, check=False,
        )
        result = json.loads(completed.stdout)
        valid = (
            completed.returncode == expected_code
            and not completed.stderr
            and result.get("status") == STATUS[expected_code]
            and result.get("synthetic") is True
            and all(result.get(flag) is False for flag in FALSE_FLAGS)
            and all(result.get(key) == value for key, value in checks.items())
            and set(entry.name for entry in folder.iterdir()) == set(FILES)
            and snapshot(folder) == before
        )
        # Display only known controlled status values, never process output,
        # paths, tracebacks, or arbitrary contents from a failed response.
        observed = result.get("status")
        if observed not in STATUS.values():
            observed = "UNEXPECTED_STATUS"
        return completed.returncode, observed, valid


def main():
    if len(sys.argv) != 1:
        print("No arguments accepted; this demo runs bundled fictional cases only.")
        return 1
    cases = (
        ("Fresh recovery + newer sample", unchanged_positive, 0,
         {"artifact_hashes_verified": 3, "evaluations": 6,
          "unknown_evaluations": 0, "firing_events": 1, "resolved_events": 1,
          "recovered_at_seconds": 240, "disposition": "SYNTHETIC_RESOLVED"}),
        ("Missing measurement at recovery", missing_at_recovery, 2,
         {"artifact_hashes_verified": 3, "evaluations": 6,
          "unknown_evaluations": 1, "firing_events": 1, "resolved_events": 0,
          "recovered_at_seconds": None, "disposition": "INCOMPLETE_EVIDENCE",
          "reason_codes": ["INCOMPLETE_EVIDENCE", "MISSING_METRIC"]}),
        ("Cached sample, forged recovery", cached_recovery_forgery, 1,
         {"error_code": "DECISION_DISPOSITION"}),
        ("Byte tamper, unchanged manifest", byte_tamper, 1,
         {"error_code": "ARTIFACT_HASH_MISMATCH"}),
    )
    print("FS-001 fictional evidence demo (offline; no live collection)")
    print(f"{'Case':33} | {'Expected exit / status':33} | Observed exit / status")
    print("-" * 107)
    all_ok = True
    try:
        # Keep a byte snapshot to assert the committed fixture is untouched.
        original = snapshot(FIXTURE, reviewed=True)
        for label, mutate, code, checks in cases:
            try:
                actual, status, passed = run_case(original, mutate, code, checks)
            except (OSError, ValueError, TypeError, KeyError, AttributeError,
                    subprocess.SubprocessError):
                actual, status, passed = "-", "DEMO_ERROR", False
            all_ok = all_ok and passed
            print(f"{label:33} | {str(code) + ' ' + STATUS[code]:33} | {actual} {status}"
                  + ("" if passed else " [MISMATCH]"))
        all_ok = all_ok and snapshot(FIXTURE, reviewed=True) == original
    except (OSError, ValueError, TypeError, KeyError):
        all_ok = False
    if all_ok:
        print("4/4 expected outcomes; all operational verification flags remain false.")
        print("Bundled fixture unchanged. FS-001 and operational Exercise 001 remain open.")
        return 0
    print("Demo failed: an outcome, scope flag or fixture integrity check did not match.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
