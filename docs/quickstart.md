# Guided cross-platform LITE quickstart

**Status: candidate; runtime validation on Windows 11 / Raspberry Pi remains pending.**
One four-service baseline, one launcher, two separate Docker projects. No
automatic package or driver installs, no optional profiles, no public listeners,
no real incident or Raspberry Pi health claims.

## Supported targets and prerequisites

| Target | Architecture | Engine |
| --- | --- | --- |
| Windows 11 | x86_64 or ARM64, Ubuntu in WSL2 | Docker Desktop, Linux containers, Ubuntu integration |
| Raspberry Pi 4/5 | 64-bit ARM Linux (Raspberry Pi OS 64-bit or supported Debian/Ubuntu) | Native local Docker Engine + Compose v2 plugin |
| Other Linux | x86_64 or ARM64, supported kernel/distribution | Native local Docker Engine + Compose |

Windows host administrator rights, virtualization and a WSL2-supported kernel
are installation prerequisites, not application privileges. No GPU or
special device drivers are required by the four services. Docker must support
Linux containers and cgroups on the selected host. No Windows-native
containers, 32-bit ARM, macOS Docker Desktop, remote Docker contexts or
Kubernetes deployment are claimed. Pi runtime and ARM64 images must be tested
on-device. These are explicit support *targets*, not test results. See the [candidate validation record](guided-validation-2026-12-29.md).

| Requirement | Guided check |
| --- | --- |
| Bash, Python 3.9+, Git, curl, iproute2 (ss), ripgrep, PyYAML | Required commands and Python import |
| Docker Engine local Linux Unix socket, Compose >= 2.20 | CLI, context, daemon version, OS, matching architecture, reported storage/cgroup driver |
| Memory | At least 3 GiB engine memory, project-defined guard; 8 GB Pi recommended |
| Space | At least 5 GiB available on checkout filesystem; verify actual Docker/Prometheus storage separately |
| Images | Explicit candidate tags in `deploy/.env.example`; local matching architecture and repository digests checked after pull |
| Configuration | Private .env; no ambient deployment/Compose overrides; loopback ports; no optional profiles |

Versions in the example file are reviewed candidate pins, not immutable image
digests. Record the actual versions and digests on each target before claiming
reproducibility. Existing data, image stores and runtime logs stay local.
The installer does not change firewall, BIOS, virtualization, system packages,
kernel, cgroups, driver settings or Docker daemon configuration.

## Windows 11: first time

1. Follow [Microsoft WSL installation](https://learn.microsoft.com/en-us/windows/wsl/install)
   and if necessary run `wsl --install` in an elevated PowerShell. Restart when Windows requests it.
2. Run `wsl --list --verbose` in PowerShell; the selected Ubuntu distribution must be version 2. Use `wsl --status` for current configuration, and follow Microsoft’s instructions for updates only if needed.
3. Install [Docker Desktop using the WSL2 backend](https://docs.docker.com/desktop/features/wsl/).
   Enable integration for Ubuntu in Docker Desktop Settings and select Linux containers.
   Do not install a second Docker Engine inside the same WSL distribution.
4. Open Ubuntu using `wsl -d Ubuntu`. Clone into its own Linux home filesystem,
   **not** a Windows-mounted drive, so file permissions and IO semantics are preserved.
5. The WSL overlay keeps the existing read-only host-root bind but selects
   private propagation. Its metrics describe the Linux engine/VM view, not
   the physical Windows host or a Pi. FS-001 remains an open historical finding.

## Raspberry Pi / native Linux: first time

Use a maintained 64-bit OS and an approved storage mount. Check `uname -m`,
`free -h` and `df -h` locally. For Raspberry Pi OS 64-bit, consult
[Docker Engine on Debian](https://docs.docker.com/engine/install/debian/);
for Ubuntu, [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/).
For other distributions use the matching
[official Docker installation guide](https://docs.docker.com/engine/install/).
Install the official Engine and Compose plugin for the OS and architecture.
Use a normal authorized account that already has local Docker access;
never work around access errors by making the socket world-writable.
Membership/access to the Docker daemon is an administrative security boundary.
Do not format SSDs, alter system networking or modify host privileges to make a test pass.

## Common steps in the Linux shell

On Debian-family Linux or Ubuntu WSL, install missing base prerequisites
only when necessary, from the distribution package manager:

```bash
sudo apt update
sudo apt install git python3 python3-yaml curl ripgrep iproute2
```

Install Docker separately using the upstream route above. Reopen the shell and
check Docker Desktop/Engine availability. Use Git clone (not ZIP) so validation
can record an exact source revision and check ignored/tracked files.

```bash
cd ~ && git clone https://github.com/JimBLogic/defensive-homelab-blue-team.git &&
cd defensive-homelab-blue-team &&
git checkout --detach c25269c33b56ea23169003f38b5c10c8da1fb4bc &&
git rev-parse HEAD
```

Stop unless the SHA printed is exactly `c25269c33b56ea23169003f38b5c10c8da1fb4bc` (the revision of the recorded static tests). The later documentation-only correction does not change that tested launcher. Do not copy the commands below if checkout fails. Run each stage separately, checking its result before continuing; `&&` also stops the sequence on failure.

```bash
bash Run-Homelab.sh prepare &&
bash Run-Homelab.sh check &&
bash Run-Homelab.sh pull &&
bash Run-Homelab.sh start &&
bash Run-Homelab.sh status &&
bash Run-Homelab.sh collect
```

When evaluating an unmerged candidate, check out its exact provided commit before
running the launcher. If a folder already exists, use a separate clone or inspect
its revision; do not overwrite existing data. `prepare` generates a private local
Grafana credential only if .env does not already exist. Existing files are never
overwritten. Read the credential locally when signing in; never paste it into chat
or commit it. The launcher accepts only the LITE template defaults plus unique
local port values and a strong URL-safe local credential. `pull` is the explicit
network-dependent image stage; `start` does not pull or build images implicitly.
If prerequisites are missing or an operation fails, stop and follow the
relevant official instructions above, then repeat `check`. Do not automatically retry
an interrupted start; first inspect status.

Commands are platform-autodetected; optionally specify `--platform wsl` or
`--platform native` to enforce the expected kernel. The native and WSL project
names are separate from one another and the legacy Compose project. They do
not migrate or reuse old named volumes. Do not run both projects on the same
engine with the same ports. They are LITE-only and the optional cAdvisor, DNS
and detection profiles are not exposed by the launcher.

| Command | Changes state? | Meaning |
| --- | --- | --- |
| prepare | Creates a private file if absent | No install or containers |
| check | Read-only checks | Configuration and prerequisites, not runtime health |
| pull | Downloads images | No containers; checks architecture and repository digest presence |
| start | Explicit interactive approval | Starts/resumes LITE, no recreate; existing config and image drift stops; not an update or a health audit |
| status | Read-only | Container counts, not application health |
| collect | Writes private report plus version context outside checkout | Collector exits 1 FAIL or 2 pending / unavailable; review manually |
| stop | Stops only guided project | Retains containers and volumes, never removes them |
| test | Unit tests and repository validation | Static/synthetic; no deployment or image download |

Use `bash Run-Homelab.sh stop` when done. Do not append a volume deletion command.
`bash Run-Homelab.sh test` runs offline unit/source checks; actual Compose
rendering is conditional on Compose availability. This is not a substitute for
live health or Windows/Pi tests. The original LITE/FULL manual flows remain
available under [deployment](../deploy/README.md).

## Access and evidence

Defaults: Kuma http://127.0.0.1:3001, Prometheus http://127.0.0.1:9090 and
Grafana http://127.0.0.1:3000. Use a documented SSH tunnel for a remote Pi;
do not expose dashboards to the LAN/public internet. Configure the approved
Kuma monitor privately. Run two collects at least 5 minutes apart and review
the [Exercise 001 criteria](../exercises/001-baseline-health-review/README.md).
The collector uses the same guided Compose selection as the launcher. It records the selected guided platform in the sanitized report and saves a separate private version/image-ID context receipt. Verify
the platform and project before interpreting the data. A WSL2 run cannot close
the Raspberry Pi exercise. Reports are kept outside the checkout; use the
[sanitisation checklist](../exercises/SANITISATION.md) before publishing any evidence.

The initial Windows/Pi runtime validation must record source SHA, OS/kernel and
engine versions (without host identifiers), actual image IDs/digests and
architecture, service health, telemetry completeness, storage and firewall
review, two observations, and any unresolved differences. Do not promote
repository/synthetic checks to runtime PASS.
