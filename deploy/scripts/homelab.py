#!/usr/bin/env python3
"""Explicit, non-root, LITE-only guided launcher. No automatic installation."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile

DEPLOY = Path(__file__).resolve().parents[1]
ROOT = DEPLOY.parent
CORE = {"uptime-kuma": "UPTIME_KUMA_IMAGE", "prometheus": "PROMETHEUS_IMAGE",
        "node-exporter": "NODE_EXPORTER_IMAGE", "grafana": "GRAFANA_IMAGE"}
PORTS = {"uptime-kuma": ("UPTIME_KUMA_PORT", 3001), "prometheus": ("PROMETHEUS_PORT", 9090),
         "grafana": ("GRAFANA_PORT", 3000)}
MISSING = 2
class Blocked(Exception):
    pass


def capture(args, *, timeout=20, cwd=DEPLOY):
    """Suppress raw runtime/config output; only callers may project safe fields."""
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise Blocked("Command unavailable or timed out; inspect locally.") from None
    if p.returncode or len(p.stdout) > 4 * 1024 * 1024:
        raise Blocked("Command failed; inspect privately. No automatic retry.")
    return p.stdout


def env_values(path):
    out = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Z][A-Z_0-9]*", key) or key in out:
            raise Blocked("Invalid or duplicate .env field.")
        out[key] = value
    return out


def environment_guard(example, environ):
    # Compose's shell environment can override the file; never silently accept it.
    if any(key in environ for key in example) or any(
        key.startswith("COMPOSE_") or key in ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_DEFAULT_PLATFORM")
        for key in environ
    ):
        raise Blocked("Ambient Compose/Docker or deployment variable detected. Use a clean shell.")


def local_env(path, example):
    if path.is_symlink() or not path.is_file():
        raise Blocked("Local .env absent or not a regular file. Run prepare.")
    if stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise Blocked("Local .env must be private (mode 0600). Fix locally or use Linux filesystem.")
    values = env_values(path)
    if set(values) != set(example):
        raise Blocked("Local .env fields differ from the template. Review and migrate manually.")
    for key, value in values.items():
        if key == "GRAFANA_ADMIN_PASSWORD":
            if not re.fullmatch(r"[A-Za-z0-9_-]{20,128}", value):
                raise Blocked("Use a strong URL-safe local Grafana credential, without quoting.")
        elif key.endswith("_PORT"):
            if not re.fullmatch(r"[1-9][0-9]{3,4}", value) or not 1024 <= int(value) <= 65535:
                raise Blocked("Invalid local port.")
        elif value != example[key]:
            raise Blocked("Guided profile requires template defaults and pinned images.")
    ports = [int(values[k]) for k, _ in PORTS.values()]
    if len(set(ports)) != len(ports):
        raise Blocked("Duplicate dashboard ports.")
    return values


def prepare_env(path, template):
    if path.exists() or path.is_symlink():
        local_env(path, env_values(template))
        return False
    data = template.read_text().replace("<CHANGE_ME_LONG_RANDOM_PASSWORD>", secrets.token_hex(24))
    if "<" in data or ">" in data:
        raise Blocked("Unresolved template placeholder.")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    local_env(path, env_values(template))
    return True


def selected_platform(request, release, machine, location):
    is_wsl = "microsoft" in release.lower() or "wsl" in release.lower()
    detected = "wsl" if is_wsl else "native"
    if request != "auto" and request != detected:
        raise Blocked("Selected platform does not match the detected Linux kernel.")
    if machine not in ("x86_64", "amd64", "aarch64", "arm64"):
        raise Blocked("A 64-bit x86_64 or ARM64 Linux installation is required.")
    if detected == "wsl":
        if "wsl2" not in release.lower():
            raise Blocked("WSL2 is required; check wsl --list --verbose in PowerShell.")
        if re.match(r"^/mnt/[A-Za-z](?:/|$)", str(location)):
            raise Blocked("Clone inside the WSL Linux home filesystem, not a Windows-mounted drive.")
    return detected


def arch(value):
    return {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(value)


def version_at_least(value, minimum):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:[-+][A-Za-z0-9.-]+)?", value.strip())
    return m is not None and tuple(map(int, m.groups())) >= minimum


def load_health():
    spec = importlib.util.spec_from_file_location("guided_health", DEPLOY / "scripts/baseline-health-review.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compose_for(target):
    return load_health().Review("lite", (), target).compose


def check_dependencies():
    missing = [x for x in ("git", "docker", "rg", "curl", "ss", "bash") if not shutil.which(x)]
    if missing:
        raise Blocked("Missing commands: " + ", ".join(missing) + ". See docs/quickstart.md.")
    try:
        import yaml  # noqa: F401; existing repository validator requires PyYAML
    except ImportError:
        raise Blocked("PyYAML missing. Install distribution package python3-yaml.") from None
    compose_version = capture(["docker", "compose", "version", "--short"]).strip()
    if not version_at_least(compose_version, (2, 20, 0)):
        raise Blocked("Docker Compose v2.20.0 or newer is required.")
    endpoint = capture(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"]).strip()
    if not endpoint.startswith("unix://"):
        raise Blocked("Local Unix-socket Docker context required; no remote or TCP daemon.")
    print(f"PASS: Python {platform.python_version()}, Compose {compose_version}, required commands and PyYAML.")
    return compose_version


def check_engine(target, machine):
    info = json.loads(capture(["docker", "info", "--format", "{{json .}}"]))
    if info.get("OSType") != "linux" or arch(info.get("Architecture")) != arch(machine):
        raise Blocked("Docker must use Linux containers on the matching architecture.")
    desktop = info.get("OperatingSystem") == "Docker Desktop"
    if desktop != (target == "wsl"):
        raise Blocked("WSL target requires Docker Desktop; native target requires native Linux Engine.")
    if not re.fullmatch(r"[0-9][A-Za-z0-9.+-]{1,63}", str(info.get("ServerVersion", ""))):
        raise Blocked("Docker engine version unavailable.")
    if info.get("MemTotal", 0) < 3 * 1024 ** 3:
        raise Blocked("Guided LITE requires at least 3 GiB of engine memory (project guard).")
    # This is not a physical disk or volume capacity assertion.
    if shutil.disk_usage(ROOT).free < 5 * 1024 ** 3:
        raise Blocked("At least 5 GiB free on the checkout filesystem is required.")
    print(f"PASS: local Linux engine {info['ServerVersion']}, matching architecture, memory and checkout-space gates.")
    # Report only known driver labels (unknown remains manual review).
    driver = info.get("Driver")
    cgroup = info.get("CgroupDriver")
    group_version = str(info.get("CgroupVersion", ""))
    print("Engine storage driver:", driver if driver in
          ("overlay2", "overlayfs", "btrfs", "zfs", "fuse-overlayfs", "vfs") else "REVIEW_REQUIRED")
    print("Cgroups:", cgroup if cgroup in ("systemd", "cgroupfs") else "REVIEW_REQUIRED",
          group_version if group_version in ("1", "2") else "REVIEW_REQUIRED")
    print("REVIEW REQUIRED: actual Docker data and metrics-volume storage, physical host and firewall.")
    return {"engine_version": info["ServerVersion"], "engine_arch": arch(info["Architecture"]),
            "engine_memory_bytes": int(info["MemTotal"]), "desktop": desktop,
            "storage_driver": driver if driver in
            ("overlay2", "overlayfs", "btrfs", "zfs", "fuse-overlayfs", "vfs") else "REVIEW_REQUIRED",
            "cgroup_driver": cgroup if cgroup in ("systemd", "cgroupfs") else "REVIEW_REQUIRED",
            "cgroup_version": group_version if group_version in ("1", "2") else "REVIEW_REQUIRED"}


def validate_render(render, values, target):
    if render.get("name") != "defensive-homelab-guided-" + target or set(render.get("services", {})) != set(CORE):
        raise Blocked("Unexpected project name or service roster.")
    if render.get("networks", {}).get("metrics", {}).get("internal") is not True:
        raise Blocked("Internal metrics network not preserved.")
    expected_mounts = {
        "uptime-kuma": {("/app/data", "volume", False)},
        "prometheus": {("/etc/prometheus/prometheus.yml", "bind", True),
                       ("/etc/prometheus/targets", "bind", True), ("/prometheus", "volume", False)},
        "node-exporter": {("/host", "bind", True)},
        "grafana": {("/var/lib/grafana", "volume", False),
                    ("/etc/grafana/provisioning", "bind", True)},
    }
    expected_networks = {
        "uptime-kuma": {"monitoring"}, "prometheus": {"monitoring", "metrics"},
        "node-exporter": {"metrics"}, "grafana": {"monitoring", "metrics"},
    }
    bind_sources = {
        "/etc/prometheus/prometheus.yml": DEPLOY / "prometheus/prometheus.yml",
        "/etc/prometheus/targets": DEPLOY / "prometheus/targets",
        "/etc/grafana/provisioning": DEPLOY / "grafana/provisioning",
    }
    volume_sources = {"/app/data": "uptime_kuma_data", "/prometheus": "prometheus_data",
                      "/var/lib/grafana": "grafana_data"}
    for role, key in CORE.items():
        service = render["services"][role]
        if (service.get("image") != values[key] or service.get("profiles") or service.get("privileged")
                or service.get("network_mode") or service.get("cap_add") or service.get("devices")
                or set(service.get("networks", {})) != expected_networks[role]
                or service.get("pid", "") != ("host" if role == "node-exporter" else "")
                or "no-new-privileges:true" not in service.get("security_opt", [])
                or not service.get("mem_limit") or not service.get("cpus") or not service.get("pids_limit")):
            raise Blocked("Rendered service controls differ from the guided baseline.")
        if role == "node-exporter" and service.get("read_only") is not True:
            raise Blocked("Exporter must remain read-only.")
        ports = service.get("ports", [])
        if role in PORTS:
            var, destination = PORTS[role]
            exact = [(p.get("host_ip"), str(p.get("published")), int(p["target"]), p.get("protocol", "tcp"))
                     for p in ports]
            if exact != [("127.0.0.1", values[var], destination, "tcp")]:
                raise Blocked("Dashboard is not bound to its approved loopback port.")
        elif ports:
            raise Blocked("Exporter may not publish ports.")
        mounts = service.get("volumes", [])
        if len(mounts) != len(expected_mounts[role]) or {
            (v.get("target"), v.get("type"), v.get("read_only", False)) for v in mounts
        } != expected_mounts[role]:
            raise Blocked("Rendered mount boundaries changed.")
        for mount in mounts:
            destination = mount["target"]
            if destination in bind_sources and Path(mount.get("source", "")).resolve() != bind_sources[destination].resolve():
                raise Blocked("Provisioning bind source changed.")
            if destination in volume_sources and mount.get("source") != volume_sources[destination]:
                raise Blocked("Named volume source changed.")
        if role == "node-exporter":
            mount = mounts[0]
            propagation = mount.get("bind", {}).get("propagation", "rprivate")
            if mount.get("source") != "/" or propagation != ("rprivate" if target == "wsl" else "rslave"):
                raise Blocked("Unexpected exporter root-mount propagation.")
        logging = service.get("logging", {})
        if logging.get("driver") != "json-file" or logging.get("options") != {"max-size": "10m", "max-file": "3"}:
            raise Blocked("Log rotation not preserved.")


def check_project_containers(target):
    rows = capture(["docker", "ps", "-a", "--filter",
                    "label=com.docker.compose.project=defensive-homelab-guided-" + target,
                    "--format", '{{.Label "com.docker.compose.service"}}']).splitlines()
    if len(rows) != len(set(rows)) or not set(rows) <= set(CORE):
        raise Blocked("Unexpected or duplicate containers in the guided project; inspect privately.")
    return set(rows)


def images_ready(values, machine):
    ids = {}
    for role, key in CORE.items():
        image = json.loads(capture(["docker", "image", "inspect", values[key]]))
        if (len(image) != 1 or image[0].get("Os") != "linux"
                or arch(image[0].get("Architecture")) != arch(machine)):
            raise Blocked("Image architecture missing or incompatible; run explicit pull.")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", str(image[0].get("Id", ""))) or not image[0].get("RepoDigests"):
            raise Blocked("Image has no repository digest; verify original source.")
        ids[role] = image[0]["Id"]
    print("PASS: four local images with matching architecture and repository digests.")
    return ids


def validate_resume(rows, expected_hashes, ids):
    seen = set()
    for row in rows:
        role = row.get("role")
        if (role not in ids or role in seen or row.get("hash") != expected_hashes.get(role)
                or row.get("image") != ids[role]):
            raise Blocked("Existing container configuration/image drift detected. Review separately; no recreation.")
        seen.add(role)
    return seen


def check_resume(compose, target, existing, ids):
    if not existing:
        return
    hashes = {}
    for line in capture(compose + ["config", "--hash", "*"]).splitlines():
        role, digest = line.split()
        if role in hashes or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise Blocked("Invalid Compose configuration hash.")
        hashes[role] = digest
    if set(hashes) != set(CORE):
        raise Blocked("Incomplete Compose configuration hashes.")
    container_ids = capture(["docker", "ps", "-aq", "--filter",
                             "label=com.docker.compose.project=defensive-homelab-guided-" + target]).splitlines()
    if not container_ids or len(container_ids) != len(existing):
        raise Blocked("Container roster changed; stop and inspect.")
    inspected = json.loads(capture(["docker", "inspect", *container_ids]))
    rows = []
    for container in inspected:
        labels = container.get("Config", {}).get("Labels", {}) or {}
        rows.append({"role": labels.get("com.docker.compose.service"),
                     "hash": labels.get("com.docker.compose.config-hash"), "image": container.get("Image")})
    if validate_resume(rows, hashes, ids) != existing:
        raise Blocked("Container roster changed; stop and inspect.")
    print("PASS: existing project configuration hashes and local image identities match.")


def check_source():
    capture([sys.executable, str(DEPLOY / "scripts/static-guardrails.py")], cwd=ROOT, timeout=60)
    print("PASS: repository source guardrails.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "prepare", "pull", "start", "status", "collect", "stop", "test"),
                        nargs="?", default="check")
    parser.add_argument("--platform", choices=("auto", "native", "wsl"), default="auto")
    parser.add_argument("--yes", action="store_true", help="Confirm explicit start only.")
    args = parser.parse_args(argv)
    try:
        if sys.version_info < (3, 9) or platform.system() != "Linux":
            raise Blocked("Python 3.9+ on Linux or WSL2 required.")
        if args.yes and args.action != "start":
            raise Blocked("--yes is only accepted for start.")
        if args.action == "test":
            result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT)
            if result.returncode:
                return 1
            return subprocess.run(["bash", str(DEPLOY / "scripts/validate-repository.sh")], cwd=ROOT).returncode
        if os.geteuid() == 0:
            raise Blocked("Run as a normal authorized user, not root or sudo.")
        machine = platform.machine()
        target = selected_platform(args.platform, platform.release(), machine, ROOT)
        template = DEPLOY / ".env.example"
        example = env_values(template)
        environment_guard(example, os.environ)
        print(f"Platform: {target}; CPU: {arch(machine)}; mode: LITE; project isolated by platform.")
        if args.action == "prepare":
            made = prepare_env(DEPLOY / ".env", template)
            print("Local configuration created (private, no overwrite)." if made else "Existing private configuration retained.")
            print("Next: check. No containers or downloads started.")
            return 0
        compose_version = check_dependencies()
        engine = check_engine(target, machine)
        check_source()
        if not (DEPLOY / ".env").exists():
            raise Blocked("Local configuration missing. Run prepare.")
        values = local_env(DEPLOY / ".env", example)
        compose = compose_for(target)
        render = json.loads(capture(compose + ["config", "--format", "json"]))
        validate_render(render, values, target)
        existing = check_project_containers(target)
        print("PASS: rendered isolated LITE configuration; no unexpected project containers.")
        if args.action == "check":
            print("CHECK COMPLETE: prerequisites only, not runtime health. Next: pull.")
        elif args.action == "pull":
            capture(compose + ["pull"], timeout=1800)
            images_ready(values, machine)
            print("PULL COMPLETE: images cached; no containers started.")
        elif args.action == "start":
            ids = images_ready(values, machine)
            check_resume(compose, target, existing, ids)
            if not args.yes and input("Start/resume only the guided LITE project? [y/N] ").strip().lower() != "y":
                raise Blocked("Start cancelled.")
            capture(compose + ["up", "-d", "--no-build", "--pull", "never", "--no-recreate",
                               "--wait", "--wait-timeout", "180"], timeout=240)
            print("START COMPLETE: Compose readiness gate returned; run status and collect.")
        elif args.action == "status":
            print("Core containers present:", len(existing), "/", len(CORE))
            rows = capture(compose + ["ps", "--services", "--filter", "status=running"]).splitlines()
            print("Core services running:", len(set(rows) & set(CORE)), "/", len(CORE))
            print("Runtime health and manual boundaries require collect.")
        elif args.action == "collect":
            folder = Path(tempfile.mkdtemp(prefix="homelab-review-", dir=Path.home()))
            if folder.resolve().is_relative_to(ROOT):
                raise Blocked("Evidence directory must be outside the checkout.")
            output = folder / "health-review.json"
            context = {"schema": "guided-lab-context-v1", "platform": target,
                       "python_version": platform.python_version(), "compose_version": compose_version,
                       "linux_arch": arch(machine), "engine": engine,
                       "source_revision": capture(["git", "rev-parse", "HEAD"], cwd=ROOT).strip(),
                       "image_ids": {}}
            # Missing image metadata must not prevent the health collector.
            try:
                context["image_ids"] = images_ready(values, machine)
                context["image_metadata_status"] = "LOCAL_IDS_AND_ARCH_VERIFIED"
            except (Blocked, OSError, ValueError, KeyError, TypeError):
                context["image_metadata_status"] = "NOT_VERIFIED"
            try:
                load_health().write_report(context, str(folder / "run-context.json"))
            except Exception:
                raise Blocked("Private version context could not be saved.") from None
            result = subprocess.run([sys.executable, str(DEPLOY / "scripts/baseline-health-review.py"),
                                     "--guided-platform", target, "--output", str(output)], cwd=DEPLOY)
            print("Private report:", str(output) if output.is_file() else "not created")
            return result.returncode
        elif args.action == "stop":
            if existing:
                capture(compose + ["stop"], timeout=120)
            print("STOP COMPLETE: no volume or container removal.")
        return 0
    except (Blocked, OSError, ValueError, KeyError, TypeError, EOFError) as exc:
        # Never output unexpected raw values from engine/environment responses.
        print("STOP:", str(exc) if isinstance(exc, Blocked) else "Unavailable or malformed local input; inspect privately.", file=sys.stderr)
        return MISSING
    except KeyboardInterrupt:
        print("STOP: cancelled; inspect project status before continuing.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
