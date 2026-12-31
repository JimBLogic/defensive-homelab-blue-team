# FS-001 · A defensible SOC evidence pack

[Español](fs001-evidence-pack.es.md) · [Operator walkthrough](operator-guide.md) · [Original finding](../../docs/validation-wsl2-2026-11-04.md) · [Synthetic analyst case](../005-detection-rule-tuning/synthetic-capacity/analyst-case.md#decision-in-30-seconds)

**OFFLINE PRACTICE · OPERATIONAL RESULT NOT VERIFIED.** The pack rehearses how an analyst documents evidence and reaches a decision. A successful validator is not a successful live investigation. FS-001 remains open; Windows physical storage and Raspberry Pi are NOT TESTED.

## Simple · 60 seconds

FS-001 originally concerned **unavailable filesystem telemetry**, not a full disk or confirmed security incident. The November WSL2 pilot observed a failure and subsequently functional recovery at one recorded observation ([PR #18](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/18)). This does not establish sustained recovery. The separate offline capacity-warning exercise models how to respond when a warning clears, but the underlying measurement disappears.

![Four fictional steps: establish baseline, record warning, verify a fresh measurement, and review the evidence pack; physical validation is pending](../../media/fs001-evidence-flow.en.svg)

### The fictional five-minute sequence

| Seconds | Available | Evaluation / decision |
| ---: | ---: | --- |
| 0 | 35% | Establish baseline; inactive. |
| 60 / 120 | 14% / 14% | Pending. |
| 180 | 14% | **Firing** after 120 seconds below threshold. |
| 210 | — | **Simulated analyst acknowledgement**; not a new metric sample or delivered notification. |
| 240 | 15% | Fresh measurement clears condition; **resolved** transition. |
| 300 | 35% | Further fresh confirmation from a newer source timestamp, still inactive. |

The 15% measurement is exactly the threshold, so the warning condition ends. If it were missing or stale instead, the result would remain unknown: a warning disappearing alone would not demonstrate recovery. These are fixture values and relative times, not measurements from a computer.

| Question | Correct approach |
| --- | --- |
| What happened? | Record a dated observation, source, scope and warning; separate facts from hypotheses. |
| Did it recover? | Require a valid, recent measurement and corroboration. Missing or stale telemetry is unknown, not zero or healthy. |
| Can I show this in an interview? | Demonstrate a clearly labelled synthetic analyst workflow and explain the remaining operational gate. Do not claim a real incident. |
| Can I close FS-001? | Not from this pack. Use authorized live collection and a human-reviewed disposition under the original exercise criteria. |

## Run the offline evidence check

Open a terminal at the repository root (the folder containing `tests`). This check uses Python's standard library; it does not need Docker, Promtool, credentials, administrator privileges or a network connection. First confirm that Python 3.10 or newer is installed (3.12 or newer recommended). If the version command fails, use the [official Python downloads](https://www.python.org/downloads/) or your Linux distribution's package manager, then reopen the terminal. The [validator code](../../tests/validate_fs001_evidence.py) reads the bundled fictional files without modifying them.

**Windows 11 · PowerShell or CMD**

```powershell
py -3 --version
py -3 tests/validate_fs001_evidence.py tests/fixtures/fs001-evidence
```

**Linux · including Ubuntu WSL2 and Raspberry Pi with 64-bit Linux**

```sh
python3 --version
python3 tests/validate_fs001_evidence.py tests/fixtures/fs001-evidence
```

If Python is installed on Windows but the `py` launcher is unavailable, check `python --version` and use `python` instead. Do not copy real evidence into the bundled fixture: this validator accepts synthetic evidence only.

Example of three fields from the expected JSON output (the actual output contains more fields):

```json
{
  "status": "PASS_SYNTHETIC_EVIDENCE_ONLY",
  "live_verified": false,
  "fs001_closed": false
}
```

| Exit code / status | Interpretation |
| --- | --- |
| `0` · `PASS_SYNTHETIC_EVIDENCE_ONLY` | The fictional pack satisfies its bounded consistency and recovery rules. Operational validation remains pending. |
| `2` · `INCOMPLETE_SYNTHETIC_EVIDENCE` | Some simulated observations are missing or stale, or the synthetic recovery sequence is incomplete; no closure claim. |
| `1` · `REJECTED_SYNTHETIC_EVIDENCE` | Invalid or inconsistent input, a digest mismatch or an unsafe artifact; do not make a pass claim. |

On 31 December 2026 the included example returned exit 0 on Linux amd64 with Python 3.12.16: three artifact hashes matched, six evaluations, one firing and one resolved transition, zero unknown evaluations. All six operational claim flags remained false. A second readback with the expected fixture manifest digest matched; all four file hashes were unchanged. This is a local synthetic result, not a physical Windows/WSL2/Pi test. No result code permits automatic closure of Exercise 001 or FS-001.

## Try four decisions in one short demo

After the positive check, run the [fictional demo](../../tests/demo_fs001_evidence.py) to compare expected and actual CLI outcomes. It creates temporary synthetic copies only and never modifies the checkout.

```sh
python3 -B tests/demo_fs001_evidence.py
```

On Windows: `py -3 -B tests/demo_fs001_evidence.py`. The local demo passed all four expected outcomes (overall exit 0):

| Fictional case | Validator exit | Decision |
| --- | ---: | --- |
| Fresh recovery and newer sample | 0 | PASS synthetic only |
| Missing measurement at recovery | 2 | Incomplete, not healthy |
| Cached sample with forged recovery | 1 | Reject inconsistent decision |
| Altered bytes, original manifest | 1 | Reject digest mismatch |

The original fixture was unchanged and all operational flags remained false. This demonstration is not the full regression suite; see Advanced for the finite matrices.

## Practice safely

1. Read the [synthetic analyst case](../005-detection-rule-tuning/synthetic-capacity/analyst-case.md): its independent Promtool tests show measured 15% vs stale telemetry at simulated minute 4, even though both warnings disappear. The separate valid 35% return does not prove sustained host recovery.
2. Reproduce the [offline rule checks](../005-detection-rule-tuning/synthetic-capacity/README.md#reproduce) only if you want to test the rule semantics. This is separate from checking the evidence pack. Never mount the fictional inputs into an operational monitoring stack or fill a disk.
3. For an actual authorized lab, follow the [operator walkthrough](operator-guide.md) and [Exercise 001 completion criteria](README.md#completion-criteria). Record two observations at least five minutes apart and examine the actual affected filesystem, scrape freshness, service impact and actions actually taken. Keep each platform (WSL2, native Linux, Raspberry Pi) separate; no elevated privileges or hardware changes are required by the evidence pack.

<details>
<summary>Advanced · Contract, integrity and the 22,186-case validation</summary>

## What to keep and what to share

A report of a live observation, a repository test, a synthetic fixture and a public sanitized summary are different evidence types. A fictional example must never be copied into an actual result register. Keep originals outside the checkout; follow the [sanitisation checklist](../SANITISATION.md). Publish only an explicitly reviewed, minimized summary, not raw logs, screenshots, environment paths, hostnames, addresses, identities or credentials. Even allowlisted numeric values may reveal private capacity or activity.

A SHA-256 digest detects a mismatch between the bytes and a trusted expected digest; it does not sign a report, authenticate a source, establish chain of custody or prove a reported event happened. See [NIST's Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final). A party able to change both the payload and the unsigned digest is outside that integrity boundary. A validator can enforce consistency and evidence categories; human review must establish authorization, observation provenance, actual impact and an appropriate disposition. For alert semantics see [Prometheus alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/).

### Wire contract and fictional timeline

The four files in [the bundled pack](../../tests/fixtures/fs001-evidence/) carry an explicit `synthetic:true` marker, case and target. The manifest schema is `homelab-fs001-manifest-v1`. It records the path, byte length and SHA-256 digest of each of the three exact JSON artifact files, not private file paths or logs. All observations use `clock:"relative-seconds"`, not real UTC timestamps. Use a local directory containing only those four regular files (maximum 16 KiB per file); extra entries, links, unsafe paths and inconsistent content are rejected. The checks are not a guarantee against a hostile concurrent filesystem agent.

| Artifact | Evidence used for review |
| --- | --- |
| `manifest.json` | Binds three artifact names, exact bytes and digests to `FS-001-SYNTHETIC` / `synthetic-filesystem`. |
| `metrics.json` | Ordered observations with `t_seconds`, `observation` (`fresh`, `missing`, `stale`), `available_percent` and `sample_age_seconds`. Missing values are null, not zero. |
| `alerts.json` | Ordered evaluations of `SyntheticDiskCapacityLowFreshSample`: `inactive`, `pending`, `firing`, `unknown` and transitions `none`, `firing`, `resolved`. |
| `decision.json` | Fixed simulation policy, acknowledgement and recovery timing, classification, disposition and controlled reason codes. |

The bounded fictional policy uses available capacity below 15% for 120 seconds, evaluates every 60 seconds and considers a sample fresh only if its age is at most 60 seconds. That recency rule is part of this validator's simulation, not a recommended production threshold or a claim that the separate Promtool rule uses the same policy. Samples are numbered at relative 60-second ticks (maximum 64), with source timestamps (`t_seconds - sample_age_seconds`) nonnegative and nondecreasing within this fictional window.

The included pack declares `CAPACITY_WARNING`, `SYNTHETIC_RESOLVED` and six reasons: `BEFORE_HEALTHY`, `SUSTAINED_LOW`, `FIRING_OBSERVED`, `ACKNOWLEDGED`, `FRESH_RECOVERY`, `POST_RECOVERY_CONFIRMED`. The validator must not infer a resolved transition from a missing/stale sample. Any unknown observation anywhere keeps the pack incomplete, even if a later fresh value returns. Complete recovery requires every post-recovery evaluation, including the final one, to stay fresh and at or above 15%. A later evaluation of the same cached source timestamp is not evidence of a new measurement; at least one post-recovery sample must have a genuinely newer source timestamp. Repeated firing cycles are outside this bounded single-warning schema. An incomplete synthetic sequence retains `INCOMPLETE_EVIDENCE` with the applicable `MISSING_METRIC` and/or `STALE_METRIC` reasons. `CAPACITY_WARNING` denotes observed synthetic firing; a sequence without firing is `INCONCLUSIVE`. A warning state does not establish a real attack or service impact; ATT&CK is not mapped.

Optional: append `--expected-manifest-sha256` and the independently trusted 64-character lowercase hexadecimal digest of `manifest.json`. Without it, `manifest_digest_match` is null; an accepted run with a matching supplied digest reports true. An actual anchor mismatch reports false, while earlier failure or later semantic rejection does not award a successful match. Rejected packs report `artifact_hashes_verified: null`, not partial credit. The reviewed fixture manifest SHA-256 is `6826ff82bfdba6f4501b792b82dfb6b51e94eb11343480ef7610bdc666c1c997`. This is a fixture reference, not a signature. Do not calculate a new digest from suspicious content and then call it independently trusted. Even a matching manifest digest does not prove that the declared event happened.

### What was tested

The candidate was checked on Linux against two finite, deterministic matrices of **fictional** inputs. The expected decisions were computed separately from the validator. Each result refers to a validation of data and decision consistency, not a Prometheus engine evaluation, a delivered alert or a physical incident.

| Matrix | Cases | Expected and observed result |
| --- | ---: | --- |
| Fixed declared timeline, six metric cells replaced with values from `{0, 14, 15, 35, missing}` and manifest rehashed | 15,625 | 64 accepted · 15,561 rejected · 0 mismatches |
| Eight-cell coherent fictional trajectories, with declared state and decision derived separately | 6,561 | 7 accepted · 6,538 incomplete · 16 unsupported multiple-cycle trajectories rejected · 0 mismatches |
| **Total** | **22,186** | **0 mismatches** in these finite cases |

Two independent review counterexamples also informed the final validator: a later tick with the same cached source timestamp cannot establish fresh recovery corroboration; a negative source timestamp falls outside the declared fictional window. Both guards are separate from physical telemetry. The matrix does not enumerate every possible attack, filesystem race, sample age or platform. The initial hosted Linux amd64/ARM64 checks passed, while Windows Python 3.12.10 rejected an unchanged artifact as `ARTIFACT_CHANGED`. Windows path and open-file-descriptor metadata can give `st_ctime_ns` different meanings: creation time versus metadata change time. See the [Python 3.12 documentation](https://docs.python.org/3.12/library/os.html#os.stat_result), [CPython issue #157671](https://github.com/python/cpython/issues/157671) and the exact 3.12.10 [path](https://github.com/python/cpython/blob/v3.12.10/Modules/posixmodule.c#L2015-L2017) / [descriptor](https://github.com/python/cpython/blob/v3.12.10/Python/fileutils.c#L1036-L1041) source. The upstream source explains a plausible cause of the initial failure; the later plain-file diagnostic reported equal ctime values and did not directly reproduce the discrepancy. The correction separates these metadata views while retaining same-view revision checks and open file descriptors. [Hosted CI run 52950957574](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52950957574) verified the corrected commit `9f6ba686`: Windows amd64 (Python 3.12.10), Linux amd64 and Linux ARM64 each passed 26/26 unit-test methods, 4/4 demo outcomes, and positive and negative manifest-anchor checks. The Linux amd64 runner also passed both exhaustive synthetic matrices. Repository validation and existing synthetic capacity CI also succeeded. These hosted results are not physical Windows/WSL2 or Raspberry Pi validation, which remains pending.

To reproduce both matrices offline, run the [standalone checker](../../tests/check_fs001_exhaustive.py) from the repository root:

```sh
python3 -B tests/check_fs001_exhaustive.py
```

On Windows: `py -3 -B tests/check_fs001_exhaustive.py`. It uses temporary fictional copies only and prints an aggregate `PASS_SYNTHETIC_EVIDENCE_MATRICES` when all expected outcomes match (exit 0). The final Linux run returned exactly 22,186 cases and zero mismatches; no telemetry or notifications were collected.

</details>
