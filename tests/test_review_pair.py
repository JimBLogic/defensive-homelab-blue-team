"""Synthetic LITE examples. No Docker daemon, live host or provider required."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "deploy/scripts/compare-health-reviews.py"
spec = importlib.util.spec_from_file_location("pair", SCRIPT)
pair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pair)
START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def fixtures(seconds=300):
    checks = []

    def add(key, status="PASS", **facts):
        checks.append({"check": key, "status": status, "facts": facts})

    for key in ("local_unix_daemon", "environment_permissions", "compose_render",
                "unknown_project_services", "docker_api_tcp_listener", "prometheus_targets",
                "grafana_http_health", "grafana_datasource_config", "grafana_datasource_health", "kuma_http"):
        add(key)
    for k in ("docker_data.capacity", "prometheus_storage.capacity"):
        add(k, "REVIEW_REQUIRED", free_percent=39.5)
    add("node_exporter_up", samples=1, minimum=1, maximum=1)
    for k in ("host_cpu_5m_percent", "host_memory_percent", "filesystem_available_percent"):
        add(k, "REVIEW_REQUIRED", samples=1, minimum=0, maximum=0)
    for role in ("uptime-kuma", "prometheus", "node-exporter", "grafana"):
        add(role + ".state", state="running", restart_count=2, oom_killed=False)
        add(role + ".resources", "REVIEW_REQUIRED", cpu_percent=1.5, memory_limit_percent=32)
        add(role + ".log_window", "REVIEW_REQUIRED")
        for control in ("loopback_bindings", "published_ports_match", "mounts_match",
                        "image_pin_matches", "resource_limits_present", "logging_rotates",
                        "nnp", "pid_exception_matches", "readonly_matches", "privilege_exception"):
            add(role + "." + control)
        add(role + ".docker_health", "REVIEW_REQUIRED" if role == "node-exporter" else "PASS")
    add("kuma_monitor_history", "REVIEW_REQUIRED")
    first = {"schema_version": 1, "exercise": "001-baseline-health-review", "mode": "lite", "profiles": [],
             "status": "IN_PROGRESS", "publication_review": "PENDING", "repository_revision": "a" * 40,
             "collector_sha256": "b" * 64, "collected_at_utc": START.isoformat(), "checks": checks}
    second = deepcopy(first)
    second["collected_at_utc"] = (START + timedelta(seconds=seconds)).isoformat()
    return first, second


def row(report, name):
    return next(c for c in report["checks"] if c["check"] == name)


class ReviewPair(unittest.TestCase):
    def test_operator_commands_match_in_both_languages(self):
        exercise = SCRIPT.parents[2] / "exercises/001-baseline-health-review"
        def commands(suffix):
            text = (exercise / ("operator-guide" + suffix + ".md")).read_text()
            return re.findall(r"^`{3}(bash|powershell|promql)\n(.*?)^`{3}", text, re.M | re.S)
        en = commands("")
        self.assertEqual(en, commands(".es"))
        self.assertEqual(sum("sleep 300" in code for _, code in en), 2)
        self.assertTrue(any("compare-health-reviews.py" in code for _, code in en))

    def test_exact_five_minutes_never_closes_exercise(self):
        for platform in (None, "wsl", "native"):
            a, b = fixtures()
            if platform:
                a["guided_platform"] = b["guided_platform"] = platform
            result = pair.compare(a, b)
            self.assertEqual(result["elapsed_seconds"], 300)
            self.assertEqual(result["pair"], "READY_FOR_REVIEW")
            self.assertEqual(result["exercise_status"], "IN_PROGRESS")
            self.assertEqual(result["services"]["grafana"]["restart_delta"], 0)
            self.assertTrue(result["manual_review"])
            self.assertEqual(result["metric_minima"]["host_cpu_5m_percent"], [0, 0])

    def test_interval_and_utc_are_enforced(self):
        for seconds in (-300, 0, 299):
            with self.assertRaises(pair.InvalidPair):
                pair.compare(*fixtures(seconds))
        for stamp in ("2026-01-01T00:05:00", "2026-01-01T00:05:00+02:00", "2099-01-01T00:05:00Z"):
            a, b = fixtures()
            b["collected_at_utc"] = stamp
            with self.assertRaises(pair.InvalidPair):
                pair.compare(a, b)

    def test_incompatible_source_mode_platform_or_invalid_checks(self):
        for k, v in (("repository_revision", "c" * 40), ("repository_revision", "unknown"),
                     ("collector_sha256", "d" * 64), ("mode", "full"), ("profiles", ["dns"]),
                     ("guided_platform", "wsl"), ("exercise", "002"), ("schema_version", True),
                     ("checks", [])):
            a, b = fixtures()
            b[k] = v
            with self.subTest(field=k), self.assertRaises(pair.InvalidPair):
                pair.compare(a, b)
        a, b = fixtures()
        b["checks"].append(b["checks"][0])
        with self.assertRaises(pair.InvalidPair):
            pair.compare(a, b)

    def test_increase_oom_and_counter_discontinuity(self):
        for restart, oom, delta, expected in ((4, False, 2, "FINDINGS"), (2, True, 0, "FINDINGS"),
                                              (0, False, None, "INCOMPLETE"), (True, False, None, "INCOMPLETE"),
                                              (None, False, None, "INCOMPLETE"), (2, None, 0, "INCOMPLETE")):
            a, b = fixtures()
            row(b, "grafana.state")["facts"].update(restart_count=restart, oom_killed=oom)
            result = pair.compare(a, b)
            self.assertEqual(result["pair"], expected)
            self.assertEqual(result["services"]["grafana"]["restart_delta"], delta)

    def test_missing_metric_or_storage_never_becomes_zero(self):
        a, b = fixtures()
        row(b, "filesystem_available_percent").update(status="NOT_VERIFIED", facts={})
        row(b, "docker_data.capacity")["facts"]["free_percent"] = float("nan")
        b["checks"].remove(row(b, "grafana_datasource_health"))
        result = pair.compare(a, b)
        self.assertEqual(result["pair"], "INCOMPLETE")
        self.assertEqual(result["storage_free_percent"]["docker_data.capacity"], [39.5, None])
        self.assertEqual(result["metric_minima"]["filesystem_available_percent"], [0, None])
        self.assertEqual(result["telemetry_status"]["grafana_datasource_health"], ["PASS", "NOT_VERIFIED"])
        row(a, "prometheus_targets")["status"] = "FAIL"
        result = pair.compare(a, b)
        self.assertEqual(result["pair"], "FINDINGS")
        self.assertTrue(result["incomplete"])

    def test_cli_minimizes_private_inputs_without_overwriting_them(self):
        a, b = fixtures()
        b["checks"].append({"check": "PRIVATE_LABEL", "status": "FAIL", "facts": {"raw": "PRIVATE_LOG"}})
        with tempfile.TemporaryDirectory() as work:
            paths = [Path(work) / ("PRIVATE_PATH" + name) for name in ("A", "B")]
            def run(expected):
                r = subprocess.run([sys.executable, str(SCRIPT), *paths], capture_output=True, text=True, cwd=work)
                self.assertEqual(r.returncode, expected)
                self.assertNotIn("PRIVATE_", r.stdout + r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                return r.stdout
            run(3)
            for path, data in zip(paths, (a, b)):
                path.touch(mode=0o600)
                path.write_text(json.dumps(data))
            self.assertEqual(json.loads(run(1))["failed_checks"], 1)
            self.assertEqual(json.loads(paths[1].read_text()), b)
            paths[1].write_text('{"key":1, "key":2}')
            run(3)
            paths[1].write_text(json.dumps(fixtures()[1]))
            run(0)
            paths[1].chmod(0o644)
            run(3)
            paths[1].unlink()
            paths[1].symlink_to(paths[0])
            run(3)
