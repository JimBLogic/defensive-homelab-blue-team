# Guided launcher validation — 2026-12-29

**Result: offline unit and Compose configuration checks PASS; runtime NOT TESTED.**

Source base: `9d54a1ee7b43e31d895956b86febccfee414786a`. The guided candidate
preserves the prior manual paths. It does not complete Exercise 001 or resolve
FS-001. No daemon, Windows host or Raspberry Pi was accessed.

| Check | Result |
| --- | --- |
| Python unittest discovery, existing + new synthetic tests | 43/43 PASS (31 existing, 12 new) |
| Repository validation | PASS (source, Bash, YAML, Markdown links, privacy guardrails) |
| Official standalone Compose v5.6.1 renderer | Binary checksum verified; config renders, no daemon |
| Legacy LITE, FULL without optional profiles, FULL with explicit profiles | Render PASS; LITE/FULL default service sets four |
| Guided native/WSL LITE | Actual rendered JSON checked: four services, three loopback bindings, correct project isolation and read-only root mount; four configuration hashes each |
| Launcher check without Docker CLI | STOP (exit 2) |
| Windows 11 / Docker Desktop / WSL2 live deployment | NOT TESTED |
| Raspberry Pi 64-bit ARM / native Linux live deployment | NOT TESTED |
| Image pulls, image architecture/digest behavior, start/resume/stop and actual telemetry | NOT TESTED |

The official Compose frontend release binary was fetched from
[Docker Compose v5.6.1](https://github.com/docker/compose/releases/tag/v5.6.1).
Downloaded Linux x86_64 binary matched the published SHA-256
`47737f4236e6d3ccea7291995203f8f018058783b4c3a9469119811a0b5db8c0`.
A temporary local adapter allowed only Compose config/version commands for
repository validation. No Docker Engine was installed, accessed or emulated.
The new tests use synthetic fixtures for platform selection, dependency and
environment gates, file permissions, no overwrite, render boundaries, overlay,
command selection and resume drift. These checks are not a security certification.

Follow the [guided quickstart](quickstart.md) for the next local run. Collect
two reports on each supported target and distinguish VM/engine metrics from
physical host metrics. Preserve the unresolved historical findings and report
actual installed versions, container image IDs/digests, disk, access and logs
without publishing sensitive operational data.
