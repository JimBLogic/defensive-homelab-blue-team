"""Read the repository's fictional capacity fixture; emit a deterministic triage worksheet.

This is NOT a PromQL implementation and does not run Prometheus or inspect a host.
The report reads declared input and expected assertions. Run promtool separately
to obtain independent evidence that the rule engine matches those assertions.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import yaml


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "synthetic-capacity"
METRIC = "homelab_synthetic_filesystem_available_percent"
ALERT = "SyntheticDiskCapacityLow"
THRESHOLD = 15


class FixtureError(ValueError):
    """The input is outside this worksheet's specifically reviewed scenario."""


def require(condition, message):
    if not condition:
        raise FixtureError(message)


def exactly_one(items, message):
    require(len(items) == 1, message)
    return items[0]


def metric_query(scenario):
    return f'{METRIC}{{lab="synthetic",scenario="{scenario}"}}'


def source_value(group, scenario, minute):
    series = exactly_one(
        [x for x in group["input_series"] if x["series"] == metric_query(scenario)],
        "Expected exactly one matching fixture series.",
    )
    require(group["interval"] == "1m", "Worksheet requires a one-minute fixture.")
    values = series["values"].split()
    require(0 <= minute < len(values), "Requested minute is outside fixture.")
    value = values[minute]
    if value == "stale":
        return None
    # A missing underscore is not necessarily stale under Prometheus lookback.
    require(value != "_", "An omitted scrape is not an explicit stale marker.")
    try:
        number = int(value)
    except ValueError as exc:
        raise FixtureError("Unsupported fictional value.") from exc
    require(0 <= number <= 100, "Invalid available-capacity percentage.")
    return number


def declared_firing(group, scenario, minute):
    entry = exactly_one(
        [x for x in group["alert_rule_test"]
         if x["eval_time"] == f"{minute}m" and x["alertname"] == ALERT],
        "Expected one firing-state assertion for the minute.",
    )
    alerts = entry["exp_alerts"]
    if not alerts:
        return False
    expected = exactly_one(alerts, "Unexpected number of declared alerts.")
    require(
        expected["exp_labels"]
        == {"lab": "synthetic", "scenario": scenario, "severity": "warning"},
        "Unexpected alert labels.",
    )
    return True


def declared_samples(group, query, minute):
    entry = exactly_one(
        [x for x in group["promql_expr_test"]
         if x["expr"] == query and x["eval_time"] == f"{minute}m"],
        "Expected one matching PromQL assertion.",
    )
    return entry["exp_samples"]


def check_direct_value(group, scenario, minute, value):
    actual = exactly_one(
        declared_samples(group, metric_query(scenario), minute),
        "Expected one declared metric sample.",
    )
    require(
        actual == {
            "labels": metric_query(scenario),
            "value": value,
        },
        "Declared metric value conflicts with fixture input.",
    )


def check_absence(group, scenario, minute, expected):
    samples = declared_samples(group, f"absent({metric_query(scenario)})", minute)
    wanted = [{"labels": f'{{lab="synthetic",scenario="{scenario}"}}', "value": 1}] if expected else []
    require(samples == wanted, "Declared absence assertion conflicts with fixture input.")


def review_row(group, scenario, minute, had_firing, direct_kind):
    sample = source_value(group, scenario, minute)
    firing = declared_firing(group, scenario, minute)
    if direct_kind == "sample":
        require(sample is not None, "Direct value check requires a measured fixture value.")
        check_direct_value(group, scenario, minute, sample)
    elif direct_kind == "absence":
        require(sample is None, "Absence check requires explicit staleness.")
        check_absence(group, scenario, minute, True)
    elif direct_kind == "sample-and-not-absent":
        require(sample is not None, "Expected measured fixture value.")
        check_direct_value(group, scenario, minute, sample)
        check_absence(group, scenario, minute, False)
    elif direct_kind != "input-only":
        raise FixtureError("Unknown worksheet evidence kind.")

    if firing:
        require(sample is not None and sample < THRESHOLD,
                "Firing assertion conflicts with warning condition.")
        decision = "WARNING_SUPPORTED_BY_FIXTURE"
    elif sample is None:
        require(direct_kind == "absence", "Missing sample requires a direct absence assertion.")
        decision = "INCONCLUSIVE_KEEP_OPEN_TELEMETRY_GAP"
    elif had_firing and sample >= THRESHOLD:
        decision = (
            "MEASURED_WARNING_CONDITION_CLEAR"
            if direct_kind != "input-only"
            else "FIXTURE_INPUT_NORMAL_NOT_DIRECTLY_ASSERTED"
        )
    else:
        raise FixtureError("Unexpected transition for this reviewed worksheet.")
    return {
        "evidence_id": f"{scenario}-m{minute}",
        "scenario": scenario,
        "minute": minute,
        "input_percent": sample,
        "input_state": "EXPLICIT_STALE" if sample is None else "FICTIONAL_MEASURED_VALUE",
        "declared_firing": firing,
        "direct_expectation": direct_kind.upper().replace("-", "_"),
        "analyst_decision": decision,
        "actual_host_impact": "NOT_ASSESSED",
        "actual_action": "NONE",
    }


def build_report(rule_bytes, test_bytes):
    rule = yaml.safe_load(rule_bytes)
    fixture = yaml.safe_load(test_bytes)
    require(fixture["rule_files"] == ["alert.rules.yml"], "Unexpected referenced rule file.")
    require(fixture["evaluation_interval"] == "1m", "Unexpected evaluation interval.")
    rule_group = exactly_one(rule["groups"], "Expected one standalone rule group.")
    require(rule_group["interval"] == "1m", "Unexpected rule group interval.")
    rule_entry = exactly_one(rule_group["rules"], "Expected one fictional alert rule.")
    normalized = " ".join(rule_entry["expr"].split())
    expected_expr = (
        f'({METRIC}{{lab="synthetic"}} < 15) and '
        f'({METRIC}{{lab="synthetic"}} >= 0)'
    )
    require(rule_entry["alert"] == ALERT and normalized == expected_expr
            and rule_entry["for"] == "2m"
            and rule_entry["labels"] == {"severity": "warning"},
            "Rule no longer matches the worksheet's reviewed policy.")
    groups = fixture["tests"]
    require(len(groups) == 4, "Expected four named synthetic test groups.")
    assertions = sum(len(group["alert_rule_test"]) + len(group["promql_expr_test"])
                     for group in groups)
    require(assertions == 20, "Declared assertions changed; review the worksheet.")
    group_names = {
        "lifecycle": "low capacity persists then recovers at threshold",
        "firing-then-missing": "firing stops on stale data before measured normal return",
    }
    rows = []
    for scenario, name in group_names.items():
        group = exactly_one([g for g in groups if g["name"] == name],
                            "Expected named scenario group.")
        initial = review_row(group, scenario, 3, False, "input-only")
        require(initial["declared_firing"], "Expected minute 3 firing assertion.")
        if scenario == "lifecycle":
            four = review_row(group, scenario, 4, True, "sample")
            five = review_row(group, scenario, 5, True, "input-only")
        else:
            four = review_row(group, scenario, 4, True, "absence")
            five = review_row(group, scenario, 5, True, "sample-and-not-absent")
        require(not four["declared_firing"] and not five["declared_firing"],
                "Unexpected warning remains firing.")
        rows.extend([initial, four, five])
    require(rows[1]["input_percent"] == 15 and rows[2]["input_percent"] == 35
            and rows[4]["input_percent"] is None and rows[5]["input_percent"] == 35,
            "Reviewed scenario values changed; re-evaluate the case.")
    return {
        "schema": "homelab-synthetic-capacity-case-v1",
        "status": "DECLARED_FIXTURE_EXPECTATIONS_ONLY",
        "synthetic_only": True,
        "rule_engine_executed_by_this_script": False,
        "live_telemetry_used": False,
        "actual_host_impact_verified": False,
        "real_alerts_or_notifications_sent": False,
        "operational_exercise_completed": False,
        "fs001_closed": False,
        "rule_sha256": hashlib.sha256(rule_bytes).hexdigest(),
        "fixture_sha256": hashlib.sha256(test_bytes).hexdigest(),
        "declared_groups": len(groups),
        "declared_assertions": assertions,
        "warning_threshold_percent": THRESHOLD,
        "warning_hold_minutes": 2,
        "rows": rows,
        "decision_boundary": (
            "No firing alone is not recovery. An explicit stale marker with a declared "
            "absence assertion requires telemetry investigation. A usable expected "
            "value at or above the warning threshold supports only measured condition "
            "clearance in this fictional fixture, not sustained health or actual remediation."
        ),
    }


def main():
    if len(sys.argv) != 1:
        print("Run without arguments; the worksheet reads only its bundled fixtures.",
              file=sys.stderr)
        return 2
    try:
        result = build_report(
            (FIXTURE_DIR / "alert.rules.yml").read_bytes(),
            (FIXTURE_DIR / "alert.test.yml").read_bytes(),
        )
    except (FixtureError, OSError, KeyError, TypeError, yaml.YAMLError):
        print("STOP: fixture does not match the reviewed synthetic case.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
