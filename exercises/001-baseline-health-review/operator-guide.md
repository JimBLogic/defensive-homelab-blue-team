# Exercise 001 — operator walkthrough

[Español](operator-guide.es.md) · [Exercise specification](README.md) · [Evidence register](evidence-summary.md)

**READY FOR OPERATOR REVIEW · LIVE RESULT NOT VERIFIED.** This is a checklist, not a result or a claim that the historical FS-001 issue is closed. Work on an authorized lab only. Do not change a daily-use workstation or fill a real disk to manufacture a finding.

Before accessing a live lab, practise the [FS-001 evidence pack](fs001-evidence-pack.md) entirely offline. It validates a fictional timeline and decisions; it cannot complete this exercise.

## 1. Choose one execution path

| Existing installation | New isolated lab |
| --- | --- |
| Identify the exact revision and active Compose files without changing containers. Follow [manual checks](queries-or-commands.md). Preserve any private WSL override; stop if its effective configuration cannot be established. | Read the [pinned guided candidate](https://github.com/JimBLogic/defensive-homelab-blue-team/blob/d735e66d17cfcef6f7e0585fbca0e0da687e4697/docs/quickstart.md). Follow its prerequisites and exact checkout; inspect the configuration before approving a start. It is not merged or runtime-validated. |

Run one platform at a time: Windows 11 via Ubuntu WSL2/Docker Desktop Linux engine; native 64-bit Linux; then Raspberry Pi on actual hardware. Report each separately. Never reuse the same ports for simultaneous projects. No changes to firewall, drivers, firmware, access privileges, existing volumes or optional service profiles are required for this exercise.

```mermaid
flowchart TD
    A["Choose authorized lab and exact revision"] --> B["Prerequisites and expected LITE baseline"]
    B --> C{"Ready and correct scope?"}
    C -- No --> D["Stop; record blocker"]
    C -- Yes --> E["Observation A: record evidence"]
    E --> F["At least 5 minutes of normal operation"]
    F --> G["Observation B: compare"]
    G --> H["Private manual checks"]
    H --> I{"Mandatory evidence reviewed?"}
    I -- No --> J["Incomplete; no completion claim"]
    I -- Yes --> K["Sanitized review and documented disposition"]
```

## 2. Run the review in order

| Step | Check | Evidence |
| --- | --- | --- |
| 01 | Confirm platform, exact revision, mode and required tooling; record versions locally. | BH-01 |
| 02 | Confirm four expected containers, health, local-only bindings and no unintended services. | BH-02/03/04/14 |
| 03 | Collect observation A using the matching manual collector or guided `collect`. Do not reuse the output filename. | BH-01–14 |
| 04 | Wait at least five minutes of normal operation; collect B in a separate file. No restart or induced fault during this baseline. | BH-09/10/11 |
| 05 | Inspect Prometheus targets / real metric series, Grafana datasource and a live panel, Kuma's approved monitor and history. | BH-05/06/07/08 |
| 06 | Review actual storage location/capacity, bounded logs, restart delta, effective permissions and network boundaries privately. | BH-09/10/11/12/13/14 |
| 07 | Record findings, limitations, disposition and a simulated L2 handoff; review the [publication checklist](../SANITISATION.md). | BH-01–14 |

The [commands and queries](queries-or-commands.md) are the manual reference. For the unmerged candidate, use only its pinned instructions; the commands are not interchangeable. Collector exit 0 means recorded checks passed, 1 means at least one check failed, and 2 means incomplete/unavailable/manual checks; neither exit 0 nor a running container is an exercise completion certificate.

## 3. Decide what the observations mean

| Observation | Disposition |
| --- | --- |
| Everything needed is reviewed with usable evidence | A human can assess whether the exercise completion criteria are met. |
| A check fails, but the cause, impact and actual disposition are documented | Record the finding; do not mark the failed check as passed. |
| A mandatory observation is unavailable or privacy prevents adequate review | NOT VERIFIED; leave exercise incomplete. |
| Unexpected exposure, unexplained restarts, suspected compromise or secret exposure | Stop and assess privately; do not change configuration merely to get a green result. |
| WSL2 filesystem metrics exist | This is evidence about the Linux engine view, not physical Windows storage or Pi health. FS-001 requires its own separate review and disposition. |

## 4. Private worksheet (copy outside Git)

- Platform / environment role / code revision:
- Compose mode and exact effective file set (private):
- Tool and image versions/digests (private):
- Observation A UTC / B UTC / elapsed minutes:
- Expected service count / observed count / health:
- Required targets and actual series availability:
- Grafana datasource + Kuma monitor history:
- Restart delta / OOM / storage headroom / log review:
- BH-01–14: PASS, FAIL, NOT VERIFIED or justified N/A, with evidence IDs:
- Finding, impact, confidence, disposition, action actually taken, verification:
- Simulated L2 handoff (not sent):
- Sanitization reviewer / repository checks / remaining gaps:

Keep both collector reports, raw logs, screenshots and paths private. Share only a minimized aggregate after inspection; no secrets, identities, IP addresses, tokens, private URLs or raw labels. Fill in the [evidence register](evidence-summary.md) only with reviewed observations. Never add mock successful results to a live record.

## 5. Next milestone — controlled alert and recovery (PLANNED)

After the baseline, a separate authorized exercise can use **synthetic test metrics** to represent a disk-capacity warning, without modifying actual storage. Record expected vs observed transition, alert time, triage, recovery, and a negative/control case. A synthetic threshold transition tests a rule and workflow; it does not demonstrate a real disk failure, real attack, or a functioning notification delivery system unless those are separately measured. A standalone [offline synthetic case](../005-detection-rule-tuning/synthetic-capacity/analyst-case.md) has been verified; no live operational test has run for this milestone and no operational result is asserted here. Do not change the live monitoring rules before the separate exercise has its own reviewed scope.

**Success is defensible evidence, not a perfect dashboard.**
