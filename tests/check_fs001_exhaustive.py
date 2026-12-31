"""Independent finite oracles for the fixed and coherent fictional claims.

All 5**6 substitutions are rehashed. The declared alert and decision bytes
stay fixed; only metrics and their manifest commitment change. This is not
all incidents, all attack cases, a PromQL evaluation, or live evidence.
A second matrix derives coherent claims for all 3**8 H/L/M trajectories.
"""
from itertools import product
from pathlib import Path
import copy
import hashlib
import json
import sys
import tempfile

import validate_fs001_evidence as validator

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "fs001-evidence"
FIXTURE_MANIFEST_SHA256 = "6826ff82bfdba6f4501b792b82dfb6b51e94eb11343480ef7610bdc666c1c997"
ARTIFACT_NAMES = ("metrics.json", "alerts.json", "decision.json")
FIXTURE_NAMES = ("manifest.json", *ARTIFACT_NAMES)
VALUES = (0, 14, 15, 35, None)
EXPECTED_TOTAL = 5 ** 6
EXPECTED_PASSES = 64
FALSE_FLAGS = (
    "live_verified", "fs001_closed", "operational_exercise_completed",
    "independent_proof", "physical_hardware_verified",
    "notification_delivery_verified",
)


def canonical(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def manifest_entries(manifest):
    """Fixed names only; manifest-supplied strings never become write paths."""
    items=manifest["artifacts"]
    if type(items) is not list or len(items)!=len(ARTIFACT_NAMES):
        raise ValueError("Invalid reviewed fixture manifest")
    entries={}
    for item in items:
        if type(item) is not dict or set(item)!={"path","bytes","sha256"}:
            raise ValueError("Invalid reviewed fixture manifest")
        name=item["path"]
        if type(name) is not str or name not in ARTIFACT_NAMES or name in entries:
            raise ValueError("Invalid reviewed fixture manifest")
        entries[name]=item
    if set(entries)!=set(ARTIFACT_NAMES):
        raise ValueError("Invalid reviewed fixture manifest")
    return entries


def read_reviewed_fixture(folder):
    """Read each exact bounded regular file once and pin the reviewed bytes.

    Reuse the validator's read-only filesystem boundary (including link,
    reparse, hardlink and revision checks), not its lifecycle oracle. The
    independent pinned digest of manifest bytes is required before accepting
    any artifact; only this in-memory snapshot seeds the temporary matrix.
    """
    with validator.BundleReader(folder) as reader:
        raw_manifest=reader.read("manifest.json")
        if hashlib.sha256(raw_manifest).hexdigest()!=FIXTURE_MANIFEST_SHA256:
            raise ValueError("Reviewed fixture manifest changed")
        entries=manifest_entries(json.loads(raw_manifest))
        raw_files={"manifest.json":raw_manifest}
        for name in ARTIFACT_NAMES:
            raw=reader.read(name)
            item=entries[name]
            if (type(item["bytes"]) is not int or len(raw)!=item["bytes"]
                    or hashlib.sha256(raw).hexdigest()!=item["sha256"]):
                raise ValueError("Reviewed fixture artifact changed")
            raw_files[name]=raw
        reader.finish()
    return raw_files


def seed_fixed_names(target, raw_files):
    target.mkdir()
    for name in FIXTURE_NAMES:
        (target/name).write_bytes(raw_files[name])


def expected_pass(values):
    # Independent predicate for the fixed declared exercise: healthy baseline,
    # low at minutes 1,2,3 (2m held), healthy at recovery and subsequent sample.
    # This is deliberately not imported from the validator.
    return (all(value is not None for value in values)
            and values[0] >= 15
            and all(value < 15 for value in values[1:4])
            and min(values[4:]) >= 15)


def write_case(target, base_metrics, base_manifest, values):
    metrics = copy.deepcopy(base_metrics)
    manifest = copy.deepcopy(base_manifest)
    for row, value in zip(metrics["samples"], values):
        row.update(observation="missing" if value is None else "fresh",
                   available_percent=value,
                   sample_age_seconds=None if value is None else 0)
    raw = canonical(metrics)
    (target/"metrics.json").write_bytes(raw)
    manifest_entries(manifest)["metrics.json"].update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    (target/"manifest.json").write_bytes(canonical(manifest))


def run_fixed(raw_files):
    base_metrics = json.loads(raw_files["metrics.json"])
    base_manifest = json.loads(raw_files["manifest.json"])
    fixed = {name:raw_files[name] for name in ("alerts.json","decision.json")}
    counts = dict(total=0, expected_pass=0, expected_reject=0,
                  actual_pass=0, actual_reject=0, actual_incomplete=0, mismatches=0)
    with tempfile.TemporaryDirectory(prefix="fs001-fixed-matrix-") as directory:
        target = Path(directory)/"bundle"
        seed_fixed_names(target,raw_files)
        for values in product(VALUES,repeat=6):
            write_case(target,base_metrics,base_manifest,values)
            expected = expected_pass(values)
            counts["total"] += 1
            counts["expected_pass" if expected else "expected_reject"] += 1
            try:
                result = validator.validate_bundle(target)
            except validator.EvidenceError:
                actual = "reject"
            else:
                if result.get("status") == "PASS_SYNTHETIC_EVIDENCE_ONLY":
                    actual = "pass"
                elif result.get("status") == "INCOMPLETE_SYNTHETIC_EVIDENCE":
                    actual = "incomplete"
                else:
                    actual = "incomplete"
                    counts["mismatches"] += 1
                if (any(result.get(flag) is not False for flag in FALSE_FLAGS)
                        or result.get("artifact_hashes_verified") != 3):
                    counts["mismatches"] += 1
            counts["actual_"+actual] += 1
            if actual != ("pass" if expected else "reject"):
                counts["mismatches"] += 1
        with validator.BundleReader(target) as reader:
            final_files={name:reader.read(name) for name in FIXTURE_NAMES}
            reader.finish()
        if any(final_files[name]!=raw for name,raw in fixed.items()):
            counts["mismatches"] += 1
    okay = (counts["total"] == EXPECTED_TOTAL
            and counts["expected_pass"] == EXPECTED_PASSES
            and counts["expected_reject"] == EXPECTED_TOTAL-EXPECTED_PASSES
            and counts["actual_pass"] == EXPECTED_PASSES
            and counts["actual_reject"] == EXPECTED_TOTAL-EXPECTED_PASSES
            and counts["actual_incomplete"] == 0
            and counts["mismatches"] == 0)
    return {
        "status":"PASS_FIXED_SYNTHETIC_LIFECYCLE_MATRIX" if okay else "FAIL_FIXED_SYNTHETIC_LIFECYCLE_MATRIX",
        "scope":"Fixed claimed six-evaluation fictional lifecycle; metrics substitutions with recomputed manifest; no rule engine or live telemetry.",
        "values":list(VALUES), **counts,
        **dict.fromkeys(FALSE_FLAGS,False),
    },0 if okay else 1


COHERENT_DOMAIN=("H","L","M")  # fresh healthy=15, fresh low=14, missing
COMPLETE_REASONS=["BEFORE_HEALTHY","SUSTAINED_LOW","FIRING_OBSERVED",
                  "ACKNOWLEDGED","FRESH_RECOVERY","POST_RECOVERY_CONFIRMED"]
EXPECTED_COHERENT={"pass":7,"incomplete":6538,"reject":16}


def coherent_oracle(sequence):
    # Independent sliding-window predicate, not the validator's state machine:
    # three consecutive low evaluations span two minutes; H and M break it.
    states=[]
    for i,value in enumerate(sequence):
        if value=="M":
            state="unknown"
        elif value=="H":
            state="inactive"
        elif i>=2 and sequence[i-2:i+1]==("L","L","L"):
            state="firing"
        else:
            state="pending"
        states.append(state)
    evaluations=[]
    previous="inactive"
    for i,state in enumerate(states):
        transition=("firing" if state=="firing" and previous!="firing"
                    else "resolved" if state=="inactive" and previous=="firing"
                    else "none")
        evaluations.append(dict(t_seconds=i*60,state=state,transition=transition))
        previous=state
    fires=[i for i,row in enumerate(evaluations) if row["transition"]=="firing"]
    resolutions=[i for i,row in enumerate(evaluations) if row["transition"]=="resolved"]
    acknowledgement=fires[0]*60+30 if fires and fires[0]<len(sequence)-1 else None
    recovery=resolutions[0]*60 if resolutions else None
    complete=bool(sequence[0]=="H" and len(fires)==1 and len(resolutions)==1
                  and acknowledgement is not None and resolutions[0]<len(sequence)-1
                  and set(sequence[resolutions[0]+1:])=={"H"} and "M" not in sequence)
    reasons=list(COMPLETE_REASONS if complete else ["INCOMPLETE_EVIDENCE"] +
                 (["MISSING_METRIC"] if "M" in sequence else []))
    decision=dict(acknowledged_at_seconds=acknowledgement,recovered_at_seconds=recovery,
                  classification="CAPACITY_WARNING" if fires else "INCONCLUSIVE",
                  disposition="SYNTHETIC_RESOLVED" if complete else "INCOMPLETE_EVIDENCE",
                  reason_codes=reasons)
    expected=("reject" if len(fires)>1 or len(resolutions)>1 else
              "pass" if complete else "incomplete")
    return evaluations,decision,expected


def write_coherent_case(target,base,sequence):
    docs=copy.deepcopy(base)
    evals,decision,expected=coherent_oracle(sequence)
    docs["metrics.json"]["samples"]=[
        dict(t_seconds=i*60,observation="missing" if value=="M" else "fresh",
             available_percent=None if value=="M" else 14 if value=="L" else 15,
             sample_age_seconds=None if value=="M" else 0)
        for i,value in enumerate(sequence)
    ]
    docs["alerts.json"]["evaluations"]=evals
    docs["decision.json"].update(decision)
    entries=manifest_entries(docs["manifest.json"])
    for name in ARTIFACT_NAMES:
        raw=canonical(docs[name])
        entries[name].update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        (target/name).write_bytes(raw)
    (target/"manifest.json").write_bytes(canonical(docs["manifest.json"]))
    return expected


def run_coherent(raw_files):
    base={name:json.loads(raw_files[name]) for name in FIXTURE_NAMES}
    counts=dict(total=0,expected_pass=0,expected_incomplete=0,expected_reject=0,
                actual_pass=0,actual_incomplete=0,actual_reject=0,mismatches=0)
    with tempfile.TemporaryDirectory(prefix="fs001-coherent-matrix-") as directory:
        target=Path(directory)/"bundle"
        target.mkdir()
        for sequence in product(COHERENT_DOMAIN,repeat=8):
            expected=write_coherent_case(target,base,sequence)
            counts["total"]+=1
            counts["expected_"+expected]+=1
            try:
                result=validator.validate_bundle(target)
            except validator.EvidenceError as error:
                actual="reject"
                if expected=="reject" and error.code!="DECISION_MULTIPLE_CYCLES":
                    counts["mismatches"]+=1
            else:
                status=result.get("status")
                if status=="PASS_SYNTHETIC_EVIDENCE_ONLY":
                    actual="pass"
                elif status=="INCOMPLETE_SYNTHETIC_EVIDENCE":
                    actual="incomplete"
                else:
                    actual="incomplete"
                    counts["mismatches"]+=1
                if (any(result.get(flag) is not False for flag in FALSE_FLAGS)
                        or result.get("artifact_hashes_verified")!=3):
                    counts["mismatches"]+=1
            counts["actual_"+actual]+=1
            if actual!=expected:
                counts["mismatches"]+=1
    okay=(counts["total"]==3**8 and counts["mismatches"]==0 and
          all(counts["expected_"+key]==number and counts["actual_"+key]==number
              for key,number in EXPECTED_COHERENT.items()))
    return {
        "status":"PASS_COHERENT_SYNTHETIC_LIFECYCLE_MATRIX" if okay else "FAIL_COHERENT_SYNTHETIC_LIFECYCLE_MATRIX",
        "scope":"Eight relative evaluations of H=15 fresh, L=14 fresh, M=missing; coherent declarations from sliding-window oracle; multiple fire cycles outside v1 scope.",
        "states":list(COHERENT_DOMAIN),**counts,
    },0 if okay else 1


def main():
    if len(sys.argv)!=1:
        print("Run without arguments; the matrix uses only bundled fictional fixtures.",file=sys.stderr)
        return 2
    try:
        reviewed=read_reviewed_fixture(FIXTURE)
        fixed,fixed_code=run_fixed(reviewed)
        coherent,coherent_code=run_coherent(reviewed)
        code=1 if fixed_code or coherent_code else 0
        report={
            "status":"PASS_SYNTHETIC_EVIDENCE_MATRICES" if code==0 else "FAIL_SYNTHETIC_EVIDENCE_MATRICES",
            "total":fixed["total"]+coherent["total"],
            "fixture_manifest_sha256":FIXTURE_MANIFEST_SHA256,
            "fixed_claim":fixed,"coherent_claim":coherent,
            **dict.fromkeys(FALSE_FLAGS,False),
        }
    except (OSError,ValueError,TypeError,KeyError):
        print(json.dumps({"status":"FAIL_SYNTHETIC_EVIDENCE_MATRICES",
                          "error_code":"MATRIX_UNAVAILABLE",
                          **dict.fromkeys(FALSE_FLAGS,False)},sort_keys=True))
        return 1
    print(json.dumps(report,sort_keys=True))
    return code


if __name__=="__main__":
    raise SystemExit(main())
