# Exercise 001 — operator walkthrough

[Español](operator-guide.es.md) · [Exercise specification](README.md) · [Evidence register](evidence-summary.md)

**READY FOR OPERATOR REVIEW · LIVE RESULT NOT VERIFIED.** This is a checklist, not a result or a claim that the historical FS-001 issue is closed. Work on an authorized lab only. Do not change a daily-use workstation or fill a real disk to manufacture a finding.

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

## 2.1. Collect two private LITE samples

**Windows 11.** In PowerShell, check that Ubuntu shows version 2 and open that distribution. Stop and record a blocker if WSL2 or Docker Desktop integration is missing. Do not install a second engine. Use the Linux home directory outside Windows-mounted drives.

```powershell
wsl --list --verbose
wsl --status
wsl -d Ubuntu
```

**Ubuntu on WSL2 and native Linux.** In a regular interactive Bash session, from the root of the deployed revision, record the following results privately. Check for Python 3.9 or later, Compose v2 and a local Linux engine. Stop if you find unexplained configuration changes, a different project, optional profiles or an additional mount override the collector does not account for. Keep any private WSL2 exception and use only applicable manual queries. Docker Desktop measures its Linux VM. Raspberry Pi requires a separate on-device review.

```bash
git rev-parse HEAD
git status --short
python3 --version
docker info --format '{{.OSType}}/{{.Architecture}}'
docker compose version
```

Privately confirm the identity of the lab and all four containers before A and after B. Allow at least five minutes of steady operation before A to populate the CPU query window. Run each block separately. Collector exit 2 is normal when manual checks remain. Stop if the report was not created. For a failure, keep the evidence and decide whether it is safe to continue. Do not restart or repair anything between samples.

### Path A · Existing LITE with both standard Compose files

Use this path only if the project, `compose.yaml`, `compose.lite.yaml` and private environment all match. Create a new directory. Stop if the command does not print its path.

```bash
umask 077
pair_dir="$(mktemp -d "$HOME/health-001.XXXXXXXX")"
test -n "$pair_dir" && test -d "$pair_dir" && printf '%s\n' "$pair_dir"
```

```bash
a="$pair_dir/A.json"
b="$pair_dir/B.json"
python3 deploy/scripts/baseline-health-review.py --mode lite --output "$a"
printf 'A exit = %s\n' "$?"
test -s "$a" && date -u
```

If A exists and it is safe to continue, allow five minutes before B.

```bash
sleep 300
python3 deploy/scripts/baseline-health-review.py --mode lite --output "$b"
printf 'B exit = %s\n' "$?"
test -s "$b" && date -u
```

### Path B · Guided candidate already installed

From the pinned guided revision above, check the four services. If the status is unexpected, stop before collecting A. Each collection creates a separate private directory.

```bash
bash Run-Homelab.sh status
```

```bash
bash Run-Homelab.sh collect
printf 'A exit = %s\n' "$?"
```

Check the first file before continuing.

```bash
sleep 300
bash Run-Homelab.sh collect
printf 'B exit = %s\n' "$?"
```

When prompted, enter the absolute local paths to the two `health-review.json` files without quotes. Use the two `run-context.json` files only for a private comparison of versions. They contain context rather than observations.

```bash
read -r -p 'A (health-review.json) > ' a
read -r -p 'B (health-review.json) > ' b
```

### Both paths · Compare A and B offline

In the same terminal, enter the root of the checkout that contains the [comparison tool](../../deploy/scripts/compare-health-reviews.py). This can be a separate copy to preserve a guided installation. Keep the deployed revision unchanged. The tool only reads the two reports and prints a local summary.

```bash
python3 deploy/scripts/compare-health-reviews.py "$a" "$b"
printf 'A/B exit = %s\n' "$?"
```

| Exit | Action |
| --- | --- |
| 0 · `READY_FOR_REVIEW` | Review BH-01–14. The exercise remains in progress. |
| 1 · `FINDINGS` | Review failures, restart increases or OOM. An increase alone cannot establish cause. Check `incomplete` too. |
| 2 · `INCOMPLETE` | Some observations are unavailable or a counter decreased. A null value means missing evidence. |
| 3 · `INVALID_PAIR` | Check original private files, UTC order, minimum 300-second separation, revision, collector hash and platform. Keep both originals. |

The hash identifies the collector. Equal counters cannot establish continuity. Document interruptions if a container was recreated, the machine changed or its clock was adjusted. Older reports may represent absent counters as zero. Check them privately. Translated Docker Desktop mounts still require manual review.

### Cross-checks and limits

- **Prometheus.** In *Targets* inspect both jobs, one active instance each, errors and age of the last scrape. In *Query* cross-check the values below and the [CPU, memory and capacity queries](queries-or-commands.md). The first three should each return a single series with value 1. Compare useful filesystems in both samples. A positive count alone cannot identify Docker storage or resolve FS-001.
- **Grafana.** In *Explore* select the Prometheus datasource, check its health and compare a metric on a real panel against the same query and UTC window. Keep labels private.
- **Kuma.** Review an existing approved Prometheus readiness monitor, its interval, heartbeats and interruptions between A and B. The local dashboard redirect confirms HTTP reachability only. Record NOT VERIFIED if history is insufficient.
- **Resources and trust boundaries.** Review OOM, restarts, CPU, memory as a percentage of the limit, actual volumes, retention, bounded logs, ports, users and privileges. Record the decision before the simulated handoff.

```promql
up{job="prometheus"}
up{job="node-exporter"}
node_scrape_collector_success{job="node-exporter",collector="filesystem"}
count(node_filesystem_size_bytes{job="node-exporter",fstype!~"tmpfs|overlay|squashfs"} > 0)
count(node_filesystem_avail_bytes{job="node-exporter",fstype!~"tmpfs|overlay|squashfs"} >= 0)
```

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
