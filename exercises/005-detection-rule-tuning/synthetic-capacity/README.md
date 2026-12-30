# Synthetic storage capacity alert · offline experiment

[Español](README.es.md) · [Analyst case: timeline and handoff](analyst-case.md) · [Exercise 005](../README.md) · [Exercise 001](../../001-baseline-health-review/README.md) · [Practice five analyst decisions](analyst-practice.md)

**Verified synthetic fixture, not an operational SOC case.** Exercise 001, operational Exercise 005, FS-001 and PR #20 remain pending. No disk was filled, no real metric was collected, no alert was delivered and no running monitoring stack was modified.

## What happens

![Two fictional alerts at minute 3; at minute 4 a measured 15% clears the threshold while the other series is absent](../../../media/synthetic-capacity-timeline.en.svg)

The isolated rule evaluates the fictional metric `homelab_synthetic_filesystem_available_percent{lab="synthetic"}` once per minute. A nonnegative query value below 15% for two minutes triggers a warning; exactly 15% is outside the warning condition. Negative values, values above 100%, and unrelated labels are not treated as valid low-capacity alerts. **The rule does not check sample freshness.** This threshold is an educational example, not a recommendation for every real filesystem.

At minute 4 both warnings stop. A measured 15% supports threshold clearance in one branch; explicit staleness means no usable measurement in the other. The analyst keeps the latter branch unresolved until a fresh valid sample returns. At minute 5, a 35% sample is directly asserted for the missing-data branch; the original lifecycle input is also 35%, and the separate lifecycle replica checks it explicitly.

## More than a warning state

![A retained old value can fire; explicit stale, invalid percentages and fresh measured 35% need different decisions](../../../media/synthetic-capacity-quality.en.svg)

The [supplemental fixture](../../../tests/fixtures/synthetic-capacity/triage-counterexamples.test.yml) verifies four groups: omitted samples with a 120-second-old retained value still firing; explicit staleness; invalid upper/lower values that stop firing without proving health; and direct checks in a lifecycle replica. In separate groups, a fresh 35% sample with age zero supports measured clearance only. An absent series is not zero or normal. An omitted scrape (`_`) is not necessarily explicitly stale; see the [Prometheus querying documentation](https://prometheus.io/docs/prometheus/3.13/querying/basics/).

Read the [full analyst case](analyst-case.md) for the timeline, classifications, uncertainty, control cases, simulated escalation and L2 handoff.

**Optional advanced comparison:** [What happens if the warning also requires recent samples?](freshness-comparison.md) Compare two fictional rules without changing the original, including the warning an age gate can lose.

## Reproduce

From the repository root, confirm Python 3.9 or newer is installed (prefer a maintained release such as 3.11 or newer; [official Python downloads](https://www.python.org/downloads/)). If the version command fails, install Python from the official source or your distribution and reopen the terminal before continuing. No Docker or running Prometheus server is needed. The portable runner checks the exact fixture hashes and Promtool version; it accepts an existing **trusted** executable or explicitly downloads a pinned official release to a private temporary directory.

**Downloading instead of cloning?** For these offline runners you can use GitHub’s **Code → Download ZIP**, extract it, and open the terminal at the extracted repository root (the folder containing `tests`). Git is not needed for the offline rule runners; the separate full repository validator uses Git and Compose. A clean exported source tree was checked on Linux in a path containing spaces and a non-ASCII character, with all three experiments and report readback passing.

**Windows PowerShell**

```powershell
py -3 --version
py -3 tests/run_synthetic_capacity.py --fetch-official
```

**Linux / WSL2 / Raspberry Pi with 64-bit Linux**

```sh
python3 --version
python3 tests/run_synthetic_capacity.py --fetch-official
```

The optional `--fetch-official` flag downloads one official [Prometheus 3.13.1](https://github.com/prometheus/prometheus/releases/tag/v3.13.1) archive, verifies its pinned SHA-256 from the official release manifest and extracts only Promtool into temporary storage. It never installs services, changes PATH or needs administrator privileges. Supported archive selections: Linux amd64, Linux arm64, Windows amd64. Other architectures stop with an explanation. CI tests on hosted runners are separate from physical WSL2/Pi or device deployment verification.

**Already have Promtool 3.13.1?** Use `python3 tests/run_synthetic_capacity.py` (Windows: `py -3 tests/run_synthetic_capacity.py`) if it is on PATH, or append `--promtool /path/to/promtool` (Windows: an explicit path to `promtool.exe`). This default mode does not fetch anything and trusts the provenance of the existing executable.

<details>
<summary>Advanced · evidence export, exact Promtool commands and declarative worksheet</summary>

### Export a sanitized report (optional)

A report is written only after aggregate SUCCESS. Supply a **new absolute .json path outside the checkout** whose parent already exists. The following examples create a fresh temporary directory for the evidence:

```sh
out=$(mktemp -d)
python3 tests/run_synthetic_capacity.py --fetch-official --report "$out/synthetic-capacity.json"
```

```powershell
$out = Join-Path $env:TEMP ("homelab-evidence-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $out | Out-Null
py -3 tests/run_synthetic_capacity.py --fetch-official --report (Join-Path $out "synthetic-capacity.json")
```

The report contains pinned fixture hashes, explicit provenance, tool version and reported platform, declared totals, and observed aggregate results. It does not include raw command output, usernames, host paths or real telemetry. It is an unsigned runner-issued summary, not independent evidence for each assertion or for physical hardware. Review it before sharing. Hosted CI uses a separate strict JSON readback before publishing per-platform artifacts (30-day retention). It checks exact fields, platform, pinned hashes, counts and all scope flags; it does not rerun the engine or make the unsigned report independently trustworthy. You can repeat this check from the repository root, for example:

```sh
python3 tests/verify_synthetic_report.py "$out/synthetic-capacity.json" --platform linux-amd64
```

Use `linux-arm64` for ARM64, or in PowerShell `py -3 tests/verify_synthetic_report.py (Join-Path $out "synthetic-capacity.json") --platform windows-amd64`. Add `--provenance existing` explicitly when the report used an existing executable, not an archive verified during that run. A mismatch stops with no claim of success.

### Exact commands

If you verified the official binary independently, run from the repository root:

```sh
cd tests/fixtures/synthetic-capacity
promtool --version
promtool check rules alert.rules.yml
promtool test rules alert.test.yml triage-counterexamples.test.yml
```

For the optional deterministic analyst worksheet, from the repository root check that PyYAML is available:

```sh
python3 -c "import yaml; print(yaml.__version__)"
python3 tests/replay_synthetic_case.py
```

If unavailable, create an isolated virtual environment and install PyYAML 6.0.3 ([official package](https://pypi.org/project/PyYAML/6.0.3/)). This version was used for local validation.

```sh
python3 -m venv .venv-case
.venv-case/bin/python -m pip install PyYAML==6.0.3
.venv-case/bin/python tests/replay_synthetic_case.py
```

Windows PowerShell equivalents:

```powershell
py -3 -m venv .venv-case
.\.venv-case\Scripts\python.exe -m pip install PyYAML==6.0.3
.\.venv-case\Scripts\python.exe tests/replay_synthetic_case.py
```

The worksheet emits six rows from the reviewed **original** fixture and labels them `DECLARED_FIXTURE_EXPECTATIONS_ONLY`; it is not a second rule engine or evidence of independently observed values. Do not mount these files into live Compose or send a notification.

</details>

## Evidence — 30 December 2026

| Check | Result |
| --- | --- |
| Original fixture revision (preserved) | [f5b5db1](https://github.com/JimBLogic/defensive-homelab-blue-team/tree/f5b5db1e9ee340daa11516d4559f482f2212eeb2/tests/fixtures/synthetic-capacity) |
| Verified local tool | Promtool 3.13.1, Linux amd64; official release archive SHA-256 `962b812371aff838d152b6ff2d56fdb7a6396f5542f48ebf73421b9721f0d103` |
| Rule parser | SUCCESS: 1 rules found |
| Original fixture | SUCCESS, 4 named groups: 11 firing-state expectations + 9 PromQL expectations (20 declared assertions) |
| Supplementary fixture | SUCCESS, 4 named groups: 9 firing-state expectations + 14 PromQL expectations (23 declared assertions) |
| Combined | 8 groups, 20 alert expectations + 23 query expectations = 43 declared assertions; both file-level aggregate SUCCESS |
| Independent negative control (Linux amd64) | Temporary copy only: expected sample age 119 s, calculated 120 s; Promtool exit 1. Original files rerun successfully (exit 0; hashes unchanged). |
| Hosted cross-platform execution (initial candidate) | [GitHub Actions run 52823452015](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52823452015): Linux amd64, Linux arm64, Windows amd64 PASS; no physical Pi/WSL/device test. |
| Rule SHA-256 | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| Original fixture SHA-256 | `42d7f06689ec4b3cba9fb18eb8dfc309d634d48bd1170b421c0e9bbb3de42bca` |
| Supplement SHA-256 | `bfe72187a1d62fe8effb029b47d941f0e04a2093ece5562398524a8ef14a8628` |

Promtool reports aggregate SUCCESS, not a separate numbered result for each assertion. These are declared expectations checked by an offline rule engine, not 43 real alerts or 43 devices. References: [Prometheus rule unit tests](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) and [alerting rule semantics](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/). The [analyst case](analyst-case.md) documents the decisions and limitations.
