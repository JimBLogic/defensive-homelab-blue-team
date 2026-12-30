"""Offline regression tests for the analyst worksheet, not for PromQL execution."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests/replay_synthetic_case.py"
spec = importlib.util.spec_from_file_location("synthetic_case", SCRIPT)
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)


class SyntheticCaseTests(unittest.TestCase):
    def setUp(self):
        self.rules = (case.FIXTURE_DIR / "alert.rules.yml").read_bytes()
        self.fixture = (case.FIXTURE_DIR / "alert.test.yml").read_bytes()

    def report(self):
        return case.build_report(self.rules, self.fixture)

    def mutated(self, mutate):
        fixture = yaml.safe_load(self.fixture)
        mutate(fixture)
        with self.assertRaises(case.FixtureError):
            case.build_report(self.rules, yaml.safe_dump(fixture).encode())

    def test_report_is_deterministic_and_declared_only(self):
        r = self.report()
        self.assertEqual(r, self.report())
        self.assertEqual(r["status"], "DECLARED_FIXTURE_EXPECTATIONS_ONLY")
        self.assertTrue(r["synthetic_only"])
        for key in ["rule_engine_executed_by_this_script", "live_telemetry_used",
                    "actual_host_impact_verified", "real_alerts_or_notifications_sent",
                    "operational_exercise_completed", "fs001_closed"]:
            self.assertIs(r[key], False, key)
        self.assertEqual((r["declared_groups"], r["declared_assertions"]), (4, 20))

    def test_divergence_at_minute_four(self):
        rows = {r["evidence_id"]: r for r in self.report()["rows"]}
        clear = rows["lifecycle-m4"]
        stale = rows["firing-then-missing-m4"]
        self.assertEqual(clear["input_percent"], 15)
        self.assertIsNone(stale["input_percent"])
        self.assertIs(clear["declared_firing"], False)
        self.assertIs(stale["declared_firing"], False)
        self.assertEqual(clear["analyst_decision"], "MEASURED_WARNING_CONDITION_CLEAR")
        self.assertEqual(stale["analyst_decision"], "INCONCLUSIVE_KEEP_OPEN_TELEMETRY_GAP")

    def test_minute_five_does_not_invent_direct_lifecycle_sample(self):
        rows = {r["evidence_id"]: r for r in self.report()["rows"]}
        clear, stale = rows["lifecycle-m5"], rows["firing-then-missing-m5"]
        self.assertEqual((clear["input_percent"], stale["input_percent"]), (35, 35))
        self.assertEqual(clear["direct_expectation"], "INPUT_ONLY")
        self.assertEqual(clear["analyst_decision"], "FIXTURE_INPUT_NORMAL_NOT_DIRECTLY_ASSERTED")
        self.assertEqual(stale["direct_expectation"], "SAMPLE_AND_NOT_ABSENT")
        self.assertEqual(stale["analyst_decision"], "MEASURED_WARNING_CONDITION_CLEAR")

    def test_rule_changes_fail_closed(self):
        altered = self.rules.replace(b"< 15)", b"< 16)")
        with self.assertRaises(case.FixtureError):
            case.build_report(altered, self.fixture)

    def test_omitted_scrape_is_not_explicit_stale(self):
        def mutate(f):
            f["tests"][3]["input_series"][0]["values"] = "35 14 14 14 _ 35 35"
        self.mutated(mutate)

    def test_mismatching_direct_sample_rejected(self):
        def mutate(f):
            f["tests"][0]["promql_expr_test"][2]["exp_samples"][0]["value"] = 16
        self.mutated(mutate)

    def test_missing_absence_assertion_rejected(self):
        def mutate(f):
            f["tests"][3]["promql_expr_test"][0]["exp_samples"] = []
        self.mutated(mutate)

    def test_duplicate_assertion_rejected(self):
        def mutate(f):
            group = f["tests"][0]["alert_rule_test"]
            group[1] = copy.deepcopy(group[0])
            group[1]["eval_time"] = "3m"
        self.mutated(mutate)

    def test_unsupported_invalid_percentage_rejected(self):
        def mutate(f):
            f["tests"][0]["input_series"][0]["values"] = "35 14 14 14 -1 35"
        self.mutated(mutate)

    def test_entrypoint_from_arbitrary_working_directory(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT)], cwd=SCRIPT.parent,
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(json.loads(result.stdout), self.report())
        self.assertEqual(result.stderr, "")

    def test_entrypoint_rejects_external_path(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "not-a-fixture"], cwd=SCRIPT.parent,
            check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
