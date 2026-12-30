# Verification record · Synthetic SOC case, 30 December 2026

[Español](synthetic-soc-validation-2026-12-30.es.md) · [Skills and evidence](skills-and-evidence.md) · [Quick analyst case](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md)

**Scope:** local and hosted execution of deliberately fictional Prometheus fixtures. The rules did not monitor a real host or send alerts. No operational exercise, tuning, notification system or physical Raspberry Pi validation was completed; FS-001 remains open.

## Chronology

Each row adds a distinct experiment. Shared rules and repeated controls are not unique real-world events.

| Milestone | Source and implementation | Observed verification |
| --- | --- | --- |
| 1 · Triage: warning state versus usable evidence | [PR #25](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/25) · [Case and fixtures](../exercises/005-detection-rule-tuning/synthetic-capacity/README.md) | 8 groups / 43 declared assertions. Local and hosted engine aggregate SUCCESS. Temporary expectation mismatch rejected, original fixtures passed again. |
| 2 · Sample-age condition | [PR #26](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/26) · [Separate comparison](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.md) | 5 groups / 69 declared assertions. Original and separate experimental rule; aggregate SUCCESS on three hosted platforms. Temporary 59-second limit failed intended boundary controls; unchanged sources passed again. |
| 3 · Bounded sensitivity and evidence navigation | [PR #27](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/27) · [25 fixed policy/scenario combinations](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.md) | 5 groups / 209 declared assertions (200 firing, 9 age); aggregate SUCCESS on three hosted platforms. No empirical rates or optimal age limit inferred. |

## Fixed source and hosted readback

The combined final experiment source as published in [merge ba9663c](https://github.com/JimBLogic/defensive-homelab-blue-team/commit/ba9663c87461d6f789445d30b407b3accea38fa4) was rechecked by [main branch CI](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827388693) and [repository validation](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827388659). The corresponding [PR #27 CI](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52827164014) independently recorded three native Promtool 3.13.1 platform labels, the official archive hash checks, original and separate comparison results, and the same generated sensitivity fixture SHA-256:

`5015a236df63e606b2e8ba6fca41fcb9f28a5b002540c5ba10824462a12f60b1`

| Hosted platform | Original · 43 | Comparison · 69 | Matrix · 209 |
| --- | --- | --- | --- |
| Linux amd64 | SUCCESS | SUCCESS | SUCCESS |
| Linux arm64 | SUCCESS | SUCCESS | SUCCESS |
| Windows amd64 | SUCCESS | SUCCESS | SUCCESS |

The original fixed rule and fixture hashes were unchanged. The downloadable, unsigned sanitized report artifacts cover **only the original 43-assertion experiment**. The comparison and generated matrix are separately recorded in the job logs, not appended to that report. A passed engine aggregate is not an exported individual observation; the matrix values are derived from the collectively passed expectations of the independent reference model.

Repository validation at that source: **96 Python tests**, plus actual Compose configuration rendering and static guards. This is not a running-stack test. Hosted arm64 does not establish physical Raspberry Pi support; hosted Windows does not establish deployment on a particular Windows 11 / WSL2 workstation.

## Safe reproduction and future proof

- Start with the [offline quickstart](../exercises/005-detection-rule-tuning/synthetic-capacity/README.md#reproduce) for the beginner path.
- Use the [separate comparison](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.md#reproduce-the-comparison) and [optional matrix](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.md#reproduce-advanced-optional) only to study the trade-off; no rule is recommended for a real deployment.
- The model-to-document check verifies both numerical tables, both localized SVGs and the accessible descriptions; it detects documentation drift, not new Promtool correctness. A separate historical mirror check protects WSL2 timestamps, resource samples and finding status tokens in the English/Spanish report. A language mirror still needs human review for semantic accuracy.
- Operational closure requires the [authorized operator walkthrough](../exercises/001-baseline-health-review/operator-guide.md), actual observations and private human review. See the [completion criteria](../exercises/001-baseline-health-review/README.md#completion-criteria).
