"""Portable adversarial QA: fictional bundle only, no Docker/host probes/network."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import validate_fs001_evidence as validator

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "validate_fs001_evidence.py"
FIXTURE = ROOT / "tests" / "fixtures" / "fs001-evidence"
FILES = ("metrics.json", "alerts.json", "decision.json")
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
PRIVATE_FIXTURE = "PRIVATE_FIXTURE_DO_NOT_ECHO"


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def snapshot(folder):
    """Check all direct bundle entries without dereferencing any symlink."""
    result = {}
    for entry in folder.iterdir():
        if entry.is_symlink():
            result[entry.name] = ("link", os.readlink(entry))
        elif entry.is_file():
            result[entry.name] = ("file", entry.read_bytes())
        else:
            result[entry.name] = ("other",)
    return result


class FS001EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.bundle = self.parent / "bundle"
        self.reset()

    def reset(self):
        if self.bundle.exists():
            shutil.rmtree(self.bundle)
        shutil.copytree(FIXTURE, self.bundle)

    def read(self, name):
        return json.loads((self.bundle / name).read_bytes())

    def write(self, name, value):
        (self.bundle / name).write_bytes(encode(value))

    def rehash(self):
        manifest = self.read("manifest.json")
        for entry in manifest["artifacts"]:
            raw = (self.bundle / entry["path"]).read_bytes()
            entry["bytes"] = len(raw)
            entry["sha256"] = sha(raw)
        self.write("manifest.json", manifest)

    def mutate(self, name, action):
        doc = self.read(name)
        action(doc)
        self.write(name, doc)
        if name != "manifest.json":
            self.rehash()

    def cli(self, expected, *, optimized=False, anchor=None, bundle=None, error_code=None):
        before = snapshot(self.bundle)
        args = [sys.executable, "-B"]
        if optimized:
            args.append("-O")
        args += [str(SCRIPT), str(bundle if bundle is not None else self.bundle)]
        if anchor is not None:
            args += ["--expected-manifest-sha256", anchor]
        completed = subprocess.run(
            args, cwd=self.parent, capture_output=True, text=True,
            encoding="utf-8", timeout=10, check=False,
        )
        self.assertEqual(completed.returncode, expected, completed.stdout + completed.stderr)
        self.assertNotIn(PRIVATE_FIXTURE, completed.stdout + completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual(snapshot(self.bundle), before, "validator must never rewrite the bundle")
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], STATUS[expected])
        self.assertIs(result["synthetic"], True)
        if error_code is not None:
            self.assertEqual(result["error_code"],error_code)
        for flag in FALSE_FLAGS:
            self.assertIs(result[flag], False, flag)
        if expected == 1:
            self.assertIsNone(result["artifact_hashes_verified"])
            self.assertIs(result["manifest_digest_match"],
                          False if result["error_code"]=="MANIFEST_ANCHOR_MISMATCH" else None)
        else:
            self.assertEqual(result["artifact_hashes_verified"],3)
            self.assertIs(result["manifest_digest_match"],None if anchor is None else True)
        return result

    def incomplete(self, *, missing=False, stale=False, both=False):
        metrics, alerts, decision = (self.read(name) for name in FILES)
        if stale or both:
            # At minute 3 the last fresh sample is source time 179.
            # The stale row repeats that same source time/value, not a new scrape.
            metrics["samples"][3]["sample_age_seconds"] = 1
        if missing or both:
            metrics["samples"][4].update(observation="missing", available_percent=None, sample_age_seconds=None)
        else:
            metrics["samples"][4].update(observation="stale", available_percent=14, sample_age_seconds=61)
        alerts["evaluations"][4].update(state="unknown", transition="none")
        alerts["evaluations"][5].update(state="inactive", transition="none")
        if both:
            metrics["samples"][5].update(observation="stale", available_percent=14, sample_age_seconds=121)
            alerts["evaluations"][5].update(state="unknown", transition="none")
        decision.update(recovered_at_seconds=None, disposition="INCOMPLETE_EVIDENCE",
                        reason_codes=["INCOMPLETE_EVIDENCE"] +
                        (["MISSING_METRIC"] if missing or both else []) +
                        (["STALE_METRIC"] if stale or both else []))
        for name, doc in zip(FILES, (metrics, alerts, decision)):
            self.write(name, doc)
        self.rehash()

    def test_committed_fixture_hashes_and_deterministic_cli_normal_and_optimized(self):
        # Independent byte check against the actual manifest, not validator output.
        manifest = self.read("manifest.json")
        self.assertEqual({e["path"] for e in manifest["artifacts"]}, set(FILES))
        for entry in manifest["artifacts"]:
            raw = (self.bundle / entry["path"]).read_bytes()
            self.assertEqual(entry["bytes"], len(raw))
            self.assertEqual(entry["sha256"], sha(raw))
            self.assertNotIn(b"\r\n", raw, "committed fixture must retain LF on Windows")
        result=self.cli(0)
        self.assertEqual(result,self.cli(0,optimized=True))
        self.assertEqual(result,self.cli(0))
        self.assertEqual((result["classification"],result["disposition"]),("CAPACITY_WARNING","SYNTHETIC_RESOLVED"))
        self.assertEqual((result["firing_events"],result["resolved_events"],result["unknown_evaluations"]),(1,1,0))
        self.assertEqual((result["acknowledged_at_seconds"],result["recovered_at_seconds"]),(210,240))

    def test_missing_and_stale_evidence_are_distinct_incomplete_not_recovery(self):
        for kind in ("missing", "stale", "both"):
            with self.subTest(kind=kind):
                self.reset()
                self.incomplete(missing=kind=="missing", stale=kind=="stale", both=kind=="both")
                output=self.cli(2)
                self.assertEqual(output["reason_codes"],["INCOMPLETE_EVIDENCE"] +
                                 (["MISSING_METRIC"] if kind in ("missing","both") else []) +
                                 (["STALE_METRIC"] if kind in ("stale","both") else []))
                self.assertEqual(output["resolved_events"],0)
                self.assertIsNone(output["recovered_at_seconds"])
                self.assertEqual(output["unknown_evaluations"],2 if kind=="both" else 1)

    def test_missing_or_stale_metric_cannot_claim_resolved_even_when_rehashed(self):
        for kind in ("missing", "stale"):
            with self.subTest(kind=kind):
                self.reset()
                self.incomplete(missing=kind=="missing", stale=kind=="stale")
                self.mutate("decision.json", lambda d: d.update(
                    recovered_at_seconds=240, disposition="SYNTHETIC_RESOLVED",
                    reason_codes=["BEFORE_HEALTHY","SUSTAINED_LOW","FIRING_OBSERVED","ACKNOWLEDGED",
                                  "FRESH_RECOVERY","POST_RECOVERY_CONFIRMED"]))
                self.cli(1,error_code="DECISION_CHRONOLOGY")
                self.cli(1,optimized=True,error_code="DECISION_CHRONOLOGY")

    def test_incomplete_prefix_and_no_warning_classification(self):
        for last in (1, 2, 3):
            with self.subTest(sample_count=last):
                self.reset()
                self.mutate("metrics.json", lambda d: d.update(samples=d["samples"][:last]))
                self.mutate("alerts.json", lambda d: d.update(evaluations=d["evaluations"][:last]))
                self.mutate("decision.json", lambda d: d.update(
                    acknowledged_at_seconds=None, recovered_at_seconds=None,
                    classification="INCONCLUSIVE", disposition="INCOMPLETE_EVIDENCE",
                    reason_codes=["INCOMPLETE_EVIDENCE"]))
                self.cli(2)

    def test_recovery_requires_post_recovery_sample_and_ack(self):
        # A supported recovered edge can coexist with incomplete evidence.
        self.mutate("metrics.json", lambda d: d.update(samples=d["samples"][:-1]))
        self.mutate("alerts.json", lambda d: d.update(evaluations=d["evaluations"][:-1]))
        self.mutate("decision.json", lambda d: d.update(
            disposition="INCOMPLETE_EVIDENCE",reason_codes=["INCOMPLETE_EVIDENCE"]))
        self.cli(2)
        self.reset()
        self.mutate("decision.json", lambda d: d.update(
            acknowledged_at_seconds=None, disposition="INCOMPLETE_EVIDENCE",
            reason_codes=["INCOMPLETE_EVIDENCE"]))
        self.cli(2)

    def test_repeated_recovery_source_is_not_fresh_corroboration(self):
        # t300 age60 repeats source time 240 and value15 from the recovery
        # edge. A still-fresh cached sample is not a new corroborating scrape.
        self.mutate("metrics.json",lambda d:d["samples"][5].update(available_percent=15,sample_age_seconds=60))
        self.cli(1,error_code="DECISION_DISPOSITION")
        self.mutate("decision.json",lambda d:d.update(
            disposition="INCOMPLETE_EVIDENCE",reason_codes=["INCOMPLETE_EVIDENCE"]))
        incomplete=self.cli(2)
        self.assertEqual(incomplete["resolved_events"],1)
        self.assertEqual(incomplete["recovered_at_seconds"],240)
        self.reset()
        # Age59 gives a genuinely later source time (241), a valid positive.
        self.mutate("metrics.json",lambda d:d["samples"][5].update(available_percent=15,sample_age_seconds=59))
        self.cli(0)

    def test_decision_cannot_invent_ack_recovery_threshold_or_classification(self):
        variants = (
            ("ack before firing",{"acknowledged_at_seconds":179}),
            ("ack at firing",{"acknowledged_at_seconds":180}),
            ("ack at recovery",{"acknowledged_at_seconds":240}),
            ("ack after recovery",{"acknowledged_at_seconds":241}),
            ("ack bool",{"acknowledged_at_seconds":True}),
            ("recovery before firing",{"recovered_at_seconds":120}),
            ("recovery after supported edge",{"recovered_at_seconds":300}),
            ("recovery missing",{"recovered_at_seconds":None}),
            ("different threshold",{"threshold_percent":16}),
            ("threshold bool",{"threshold_percent":True}),
            ("wrong evaluation interval",{"evaluation_interval_seconds":30}),
            ("wrong hold",{"duration_seconds":60}),
            ("wrong freshness",{"max_sample_age_seconds":120}),
            ("wrong classification",{"classification":"INCONCLUSIVE"}),
            ("false final disposition",{"disposition":"INCOMPLETE_EVIDENCE"}),
            ("missing reason",{"reason_codes":["BEFORE_HEALTHY"]}),
            ("duplicate reason",{"reason_codes":["INCOMPLETE_EVIDENCE","INCOMPLETE_EVIDENCE"]}),
        )
        for label, fields in variants:
            with self.subTest(label=label):
                self.reset();self.mutate("decision.json",lambda d:d.update(fields));self.cli(1)

    def test_wrong_alert_transitions_rehashed(self):
        cases = (
            (1,{"state":"firing","transition":"firing"}),  # did not sustain 120s
            (2,{"state":"inactive","transition":"none"}),
            (3,{"state":"pending","transition":"none"}),
            (3,{"state":"firing","transition":"none"}),
            (4,{"state":"inactive","transition":"none"}),
            (4,{"state":"unknown","transition":"resolved"}),
            (5,{"state":"inactive","transition":"resolved"}),
            (0,{"state":"healthy","transition":"none"}),
        )
        for index, fields in cases:
            with self.subTest(index=index, fields=fields):
                self.reset();self.mutate("alerts.json",lambda d:d["evaluations"][index].update(fields));self.cli(1)

    def test_missing_and_stale_samples_never_carry_resolved_transition(self):
        for kind in ("missing","stale"):
            with self.subTest(kind=kind):
                self.reset();self.incomplete(missing=kind=="missing",stale=kind=="stale")
                self.mutate("alerts.json",lambda d:d["evaluations"][4].update(transition="resolved"))
                self.cli(1)

    def test_duplicate_reversed_skipped_or_fractional_ticks(self):
        for field in ("metrics.json","alerts.json"):
            table="samples" if field=="metrics.json" else "evaluations"
            for value in (60, 0, 121, 180, 120.5, True, -60):
                with self.subTest(file=field,value=value):
                    self.reset();self.mutate(field,lambda d:d[table][2].update(t_seconds=value));self.cli(1)
            with self.subTest(file=field,value="missing event"):
                self.reset();self.mutate(field,lambda d:d[table].pop(2));self.cli(1)

    def test_sample_age_and_source_time_consistency(self):
        variants = (
            (1,{"sample_age_seconds":61}),
            (1,{"sample_age_seconds":-1}),
            (1,{"sample_age_seconds":True}),
            (1,{"sample_age_seconds":1.5}),
            (0,{"sample_age_seconds":60}),  # source would predate relative clock origin
            (2,{"observation":"stale","sample_age_seconds":61}),  # source time reverses from 60 to 59
            (2,{"sample_age_seconds":60,"available_percent":13}), # same source time different value
            (4,{"observation":"stale","sample_age_seconds":0}),
            (4,{"observation":"stale","sample_age_seconds":86401}),
            (4,{"observation":"missing","available_percent":None,"sample_age_seconds":0}),
            (4,{"observation":"missing","available_percent":15,"sample_age_seconds":None}),
            (4,{"observation":"fresh","available_percent":None}),
        )
        for index, fields in variants:
            with self.subTest(index=index,fields=fields):
                self.reset();self.mutate("metrics.json",lambda d:d["samples"][index].update(fields));self.cli(1)

    def test_freshness_boundary_exactly_sixty_seconds_is_valid(self):
        self.mutate("metrics.json",lambda d:d["samples"][2].update(sample_age_seconds=60))
        self.cli(0)

    def test_value_bounds_types_and_nonfinite_rehashed(self):
        for value in (-1, 101, True, "14", float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self.reset();self.mutate("metrics.json",lambda d:d["samples"][1].update(available_percent=value));self.cli(1)

    def test_same_size_tamper_and_manifest_byte_or_digest_mismatch(self):
        p=self.bundle/"metrics.json";raw=p.read_bytes()
        modified=raw.replace(b'"available_percent": 35',b'"available_percent": 36',1)
        self.assertNotEqual(raw,modified);self.assertEqual(len(raw),len(modified));p.write_bytes(modified);self.cli(1,error_code="ARTIFACT_HASH_MISMATCH")
        for key,value in (("bytes",0),("bytes",True),("bytes",-1),("sha256","0"*64),("sha256","A"*64),("sha256","g"*64)):
            with self.subTest(key=key,value=value):
                self.reset();self.mutate("manifest.json",lambda d:d["artifacts"][0].update({key:value}));self.cli(1)

    def test_unanchored_rehash_is_not_authenticity_and_exact_optional_anchor(self):
        original=sha((self.bundle/"manifest.json").read_bytes())
        self.cli(0,anchor=original)
        # Rehash a semantically valid fictional before value: content integrity
        # can still be internally consistent, but the externally held anchor
        # must detect this changed manifest. No source authentication implied.
        self.mutate("metrics.json",lambda d:d["samples"][0].update(available_percent=36))
        self.cli(0);self.cli(1,anchor=original,error_code="MANIFEST_ANCHOR_MISMATCH")
        self.cli(0,anchor=sha((self.bundle/"manifest.json").read_bytes()))
        for invalid in ("0"*63,"G"*64,"A"*64,"0"*64+" "):
            with self.subTest(anchor=invalid):self.cli(1,anchor=invalid)

    def test_manifest_paths_are_exact_allowlist_without_traversal_or_windows_alias(self):
        aliases=(
            "../metrics.json","./metrics.json","/metrics.json","C:/metrics.json",
            "C:\\metrics.json","\\\\server\\share\\metrics.json","metrics.json/.",
            "folder\\metrics.json","folder/metrics.json","metrics.json.",
            "metrics.json ","METRICS.JSON","NUL","CON.json","metrics.json:stream",
        )
        for alias in aliases:
            with self.subTest(alias=alias):
                self.reset();self.mutate("manifest.json",lambda d:d["artifacts"][0].update(path=alias));self.cli(1,error_code="MANIFEST_PATH")

    def test_exact_manifest_set_no_missing_duplicate_or_unexpected_file(self):
        for mode in ("missing entry","duplicate entry","extra entry","missing file","extra file"):
            with self.subTest(mode=mode):
                self.reset()
                if mode=="missing entry":self.mutate("manifest.json",lambda d:d["artifacts"].pop())
                elif mode=="duplicate entry":self.mutate("manifest.json",lambda d:d["artifacts"].__setitem__(1,d["artifacts"][0].copy()))
                elif mode=="extra entry":self.mutate("manifest.json",lambda d:d["artifacts"].append(d["artifacts"][0].copy()))
                elif mode=="missing file":(self.bundle/"metrics.json").unlink()
                else:(self.bundle/"extra.json").write_bytes(b"{}")
                self.cli(1)

    def test_symlink_to_identical_permitted_bytes_refused_and_outside_unchanged(self):
        source=self.bundle/"metrics.json"
        outside=self.parent/"outside.json";outside.write_bytes(source.read_bytes());before=outside.read_bytes()
        source.unlink()
        try:
            source.symlink_to(outside)
        except (OSError,NotImplementedError):
            self.skipTest("local symlink creation not permitted")
        self.cli(1)
        self.assertEqual(outside.read_bytes(),before)

    def test_bundle_directory_symlink_refused(self):
        link=self.parent/"bundle-alias"
        try:
            link.symlink_to(self.bundle,target_is_directory=True)
        except (OSError,NotImplementedError):
            self.skipTest("local directory symlink creation not permitted")
        self.cli(1,bundle=link,error_code="BUNDLE_PATH")
        ancestor=self.parent/"parent-alias"
        ancestor.symlink_to(self.parent,target_is_directory=True)
        self.cli(1,bundle=ancestor/"bundle",error_code="BUNDLE_PATH")

    def test_hardlink_and_nonregular_file_refused(self):
        source=self.bundle/"metrics.json";outside=self.parent/"outside.json"
        outside.write_bytes(source.read_bytes());original=outside.read_bytes()
        source.unlink()
        try:
            os.link(outside,source)
        except (OSError,NotImplementedError):
            self.skipTest("local hardlink creation not permitted")
        self.cli(1,error_code="ARTIFACT_TYPE")
        self.assertEqual(outside.read_bytes(),original)
        if hasattr(os,"mkfifo"):
            source.unlink()
            os.mkfifo(source)
            self.cli(1,error_code="ARTIFACT_TYPE")

    def test_windows_cross_view_uses_compatible_exact_fields_without_weakening_same_view(self):
        # CPython >=3.12 may give Windows lstat a creation-time ctime but
        # fstat a metadata-change ctime for the SAME file. The physical runner
        # must still compare identity, type, size, mtime, link count, birthtime.
        # Regression model: https://github.com/python/cpython/issues/157671
        data=dict(st_dev=7,st_ino=17,st_mode=stat.S_IFREG|0o644,st_size=123,
                  st_mtime_ns=2000,st_ctime_ns=1000,st_nlink=1,st_birthtime_ns=1000,
                  st_file_attributes=0)
        by_path=SimpleNamespace(**data)
        by_fd=SimpleNamespace(**(data|{"st_ctime_ns":3000}))
        self.assertEqual(validator._cross_view_revision(by_path,windows=True),
                         validator._cross_view_revision(by_fd,windows=True))
        self.assertNotEqual(validator._cross_view_revision(by_path,windows=False),
                            validator._cross_view_revision(by_fd,windows=False))
        self.assertNotEqual(validator._file_revision(by_path),validator._file_revision(by_fd))
        for field,value in (("st_dev",8),("st_ino",18),("st_mode",stat.S_IFREG|0o600),
                            ("st_size",124),("st_mtime_ns",2001),("st_nlink",2),
                            ("st_birthtime_ns",1001)):
            with self.subTest(field=field):
                changed=SimpleNamespace(**(vars(by_fd)|{field:value}))
                self.assertNotEqual(validator._cross_view_revision(by_path,windows=True),
                                    validator._cross_view_revision(changed,windows=True))
        # Older Windows Python without birthtime_ns must not ignore ctime.
        no_birth={k:v for k,v in data.items() if k!="st_birthtime_ns"}
        old_path=SimpleNamespace(**no_birth)
        old_fd=SimpleNamespace(**(no_birth|{"st_ctime_ns":3000}))
        self.assertNotEqual(validator._cross_view_revision(old_path,windows=True),
                            validator._cross_view_revision(old_fd,windows=True))
        reparse=SimpleNamespace(**(data|{"st_file_attributes":0x400}))
        with self.assertRaises(validator.EvidenceError) as failure:
            validator.BundleReader._check_regular(reparse)
        self.assertEqual(failure.exception.code,"ARTIFACT_TYPE")

    def test_native_fixture_metadata_cross_view_diagnostic_and_same_view_mutation(self):
        # Native hosted Windows/Linux diagnostic, not real workstation data.
        # Emit only comparison BOOLEANS, fixed case labels and Python version,
        # never paths, identifiers, old revision tuple values or timestamps.
        def views(path):
            path_info=path.lstat()
            with path.open("rb") as stream:
                fd_info=os.fstat(stream.fileno())
                fd_repeat=os.fstat(stream.fileno())
            return path_info,fd_info,path.lstat(),fd_repeat

        def observe(label,path,prior=None):
            by_path,by_fd,path_repeat,fd_repeat=views(path)
            birth_available=hasattr(by_path,"st_birthtime_ns") and hasattr(by_fd,"st_birthtime_ns")
            # Full pre-fix tuple equality and normalized equality are reported
            # separately. Never assert a particular OS exhibits the mismatch.
            old_equal=validator._file_revision(by_path)==validator._file_revision(by_fd)
            normalized_equal=validator._cross_view_revision(by_path)==validator._cross_view_revision(by_fd)
            path_before,fd_before=prior if prior is not None else (by_path,by_fd)
            diagnostic={
                "case":label,
                "python_version":".".join(str(part) for part in sys.version_info[:3]),
                "dev_equal":by_path.st_dev==by_fd.st_dev,
                "ino_equal":by_path.st_ino==by_fd.st_ino,
                "type_equal":stat.S_IFMT(by_path.st_mode)==stat.S_IFMT(by_fd.st_mode),
                "mode_equal":by_path.st_mode==by_fd.st_mode,
                "size_equal":by_path.st_size==by_fd.st_size,
                "mtime_equal":by_path.st_mtime_ns==by_fd.st_mtime_ns,
                "nlink_equal":by_path.st_nlink==by_fd.st_nlink,
                "birthtime_available":birth_available,
                "birthtime_equal":birth_available and by_path.st_birthtime_ns==by_fd.st_birthtime_ns,
                "ctime_equal":by_path.st_ctime_ns==by_fd.st_ctime_ns,
                "old_full_revision_equal":old_equal,
                "normalized_cross_view_equal":normalized_equal,
                "repeated_path_revision_equal":validator._file_revision(by_path)==validator._file_revision(path_repeat),
                "repeated_descriptor_revision_equal":validator._file_revision(by_fd)==validator._file_revision(fd_repeat),
                "same_path_revision_changed":validator._file_revision(path_before)!=validator._file_revision(by_path),
                "same_descriptor_revision_changed":validator._file_revision(fd_before)!=validator._file_revision(by_fd),
            }
            print("FS001_METADATA_DIAGNOSTIC "+json.dumps(diagnostic,sort_keys=True))
            self.assertTrue(normalized_equal,"normalized cross-view revision mismatch")
            return diagnostic

        probe=self.parent/"fictional-metadata-probe"
        probe.write_bytes(b"old")
        before_path,before_fd,_,_=views(probe)
        probe.write_bytes(b"new")
        os.utime(probe,ns=(before_path.st_atime_ns,before_path.st_mtime_ns+2_000_000_000))
        modified=observe("modified_probe",probe,(before_path,before_fd))
        self.assertTrue(modified["same_path_revision_changed"])
        self.assertTrue(modified["same_descriptor_revision_changed"])

        # Reproduce the actual test fixture copy path from setUp() and the
        # subsequent rehash path, not just an independently created probe.
        observe("untouched_copied_manifest",self.bundle/"manifest.json")
        metric_path=self.bundle/"metrics.json"
        metric_before,metric_fd_before,_,_=views(metric_path)
        metric_original=metric_path.read_bytes()
        self.mutate("metrics.json",lambda d:d["samples"][0].update(available_percent=36))
        self.assertTrue(metric_path.read_bytes()!=metric_original,"fixture bytes did not change")
        observe("copied_rehashed_metrics",metric_path,(metric_before,metric_fd_before))

        # A separate copied fictional file, with delayed metadata change and
        # deliberately old mtime, adds a CPython cross-view witness without
        # mutating the committed fixture or asserting a discrepancy must occur.
        copied=self.parent/"fictional-copied-probe"
        shutil.copy2(probe,copied)
        time.sleep(0.1)
        copied_info=copied.lstat()
        os.utime(copied,ns=(copied_info.st_atime_ns,copied_info.st_mtime_ns-86_400_000_000_000))
        observe("copied_old_mtime_probe",copied)

    def test_same_size_file_mutation_after_read_detected_without_reopening_for_parse(self):
        # Deterministic local fault injection, not a claim of protection
        # against all concurrent hostile filesystem agents.
        original_read=validator.BundleReader.read
        original=(self.bundle/"metrics.json").read_bytes()
        changed=[]
        blocked=[]
        def read_then_mutate(reader,name):
            raw=original_read(reader,name)
            if name=="metrics.json":
                replacement=raw.replace(b'"available_percent": 35',b'"available_percent": 36',1)
                self.assertEqual(len(replacement),len(raw))
                self.assertNotEqual(replacement,raw)
                try:
                    (self.bundle/name).write_bytes(replacement)
                except PermissionError:
                    # Some native Windows sharing modes may prevent this
                    # attempted write against a retained read handle. Still
                    # require failure-closed and exact unmodified bytes.
                    blocked.append(name)
                    raise
                changed.append(name)
            return raw
        with patch.object(validator.BundleReader,"read",read_then_mutate):
            with self.assertRaises(validator.EvidenceError) as failure:
                validator.validate_bundle(self.bundle)
        if blocked:
            self.assertEqual(blocked,["metrics.json"])
            self.assertEqual(changed,[])
            self.assertEqual(failure.exception.code,"BUNDLE_UNREADABLE")
            self.assertEqual((self.bundle/"metrics.json").read_bytes(),original)
        else:
            self.assertEqual(failure.exception.code,"ARTIFACT_CHANGED")
            self.assertEqual(changed,["metrics.json"])
            self.assertNotEqual((self.bundle/"metrics.json").read_bytes(),original)

    def test_unknown_fields_and_private_values_refused_without_echo(self):
        cases = (
            ("manifest.json",lambda d:d.update(private_note=PRIVATE_FIXTURE)),
            ("metrics.json",lambda d:d.update(target=PRIVATE_FIXTURE)),
            ("metrics.json",lambda d:d["samples"][1].update(host=PRIVATE_FIXTURE)),
            ("alerts.json",lambda d:d["evaluations"][3].update(labels=PRIVATE_FIXTURE)),
            ("decision.json",lambda d:d.update(notes=PRIVATE_FIXTURE)),
            ("decision.json",lambda d:d.update(reason_codes=[PRIVATE_FIXTURE])),
            ("metrics.json",lambda d:d.update(clock="utc")),
            ("alerts.json",lambda d:d.update(synthetic=False)),
            ("manifest.json",lambda d:d.update(synthetic=1)),
            ("decision.json",lambda d:d.update(case_id="REAL-FS-001")),
        )
        for name,mutator in cases:
            with self.subTest(name=name):
                self.reset();self.mutate(name,mutator);self.cli(1)

    def test_duplicate_json_keys_invalid_utf8_and_size_bound(self):
        for name in ("manifest.json","metrics.json","alerts.json","decision.json"):
            with self.subTest(name=name,kind="duplicate"):
                self.reset();p=self.bundle/name;raw=p.read_bytes()
                p.write_bytes(raw.replace(b"{",b'{"synthetic":true,',1))
                if name!="manifest.json":self.rehash()
                self.cli(1)
            with self.subTest(name=name,kind="invalid_utf8"):
                self.reset();(self.bundle/name).write_bytes(b"{\xff}")
                if name!="manifest.json":self.rehash()
                self.cli(1)
            with self.subTest(name=name,kind="oversized"):
                self.reset();(self.bundle/name).write_bytes(b" "*(16384+1))
                if name!="manifest.json":self.rehash()
                self.cli(1)

    def test_bounded_sample_count(self):
        for count in (0, 65):
            with self.subTest(count=count):
                self.reset()
                self.mutate("metrics.json",lambda d:d.update(samples=[
                    {"t_seconds":i*60,"observation":"fresh","available_percent":35,"sample_age_seconds":0}
                    for i in range(count)]))
                self.mutate("alerts.json",lambda d:d.update(evaluations=[
                    {"t_seconds":i*60,"state":"inactive","transition":"none"} for i in range(count)]))
                self.cli(1)


if __name__ == "__main__":
    unittest.main()
