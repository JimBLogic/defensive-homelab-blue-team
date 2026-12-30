# Analyst case · An alert disappearing is not recovery

[Español](analyst-case.es.md) · [Experiment and reproduction](README.md) · [Exercise 005](../README.md) · [Exercise 001](../../001-baseline-health-review/README.md) · [Practice five analyst decisions](analyst-practice.md)

**OFFLINE SYNTHETIC CASE — NOT OPERATIONAL EVIDENCE.** This case rehearses analyst decisions using fictional storage percentages. Exercise 001, operational Exercise 005 and FS-001 remain open. No live alert, disk operation, delivered notification, real incident or host impact is claimed.

## Decision in 30 seconds

At simulated minute 3 both warning scenarios fired after two minutes below 15%. At minute 4 both stopped firing, but the evidence differed: lifecycle measured exactly 15%, outside the warning condition; firing-then-missing became stale. The first is a measured threshold clearance; the second is **unknown, not healthy**. At minute 5 a fresh fictional 35% value supports a measured return in the latter scenario. Neither proves sustained operational recovery.

![Synthetic timelines: same warning at minute 3, measured 15% vs stale at minute 4, valid input returns at minute 5](../../../media/synthetic-capacity-timeline.en.svg)

## Evidence and timeline

Scope: standalone Promtool evaluation of [the rule](../../../tests/fixtures/synthetic-capacity/alert.rules.yml), [original fixture](../../../tests/fixtures/synthetic-capacity/alert.test.yml) and [supplemental counterexamples](../../../tests/fixtures/synthetic-capacity/triage-counterexamples.test.yml), not a live exporter. The window is **relative fixture time, not UTC or wall-clock timestamps**. The rule evaluates once per minute, applies `lab="synthetic"`, and requires an eligible nonnegative query value below 15% for 2 minutes. It does not assert sample freshness. Severity `warning` comes from the rule, not a real incident assessment. The threshold is educational.

| Relative minute | Evidence ID | Measured-return scenario | Missing-data scenario | Simulated decision |
| --- | --- | --- | --- | --- |
| 0 | fixture inputs | 35%, no firing | 35% input | Establish baseline only |
| 1–2 | lifecycle pending assertion at 1m | 14%; pending confirmed at 1m; no firing at 1m or 2m | 14% input | Monitor elapsed duration; impact unknown |
| 3 | `lifecycle-m3` / `firing-then-missing-m3` | 14%, firing | 14%, firing | Record warning; verify scope and freshness |
| 4 | `lifecycle-m4` / `firing-then-missing-m4` | 15%; measured boundary and no firing | Stale; `absent(...) = 1`, no firing | Measured clearance vs keep open for missing telemetry |
| 5 | `lifecycle-m5` / `firing-then-missing-m5` | 35% input; no firing | 35% queried; no firing and absence query returns no samples | Record measured return; verify continuity before operational closure |

Evidence IDs link the narrative to the [declarative replay](../../../tests/replay_synthetic_case.py), not real incident IDs. Inputs and asserted queries are distinct: a series value is not a recorded query unless the fixture checks it. The original [30 Dec 2026 verification](README.md#evidence--30-december-2026) records Promtool 3.13.1 on Linux amd64, four groups with 11 firing-state and 9 PromQL assertions. The supplementary fixture adds 4 groups and 23 declared checks; combined 8 groups and 43 declared checks verified in aggregate. The replay script interprets selected declared evidence in the **original** fixture; it does not execute PromQL, replace Promtool, independently measure a host or assert runtime verification. Aggregate SUCCESS is not 43 delivered alerts. Native execution of this fixture on the user’s Windows/WSL2 and Raspberry Pi remains unverified.

## Counterexamples to a warning-only decision

![Additional fictional cases: retained low sample of age 120 seconds, absent or invalid evidence, and fresh measured 35%](../../../media/synthetic-capacity-quality.en.svg)

| Additional fixture case | Verified observation | Decision |
| --- | --- | --- |
| Omitted samples | At minute 3, 14% is retained through lookback; age 120 seconds, warning firing. At minute 4 explicit stale marker makes the series absent; at minute 5 fresh 35%, age 0. | Firing is not freshness. An omitted scrape (`_`) is not the same as explicit `stale`. Keep uncertainty until a fresh valid measurement returns. |
| Invalid high value | 110% at minute 4; no firing. 35% measured at minute 5, age 0. | No warning does not make an invalid sample healthy. |
| Invalid low value | −5% at minute 4; no firing. 35% measured at minute 5, age 0. | Reject invalid evidence; require measured return. |
| Separate lifecycle replica | Minute 2 pending explicitly tested; minute 4 has 15% input and directly queried age 0; minute 5 directly queried 35%. | Confirm semantics without inventing assertions in the original case. |

These cases are separate fixture groups, not successive events on a device. See [Prometheus querying basics](https://prometheus.io/docs/prometheus/3.13/querying/basics/) and [rule unit tests](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/).

## Triage and disposition

- Initial hypothesis: the synthetic warning represents a persistent low value. Competing explanation after it disappears: missing or stale telemetry rather than measured clearance. The measured value and tested absence query distinguish the two at minute 4.
- Classification: synthetic Benign Positive for both expected firing states at minute 3. At minute 4 lifecycle has measured threshold clearance; the stale branch is **Inconclusive** about capacity until a usable sample returns. Do not classify missing telemetry as a false positive, normal capacity, or proof of compromise.
- Impact: none measured on a real host. Capacity, workload, service availability, cause and real user impact remain unknown. No containment or remediation performed. ATT&CK: not mapped; no adversary behavior.
- Escalation (simulated): retain the stale branch as unresolved at 4m. Ask the platform/operator to confirm the intended filesystem, scrape freshness, exporter health and service impact through approved read-only evidence. Escalate if verified service impact or a significant unexplained telemetry gap warrants it; otherwise continue bounded observation under local procedures. Record both changes and actual collection timestamps in a real case.
- Operational closure gate: identify the actual affected filesystem and metric scope; obtain a fresh valid measurement and a subsequent consistent observation; establish scrape continuity, service impact and documented disposition; verify any actual corrective action and record limitations. For Exercise 001 satisfy its two-observation and manual evidence requirements. The fixture evaluates rule semantics only and cannot close FS-001.

## Simulated L2 handoff (not sent)

Synthetic warning expected at 3m for both cases. At 4m lifecycle reached the 15% threshold (`lifecycle-m4`); the other series was stale (`firing-then-missing-m4`, absence confirmed). At 5m the latter measured 35% (`firing-then-missing-m5`). Confidence is high in fixture semantics, not in any real host or incident. No operational action was taken. If this were real, can L2 establish whether the measurement path and filesystem identity remained valid across the gap, and whether service impact occurred? Keep unknown states explicit until corroborated.

## Lesson and next step

A healthy graph or warning-free rule is insufficient without usable evidence. Distinguish warning state, measurement availability, freshness, validity and measured clearance; never silently set missing values to zero or normal. No before/after tuning was performed. Any later rule change must retain intended-positive controls and document rollback. Reproduce the [offline fixture](README.md#reproduce) without deploying it, then use the [operational exercise checklist](../../001-baseline-health-review/README.md#completion-criteria) on an authorised lab only.
