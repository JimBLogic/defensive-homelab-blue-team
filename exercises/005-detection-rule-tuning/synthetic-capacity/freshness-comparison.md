# Advanced · Does requiring recent samples improve a warning?

[Español](freshness-comparison.es.md) · [Original experiment](README.md) · [Analyst case](analyst-case.md)

**Verified offline comparison of two fictional rules only.** No deployment, no real filesystem, no notifications and no measured change in operational detection quality.

## The question in 30 seconds

The original synthetic rule can continue to evaluate a retained value even if no new measurement arrives. What happens if low values also need to be recent? We retained the original, then tested an **experimental** alternative using the same scripted series. Its maximum allowed sample age is 60 seconds, inclusive; the two-minute duration and below-15% threshold remain unchanged. These are illustrative parameters, not a recommended filesystem policy.

![Three distinct synthetic cases compare the original warning with a 60-second sample-age condition; a missing warning is not evidence of healthy capacity](../../../media/synthetic-capacity-freshness.en.svg)

## What the actual offline engine checked

Promtool 3.13.1 on Linux amd64 evaluated [the original rule](../../../tests/fixtures/synthetic-capacity/alert.rules.yml) alongside the [separate freshness candidate](../../../tests/fixtures/synthetic-capacity-freshness/freshness.rules.yml). One [comparison fixture](../../../tests/fixtures/synthetic-capacity-freshness/freshness.test.yml) supplies identical fictional inputs to both rules. It contains five distinct groups; their relative minutes are not one continuous incident.

| Case and simulated minute | Baseline | Experimental ≤60 s | Analyst decision |
| --- | --- | --- | --- |
| A · fresh 14%, minute 3 | Firing | Firing | Expected warning; fresh low evidence, not actual impact. |
| A · exactly 15%, minute 4 (age 0) | Not firing | Not firing | Measured threshold clearance, not sustained recovery. |
| B · retained 14%, minute 2 (age 60 s) | Not firing | Pending | Eligible for the duration condition; no new observation at that minute. |
| B · retained 14%, minute 3 (age 120 s) | Firing | Not firing | Current capacity unknown. The alternative loses this warning. |
| B · fresh 14% returns at minute 4 | Firing | Pending at 4 and 5; firing at 6 | Fresh evidence returns, but the experimental duration has restarted. |
| C · retained 14%, age exactly 60 s at minute 3 | Firing | Firing | The age allowance includes 60 seconds. |
| D · 15%, −5%, 110% or unrelated label | Not firing | Not firing | Boundary, invalid or out of scope; invalid does not mean normal. |
| E · explicit stale at 4; omitted sample at 5 (absent both) | Not firing | Not firing | Absent telemetry; do not conclude capacity is adequate. |
| E · fresh low returns at 6; persists | Firing at 8 | Firing at 8 | Both warnings require a new duration after explicit staleness. |

The five groups contain **42 firing-state expectations and 27 query expectations (69 declared)**. Both rule parsers returned SUCCESS (one rule each); the comparison file returned aggregate SUCCESS. The previously published files are unchanged: this comparison is additional, not a replacement for their 43 declared assertions.

**Independent negative control:** in a temporary copy only, the candidate age bound was changed from 60 to 59 seconds. Promtool returned exit 1: the expected pending state at minute 2 of case B and expected firing at minute 3 of case C differed. The unchanged comparison and both original files then returned SUCCESS; all five original fixture hashes were unchanged. This tests that the fixture detects the illustrated boundary change.

## The trade-off

The experimental rule no longer fires on the tested 120-second-old low value. This does **not** prove that this suppressed warning would be a false positive on a real host. A delayed or irregular collection path could interrupt the two-minute condition and postpone or suppress a legitimate warning. The separate stale case demonstrates that both rules already lose continuity on explicit staleness.

For real monitoring, determine the expected scrape/evaluation cadence and measurement reliability, preserve independent collection-health evidence, retain a clear unknown state, and evaluate intended positive coverage against actual approved data. This experiment provides no operational false-positive rate, sensitivity estimate or preferred production configuration. The project keeps its original rule; the alternative remains a training fixture only.

The age expression compares evaluation time with sample timestamp; see the official [Prometheus function reference](https://prometheus.io/docs/prometheus/3.13/querying/functions/) and [alerting-rule semantics](https://prometheus.io/docs/prometheus/3.13/configuration/alerting_rules/).

**Optional deeper study:** [25-cell sample-age sensitivity matrix](freshness-sensitivity.md) explores four illustrative age limits and zero to four omissions. It quantifies the trade-off in a fixed fictional design; no operational threshold is recommended.

## Reproduce the comparison

Use the repository root and Python 3.9 or newer (prefer a maintained release; [Python downloads](https://www.python.org/downloads/)). The separate runner uses the same fixed official Promtool archive pins as the original case. It does not install or start services. A changed fixture or wrong version stops the test.

**Windows PowerShell**

```powershell
py -3 --version
py -3 tests/run_synthetic_freshness.py --fetch-official
```

**Linux / WSL2 / 64-bit Linux on Raspberry Pi**

```sh
python3 --version
python3 tests/run_synthetic_freshness.py --fetch-official
```

The optional flag downloads and verifies the official archive in temporary storage. Otherwise, the default is offline: use an existing trusted Promtool 3.13.1 on PATH, or provide its path with `--promtool`. See [the original quickstart](README.md#reproduce) for platform scope and prerequisites. Do not mount either fixture into a running stack.

<details>
<summary>Exact evidence hashes (advanced)</summary>

| File | SHA-256 |
| --- | --- |
| Original rule (unchanged) | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| Experimental rule | `60a520b877d42eb5309dff515d63386e168c5892e150541d0267cb7781691268` |
| Comparison fixture | `d5d45a9216c8b376822d461be3b5634a76647b91d1ac5e40809d310bca5a7038` |

The runner checks these inputs before and after evaluating them. Aggregate SUCCESS is observed; the assertion totals are declared counts. No per-assertion live telemetry or physical-device evidence exists.

</details>
