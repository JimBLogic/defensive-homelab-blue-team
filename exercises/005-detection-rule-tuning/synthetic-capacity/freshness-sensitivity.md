# Advanced research · The cost of stricter sample-age limits

[Español](freshness-sensitivity.es.md) · [Two-rule comparison](freshness-comparison.md) · [Original experiment](README.md)

**Offline, bounded, synthetic research only.** How much can a warning change when measurements stop arriving? There is no live telemetry, real notification, operational tuning, or claim that one age limit is optimal.

## The experiment

At one-minute intervals, the fictional series starts at 35% (minute 0) and drops to 14% (minute 1). We omit zero to four subsequent samples, then supply three new 14% samples and a final 15% boundary. Each of the five series is evaluated against the unchanged original and four illustrative maximum-age policies (0, 60, 120 and 180 seconds). The existing 60-second experimental rule remains unchanged; the other three variants exist only in temporary test storage. The two-minute warning duration is constant.

An independent simple reference model computes expectations over the fixed design; pinned Promtool 3.13.1 separately evaluates them. No arbitrary rule inputs or host data are accepted. Five rule-parser checks returned SUCCESS, and the generated comparison fixture returned aggregate SUCCESS on Linux amd64. Five groups / 200 firing-state and 9 sample-age expectations = **209 declared checks**. This additional experiment does not replace the earlier 43- or 69-check files.

![Two synthetic matrices show firing evaluation counts during 0–4 omitted samples and minutes after a fresh sample returns, for the original rule and four fixed maximum-age limits; values are not performance rates](../../../media/synthetic-capacity-sensitivity.en.svg)

## Read the two matrices

These are counts derived from **collectively passed declared expectations**, not independently exported per-evaluation results, and not real-world rates.

**1. Firing evaluations during the omitted interval** (one evaluation each minute). Zero can mean no warning even though capacity is unknown.

| Omitted minutes | Original, no age gate | 0 s | 60 s | 120 s | 180 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1 | 0 | 0 | 1 | 1 |
| 3 | 2 | 0 | 0 | 1 | 2 |
| 4 | 3 | 0 | 0 | 1 | 2 |

**2. Minutes from the first new 14% sample until the first firing at or after its arrival.** Zero includes an already-firing warning or a duration completed at the return; it does not mean zero end-to-end event detection delay.

| Omitted minutes | Original, no age gate | 0 s | 60 s | 120 s | 180 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 1 | 1 | 1 | 1 |
| 1 | 0 | 2 | 0 | 0 | 0 |
| 2 | 0 | 2 | 2 | 0 | 0 |
| 3 | 0 | 2 | 2 | 2 | 0 |
| 4 | 0 | 2 | 2 | 2 | 2 |

Examples: with two omissions, the original fires once during the gap and is already firing when a new low value arrives; the 60-second condition does not fire during the gap and takes two additional minutes to fire after fresh evidence returns. With four omissions the 120- and 180-second conditions initially allow a warning but lose continuity later and require a new duration. A warning disappearing is still not evidence of healthy capacity.

The [verification record](../../../docs/synthetic-soc-validation-2026-12-30.md) links the three-platform CI evidence. The visual parity test checks all 50 cells in each matrix representation against the reference model, across both languages and accessible descriptions; it is not additional engine evidence.

## What we learned, and what we did not

Restricting sample age trades warnings based on retained samples against continuity of the warning condition. In this fixed design the original retains its low observation for all four omitted minutes because the last sample remains in Prometheus's default lookback interval. Explicit stale markers, other evaluation cadences, real scrape latency, actual storage behavior, outage impact and different thresholds are **not** represented by this matrix. The distinct stale fixture is covered in the [earlier comparison](freshness-comparison.md), not conflated with omitted samples.

No empirical frequency, false-positive rate, sensitivity estimate, probability of interruption or optimized policy can be inferred from these 25 deliberately chosen cells. The useful engineering outcome is an explicit, reproducible trade-off to discuss before a human changes a live rule.

## Reproduce (advanced, optional)

From the repository root, confirm Python 3.9 or newer (prefer a maintained release). Use a trusted existing Promtool 3.13.1, either on PATH or with an explicit path. If unavailable, replace the `--promtool ...` argument with `--fetch-official` to explicitly download and verify the same pinned upstream archive; no installation or automatic download. The combined comparison command `tests/run_synthetic_freshness.py --fetch-official --sensitivity` reuses one verified executable for both experiments, keeping their results separate.

```sh
python3 --version
python3 tests/run_freshness_sensitivity.py --promtool /path/to/promtool
```

```powershell
py -3 --version
py -3 tests/run_freshness_sensitivity.py --promtool "C:\path\to\promtool.exe"
```

The runner only writes fixed rules and a generated fixture into private temporary storage, verifies the two source rule hashes, runs five rule-parser checks plus the generated fixture and verifies unchanged bytes afterward. It prints a bounded JSON summary with provenance, declared counts, matrix and explicit no-live flags. Do not mount these files into a running stack.

Fixture generated by the local verified run: SHA-256 `5015a236df63e606b2e8ba6fca41fcb9f28a5b002540c5ba10824462a12f60b1`. Reproduce the same matrix before attributing any change to a policy.
