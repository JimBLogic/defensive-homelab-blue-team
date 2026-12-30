# Synthetic storage capacity alert · offline experiment

[Español](README.es.md) · [Exercise 005](../README.md) · [Exercise 001](../../001-baseline-health-review/README.md)

**Verified synthetic fixture, not an operational SOC case.** Exercise 001, Exercise 005, FS-001 and PR #20 remain pending. No disk was filled, no real metric was collected, no alert was delivered and no running monitoring stack was modified.

## What happens

The isolated rule evaluates the fictional metric `homelab_synthetic_filesystem_available_percent{lab="synthetic"}` once per minute. A valid sample below 15% for two minutes triggers a warning; exactly 15% is outside the warning condition. Negative values, values above 100%, and unrelated labels are not treated as valid low-capacity alerts. This threshold is an educational example, not a recommendation for every real filesystem.

```mermaid
flowchart TD
    A["Synthetic sample"] --> B{"Usable evidence?"}
    B -- No --> U["Unknown: investigate telemetry"]
    B -- Yes --> C{"Available < 15%?"}
    C -- No --> N["No firing: measured normal margin"]
    C -- Yes --> P["PENDING: hold 2 min"]
    P -- "Condition persists" --> F["FIRING: warning"]
    P -- "Measured value returns to normal" --> N
    F -- "Measured normal return" --> R["Recovery supported by sample"]
    F -- "Sample becomes stale" --> U
```

| Simulated minute | Lifecycle fixture available | Firing-then-missing fixture available |
| --- | --- | --- |
| 0 | 35% · no firing | 35% · no firing |
| 1 | 14% · pending | 14% · pending |
| 2 | 14% · not yet firing | 14% · not yet firing |
| 3 | 14% · firing | 14% · firing |
| 4 | 15% · no firing, measured boundary | Stale · no firing, **unknown** |
| 5 | 35% · no firing | 35% · no firing, measured normal return |

The crucial distinction is at minute 4. A disappearance of the alert does not by itself prove recovery. The stale scenario becomes absent (`absent(...) = 1`); a subsequent usable sample of 35% supports a measured return to normal in this synthetic experiment only.

## Reproduce

Use the official [Prometheus 3.13.1 release](https://github.com/prometheus/prometheus/releases/tag/v3.13.1) for the applicable platform, verify the release archive checksum before extracting, and put `promtool` on PATH. Windows PowerShell, WSL2 and Linux can use the same commands from the repository root; Windows/Pi execution has not yet been verified.

```sh
cd tests/fixtures/synthetic-capacity
promtool --version
promtool check rules alert.rules.yml
promtool test rules alert.test.yml
```

No running Prometheus server, Docker, scrape target, remote endpoint or real disk workload is required for the tests. The release download is separate from the offline evaluation. Do not mount these files into live Compose or send a notification.

## Evidence — 30 December 2026

| Check | Result |
| --- | --- |
| Exact fixture revision | [f5b5db1](https://github.com/JimBLogic/defensive-homelab-blue-team/tree/f5b5db1e9ee340daa11516d4559f482f2212eeb2/tests/fixtures/synthetic-capacity) |
| Verified tool | Promtool 3.13.1, Linux amd64; official release archive SHA-256 `962b812371aff838d152b6ff2d56fdb7a6396f5542f48ebf73421b9721f0d103` |
| Rule parser | SUCCESS: 1 rules found |
| Unit fixtures | SUCCESS, 4 named groups: 11 firing-state expectations and 9 PromQL expectations (20 declared assertions total) |
| Rule SHA-256 | `2d2e280b8965c284c6b94230d9602c09cdc76de4ab48eb635d9b03c06974e4f9` |
| Fixture SHA-256 | `42d7f06689ec4b3cba9fb18eb8dfc309d634d48bd1170b421c0e9bbb3de42bca` |

The runner reports aggregate SUCCESS, not a separate numbered result for each assertion. These are unit-level expected-vs-observed checks, not 20 real alerts or 20 devices. See [rule](../../../tests/fixtures/synthetic-capacity/alert.rules.yml) and [fixture](../../../tests/fixtures/synthetic-capacity/alert.test.yml). References: [Prometheus rule unit tests](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) and [alerting rule semantics](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/).

## Triage worksheet (synthetic only)

| Question | Decision |
| --- | --- |
| What triggered the warning? | Record the metric, label, threshold and two-minute duration. |
| Is the warning persistent? | Verify expected/observed pending and firing states. |
| Is the alert gone because of recovery or missing data? | Require a valid measured sample; if absent, investigate telemetry, do not claim recovery. |
| What happened to the boundary/invalid controls? | No unwanted firing. Invalid evidence is not proof of health. |
| What action occurred? | Only rule evaluation and documentation; no corrective action on a host. |

A possible simulated handoff: the warning fired as designed; the stale case stopped firing without evidence of recovery; a later synthetic normal sample confirmed measured return. In a real case, establish the affected filesystem, data freshness, workload and actual service impact before escalation. No physical host, notification delivery, Wazuh tuning, ATT&CK behavior or live incident was verified. Resume operational exercises only after the actual prerequisite evidence is reviewed.
