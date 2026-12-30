# Skills and evidence

[Español](skills-and-evidence.es.md) · [Homelab overview](../README.md) · [Verification record](synthetic-soc-validation-2026-12-30.md)

A quick guide for reviewers and learners: five defensive capabilities, each linked to evidence or a reproducible procedure, not a claim of professional SOC employment.

| Capability | What to inspect |
| --- | --- |
| Understand monitoring architecture and trust boundaries | [Architecture](architecture.md) and [runtime exceptions](../security/runtime-exceptions.md): distinguish collection, visualisation, availability, configured isolation and verified isolation. |
| Validate detection logic offline | [Capacity case](../exercises/005-detection-rule-tuning/synthetic-capacity/README.md): 8 groups, 43 declared assertions verified in aggregate; [separate freshness comparison](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.md): 5 groups, 69 declared assertions, verified in aggregate. |
| Triage evidence quality, not just warnings | [Analyst case](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md): measured threshold clearance versus missing, retained or invalid values; keep uncertainty explicit; [optional 25-cell sensitivity study](../exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.md) compares trade-offs, not an optimal policy. |
| Make testing reproducible | [Portable runner](../tests/run_synthetic_capacity.py), [report readback](../tests/verify_synthetic_report.py) and [hosted cross-platform CI](https://github.com/JimBLogic/defensive-homelab-blue-team/actions/runs/52825748152): fixed archive and fixture hashes, explicit provenance, offline evaluation without a running stack. |
| Justify a decision and handoff | [Simulated L2 handoff](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md#simulated-l2-handoff-not-sent) and [interview practice](../exercises/005-detection-rule-tuning/synthetic-capacity/analyst-practice.md): evidence, decision, unknowns and a specific investigation question. |

**Evidence boundary:** fictional cases and repository checks demonstrate rule semantics and analytical reasoning. The [historical WSL2 pilot](validation-wsl2-2026-11-04.md) is documented separately. Complete operational Exercise 001, actual detection tuning in Exercise 005, FS-001 and physical Raspberry Pi validation remain open. No live incident, notification, remediation or SOC employment is claimed. [Operational exercise requirements](../exercises/001-baseline-health-review/README.md#completion-criteria).
