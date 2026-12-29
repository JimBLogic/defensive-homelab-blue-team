"""Offline and synthetic launcher policies; no Docker daemon or network."""
import copy
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guided", ROOT / "deploy/scripts/homelab.py")
guided = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guided)
spec = importlib.util.spec_from_file_location("guard", ROOT / "deploy/scripts/static-guardrails.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
EXAMPLE = guided.DEPLOY / ".env.example"


def fixture(target="native"):
    vals = guided.env_values(EXAMPLE)
    roles = {}
    volumes = {
        "uptime-kuma": [("/app/data", "volume", False, "uptime_kuma_data")],
        "prometheus": [("/etc/prometheus/prometheus.yml", "bind", True, str(guided.DEPLOY / "prometheus/prometheus.yml")),
                       ("/etc/prometheus/targets", "bind", True, str(guided.DEPLOY / "prometheus/targets")),
                       ("/prometheus", "volume", False, "prometheus_data")],
        "node-exporter": [("/host", "bind", True, "/")],
        "grafana": [("/var/lib/grafana", "volume", False, "grafana_data"),
                    ("/etc/grafana/provisioning", "bind", True, str(guided.DEPLOY / "grafana/provisioning"))],
    }
    networks = {"uptime-kuma": ["monitoring"], "prometheus": ["monitoring", "metrics"],
                "node-exporter": ["metrics"], "grafana": ["monitoring", "metrics"]}
    for role, key in guided.CORE.items():
        roles[role] = {"image": vals[key], "security_opt": ["no-new-privileges:true"],
                       "pid": "host" if role == "node-exporter" else "", "mem_limit": "1m",
                       "cpus": 1, "pids_limit": 50, "read_only": role == "node-exporter",
                       "networks": {network: {} for network in networks[role]},
                       "volumes": [{"target": t, "type": k, "read_only": ro, "source": src}
                                   for t, k, ro, src in volumes[role]],
                       "logging": {"driver": "json-file", "options": {"max-size": "10m", "max-file": "3"}}}
        if role in guided.PORTS:
            field, port = guided.PORTS[role]
            roles[role]["ports"] = [{"host_ip": "127.0.0.1", "published": vals[field],
                                     "target": port, "protocol": "tcp"}]
    roles["node-exporter"]["volumes"][0]["bind"] = {
        "propagation": "rprivate" if target == "wsl" else "rslave"}
    return {"name": "defensive-homelab-guided-" + target, "services": roles,
            "networks": {"metrics": {"internal": True}}}, vals


class GuidedTests(unittest.TestCase):
    def test_platform_matrix(self):
        for target, release, machine in (("native", "6.12-linux", "aarch64"),
                                         ("native", "6.12-linux", "x86_64"),
                                         ("wsl", "6.6-microsoft-standard-WSL2", "x86_64"),
                                         ("wsl", "6.6-microsoft-standard-WSL2", "arm64")):
            self.assertEqual(guided.selected_platform("auto", release, machine, Path("/home/lab")), target)
    def test_platform_guards(self):
        for args in (("native", "6.6-microsoft-standard-WSL2", "x86_64", "/home/lab"),
                     ("auto", "microsoft", "x86_64", "/home/lab"),
                     ("auto", "6.6-microsoft-standard-WSL2", "x86_64", "/mnt/c/lab"),
                     ("auto", "6.12", "armv7l", "/home/lab")):
            with self.subTest(args=args), self.assertRaises(guided.Blocked):
                guided.selected_platform(*args[:3], Path(args[3]))
    def test_versions(self):
        for v in ("v2.20.0", "2.39.1", "v5.6.1"):
            self.assertTrue(guided.version_at_least(v, (2, 20, 0)))
        for v in ("2.19.9", "bad", ""):
            self.assertFalse(guided.version_at_least(v, (2, 20, 0)))
    def test_env_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/".env"
            self.assertTrue(guided.prepare_env(p, EXAMPLE))
            old = p.read_bytes()
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertFalse(guided.prepare_env(p, EXAMPLE))
            self.assertEqual(old, p.read_bytes())
            self.assertNotIn(b"<CHANGE_ME", old)
    def test_env_no_symlink_or_permissive_mode(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/".env"
            p.symlink_to(EXAMPLE)
            with self.assertRaises(guided.Blocked):
                guided.prepare_env(p, EXAMPLE)
            p.unlink()
            guided.prepare_env(p, EXAMPLE)
            p.chmod(0o644)
            with self.assertRaises(guided.Blocked):
                guided.prepare_env(p, EXAMPLE)
    def test_env_ambient_override(self):
        for key in ("COMPOSE_PROFILES", "COMPOSE_PROJECT_NAME", "DOCKER_HOST", "DOCKER_CONTEXT",
                    "DOCKER_DEFAULT_PLATFORM", "GRAFANA_PORT", "PROMETHEUS_IMAGE"):
            with self.subTest(key=key), self.assertRaises(guided.Blocked):
                guided.environment_guard(guided.env_values(EXAMPLE), {key: "fixture"})
    def test_env_duplicate_ports_and_pin_change(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/".env"
            guided.prepare_env(p, EXAMPLE)
            old = p.read_text()
            for mutation in (old.replace("GRAFANA_PORT=3000", "GRAFANA_PORT=9090"),
                             old.replace("PROMETHEUS_IMAGE=prom/", "PROMETHEUS_IMAGE=other/"),
                             old + "\nTZ=Etc/UTC\n"):
                p.write_text(mutation)
                with self.assertRaises(guided.Blocked):
                    guided.local_env(p, guided.env_values(EXAMPLE))
    def test_rendered_boundaries_both_targets(self):
        for target in ("native", "wsl"):
            model, vals = fixture(target)
            guided.validate_render(model, vals, target)
            mutations = [
                lambda x: x.update(name="wrong"),
                lambda x: x["services"].update(other={}),
                lambda x: x["services"]["grafana"].update(privileged=True),
                lambda x: x["services"]["grafana"]["ports"][0].update(host_ip="::"),
                lambda x: x["services"]["grafana"]["volumes"][1].update(source="/fixture"),
                lambda x: x["services"]["node-exporter"]["volumes"][0].update(read_only=False),
                lambda x: x["services"]["node-exporter"]["volumes"][0]["bind"].update(propagation="rshared"),
                lambda x: x["services"]["grafana"].update(profiles=["optional"]),
                lambda x: x["networks"]["metrics"].update(internal=False),
                lambda x: x["services"]["grafana"].update(logging={}),
            ]
            for mutate in mutations:
                changed = copy.deepcopy(model)
                mutate(changed)
                with self.assertRaises(guided.Blocked):
                    guided.validate_render(changed, vals, target)
    def test_overlay_scope_is_exact(self):
        import yaml
        parsed = yaml.safe_load((guided.DEPLOY/"compose.wsl.yaml").read_text())
        self.assertEqual(guard.wsl_overlay_issues(parsed), [])
        parsed["services"]["node-exporter"]["privileged"] = True
        self.assertTrue(guard.wsl_overlay_issues(parsed))
    def test_compose_entrypoint_consistency(self):
        for target in ("native", "wsl"):
            args = guided.compose_for(target)
            self.assertIn("defensive-homelab-guided-"+target, args)
            self.assertEqual("compose.wsl.yaml" in args, target == "wsl")
            self.assertEqual(args, guided.load_health().Review("lite", (), target).compose)
        with self.assertRaises(ValueError):
            guided.load_health().Review("full", (), "wsl")
    def test_resume_drift(self):
        ids = {"grafana": "image"}
        hashes = {"grafana": "hash"}
        ok = {"role": "grafana", "image": "image", "hash": "hash"}
        self.assertEqual(guided.validate_resume([ok], hashes, ids), {"grafana"})
        for rows in ([{**ok, "hash": "wrong"}], [{**ok, "image": "wrong"}], [ok, ok]):
            with self.assertRaises(guided.Blocked):
                guided.validate_resume(rows, hashes, ids)
    def test_default_check_no_install_or_start(self):
        with patch.object(guided, "check_dependencies", side_effect=guided.Blocked("fixture missing")), \
             patch.object(guided, "capture") as capture:
            self.assertEqual(guided.main(["check"]), 2)
            capture.assert_not_called()


if __name__ == "__main__":
    unittest.main()
