# Defensive Homelab Blue Team

<picture>
  <source media="(max-width: 979px)" srcset="media/banner.compact.en.svg">
  <img src="media/banner.en.svg" alt="Defensive Homelab Blue Team · defensive lab, operational validation pending">
</picture>

[English](README.md) · [Español](README.es.md) · [JimBLogic portfolio](https://jimblogic.github.io/)

**Documented defensive baseline · operational validation in progress**

A reproducible, local-first Docker lab designed for a Raspberry Pi 4 and Linux/Windows WSL2 learning. It demonstrates how to observe service health, reason about failures, document security boundaries and collect evidence. The Pi deployment and Exercise 001 are not yet verified.

**First review:** [30-second analyst case](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md#decision-in-30-seconds) · [Five skills and evidence](docs/skills-and-evidence.md)

## Start here

| I want to… | Go to |
| --- | --- |
| Understand the lab in 90 seconds | [Architecture and status below](#lab-at-a-glance) · [Skills and evidence](docs/skills-and-evidence.md) |
| Inspect real pilot evidence | [WSL2 observations and FS-001 recovery](#evidence-timeline) |
| Reproduce the current main branch | [Deployment guide](deploy/README.md) · [Repository checks](#reproduce-and-validate) |
| Review the guided Windows/Linux candidate | [Pinned candidate quickstart](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/quickstart.md) (not merged or runtime-validated) |
| Practise documenting an SOC decision safely | [FS-001 evidence pack: offline workflow](exercises/001-baseline-health-review/fs001-evidence-pack.md) (synthetic only; operational result not verified) |
| Run the next SOC exercise | [Operator walkthrough (EN/ES)](exercises/001-baseline-health-review/operator-guide.md) · [Exercise queue](#exercise-queue) |
| **See a reproducible synthetic SOC triage case** | [Analyst case: an alert disappearing is not recovery](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md) · [Run the offline checks](exercises/005-detection-rule-tuning/synthetic-capacity/README.md#reproduce) (synthetic only) |

## Lab at a glance

<picture>
  <source media="(max-width: 979px)" srcset="media/architecture.compact.en.svg">
  <img src="media/architecture.en.svg" alt="Node Exporter supplies metrics to Prometheus and Grafana; Uptime Kuma checks availability separately; the operator correlates evidence.">
</picture>

[Open full-size diagram](media/architecture.en.svg)

The LITE Compose configuration has four default services. This repository's Mermaid diagram is a project-specific illustration of design intent, not an upstream vendor diagram, screenshot, or reconstruction of the physical home network.

<details>
<summary>Detailed architecture and management boundaries (Mermaid)</summary>

```mermaid
flowchart LR
    H["Authorized Linux / WSL2 host"] --> E["Node Exporter: host metrics"]
    E --> P["Prometheus: collect and store"]
    P --> G["Grafana: view and investigate"]
    U["Uptime Kuma: availability checks"] --> A["Operator: assess evidence"]
    G --> A
    B["Local-only management interfaces"] --- G
    B --- P
    B --- U
```

</details>

**Reading the diagram:** [Node Exporter](https://prometheus.io/docs/guides/node-exporter/) supplies Linux engine/host-view metrics to [Prometheus](https://prometheus.io/docs/introduction/overview/); [Grafana queries Prometheus](https://grafana.com/docs/grafana/latest/datasources/prometheus/). [Uptime Kuma](https://github.com/louislam/uptime-kuma) separately records availability. The three management interfaces bind to loopback by default; Node Exporter has no published host port and uses an internal metrics network. This is the configured design, not proof of actual firewall or network isolation.

[Detailed architecture and trust boundaries](docs/architecture.md) · [LITE vs FULL](docs/lite-vs-full.md).

## Evidence timeline

| Date / environment | Evidence | Conclusion |
| --- | --- | --- |
| 4 Nov 2026 · WSL2 / Docker Desktop | [Four running services; two timestamped observations](docs/validation-wsl2-2026-11-04.md) | Historical pilot recorded degraded filesystem telemetry (FS-001). |
| 5 Nov 2026 · WSL2 recovery experiment | [PR #18, final functional storage queries](https://github.com/JimBLogic/defensive-homelab-blue-team/pull/18) | 9 positive size series, 9 non-negative available series, 4 non-temporary size series; 0 matching duplicate/mountinfo errors in 58 bounded log lines. Functional recovery verified at observation time. |
| 29 Dec 2026 · Linux offline candidate | [Pinned validation record](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/guided-validation-2026-12-29.md) | 43/43 unit tests and real Compose rendering reported; no daemon or target runtime exercised. |
| 30 Dec 2026 · synthetic rule evaluation | [Storage capacity case and counterexamples](exercises/005-detection-rule-tuning/synthetic-capacity/README.md) | 8 groups, 43 declared assertions; 20 original + 23 supplements. No real disk or operational alerts. |
| 30 Dec 2026 · separate freshness comparison | [Warning and sample-age trade-off](exercises/005-detection-rule-tuning/synthetic-capacity/freshness-comparison.md) | 5 groups, 69 declared assertions, offline aggregate SUCCESS on three hosted platforms. No live tuning. |
| 30 Dec 2026 · bounded synthetic sensitivity study | [25-cell comparison](exercises/005-detection-rule-tuning/synthetic-capacity/freshness-sensitivity.md) | 5 groups, 209 declared expectations; local and hosted aggregate SUCCESS on three platforms. [Verification record](docs/synthetic-soc-validation-2026-12-30.md). No real-world rate or optimal threshold inferred. |

**FS-001:** the original 4 Nov report remains a valid historical degraded observation. PR #18 is still draft/unmerged; the 5 Nov recovery does not establish sustained stability, the physical Windows disk, Raspberry Pi health, or completion of Exercise 001.

## Operational evidence

**No completed operational exercise is published yet.** Raspberry Pi: NOT TESTED. Only human-reviewed completed reports under `exercises/` count; static tests and the WSL2 pilot cannot close Exercise 001. The repository status label **Documented defensive baseline · operational validation in progress** describes the documented deployment design, not native operational validation.

## Exercise queue

| Exercise | Status | Deliverable |
| --- | --- | --- |
| [001 — Baseline Service Health Review](exercises/001-baseline-health-review/README.md) | IN PROGRESS / NOT VERIFIED | Read-only collection, review, findings and trust-boundary verification. |
| [002 — Authentication triage](exercises/002-authentication-triage/README.md) | PLANNED | Correlate authentication events with approved test activity. |
| [003 — Process / PowerShell investigation](exercises/003-process-or-powershell-investigation/README.md) | PLANNED | Reconstruct a process tree and justify classification. |
| [004 — Network / DNS investigation](exercises/004-network-dns-investigation/README.md) | PLANNED | Correlate controlled network evidence with a process. |
| [005 — Detection-rule tuning](exercises/005-detection-rule-tuning/README.md) | OFFLINE CASE VERIFIED / OPERATIONAL PENDING | [Synthetic analyst case](exercises/005-detection-rule-tuning/synthetic-capacity/analyst-case.md); actual before/after tuning remains pending. |

Use the [same case template](exercises/_investigation-template.md). ATT&CK mappings require observed behavior, supporting telemetry and stated confidence; a service-health review normally has no ATT&CK mapping.

## Security and privacy decisions

- LITE supplies four core services with conservative resource limits. FULL increases limits; optional cAdvisor (`containers`), AdGuard Home (`dns`) and CrowdSec (`detection`) profiles require separate review.
- Management interfaces bind to `127.0.0.1`; Node Exporter and cAdvisor publish no host ports. SSH forwarding is the documented administrative path. Runtime host/firewall validation remains necessary.
- `no-new-privileges`, explicit candidate image tags, and log rotation are configured. Tags alone do not prove immutable digests or ARM64 support.
- Node Exporter's host PID namespace and read-only host-root bind are explicit exceptions. cAdvisor's privileged mode and host mounts are higher-risk (even a read-only `/var/run` mount can expose the Docker socket) and remain disabled for Exercise 001. See [runtime exceptions and stop conditions](security/runtime-exceptions.md).
- Real credentials, configurations, raw logs, DNS histories, packet captures and device-specific screenshots stay private. Publish only reviewed, minimized summaries.

## Reproduce and validate

The current `main` branch is the manual baseline. Start with the [deployment and prerequisites guide](deploy/README.md). On an authorized Linux lab host, after setting up the matching stack, the existing read-only review entry point is:

```bash
cd deploy
./scripts/preflight-check.sh lite
./scripts/verify-stack.sh lite
python3 scripts/baseline-health-review.py --mode lite --output /tmp/baseline-health-review.json
```

The collector does not install, start, stop or reconfigure services. It projects known fields into a sanitized report, refuses output inside the checkout, and never auto-completes an exercise. Exit code 2 means incomplete/manual checks; 1 means a failed check. Review the report privately before completing [Exercise 001](exercises/001-baseline-health-review/README.md).

For source validation from the repository root:

```bash
./deploy/scripts/validate-repository.sh
python3 -m unittest discover -s tests -v
```

Compose rendering requires Docker Compose; use `REQUIRE_COMPOSE=1` to fail when unavailable. See [historical validation](docs/validation-2026-10-08.md). For the separate Windows/WSL2 and native Linux guided candidate, consult the pinned quickstart above. Do not confuse offline validation with successful native deployment.

## Reference library

[Roadmap](docs/roadmap.md) · [SIEM / telemetry roadmap](docs/siem-telemetry-roadmap.md) · [Image version matrix](docs/version-matrix.md) · [Lessons learned](docs/lessons-learned.md)

[Hardening](security/hardening-checklist.md) · [Logging and monitoring](security/logging-and-monitoring.md) · [Backups and restore](security/backup-strategy.md) · [Tool selection](blue-team-tools/tool-selection.md) · [Bitcoin / Lightning privacy lessons](bitcoin-security/opsec-notes.md)

[Evidence sanitisation](exercises/SANITISATION.md) · [Security reporting](SECURITY.md)

**Build less. Operate more. Evidence > claims.**
