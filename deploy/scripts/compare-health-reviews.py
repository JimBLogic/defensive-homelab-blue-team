#!/usr/bin/env python3
"""Compare two private Exercise 001 LITE reports offline. Never closes the exercise."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import stat
import sys

ROLES = ("uptime-kuma", "prometheus", "node-exporter", "grafana")
STATUS = {"PASS", "FAIL", "NOT_VERIFIED", "REVIEW_REQUIRED"}
TELEMETRY = ("prometheus_targets", "node_exporter_up", "host_cpu_5m_percent",
             "host_memory_percent", "filesystem_available_percent", "grafana_http_health",
             "grafana_datasource_config", "grafana_datasource_health", "kuma_http")
BOUNDARIES = ("local_unix_daemon", "environment_permissions", "compose_render",
              "unknown_project_services", "docker_api_tcp_listener",
              "docker_data.capacity", "prometheus_storage.capacity")
ROLE_CHECKS = ("state", "docker_health", "resources", "loopback_bindings", "published_ports_match",
               "mounts_match", "image_pin_matches", "resource_limits_present", "logging_rotates",
               "log_window", "nnp", "pid_exception_matches", "readonly_matches", "privilege_exception")


class InvalidPair(ValueError):
    """Only fixed, non-identifying messages may be printed."""


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise InvalidPair("Duplicate JSON field.")
        result[key] = value
    return result


def read_private(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_size > 2**20:
        raise InvalidPair("Use original private regular files (0600, at most 1 MiB).")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def observation(report):
    if (type(report["schema_version"]) is not int or report["schema_version"] != 1
            or report["exercise"] != "001-baseline-health-review"
            or report["mode"] != "lite" or report["profiles"] != []
            or report["status"] != "IN_PROGRESS" or report["publication_review"] != "PENDING"
            or report.get("guided_platform") not in (None, "native", "wsl")
            or not re.fullmatch(r"[a-f0-9]{40}", report["repository_revision"])
            or not re.fullmatch(r"[a-f0-9]{64}", report["collector_sha256"])):
        raise InvalidPair("Expected a LITE 001 report with a known revision and collector.")
    stamp = report["collected_at_utc"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|\+00:00)", stamp):
        raise InvalidPair("Use the collector's UTC timestamps.")
    when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if when > datetime.now(timezone.utc):
        raise InvalidPair("Future observation. Review the clock privately.")
    rows = report["checks"]
    if not isinstance(rows, list) or not rows:
        raise InvalidPair("No observations to compare.")
    checks = {}
    for row in rows:
        key = row["check"]
        if (not isinstance(key, str) or not key or key in checks or row["status"] not in STATUS
                or not isinstance(row["facts"], dict)):
            raise InvalidPair("Malformed or duplicate check.")
        checks[key] = row
    return when, checks


def reading(checks, key, field, limit):
    row = checks.get(key)
    if not row or row["status"] == "NOT_VERIFIED":
        return None
    value = row["facts"].get(field)
    if type(value) not in (int, float) or not 0 <= value <= limit or not math.isfinite(value):
        return None
    return value


def compare(first, second):
    a, left = observation(first)
    b, right = observation(second)
    if any(first.get(k) != second.get(k) for k in ("repository_revision", "collector_sha256", "guided_platform")):
        raise InvalidPair("Revision, collector or guided platform differs.")
    seconds = int((b - a).total_seconds())
    if seconds < 300:
        raise InvalidPair("Collect B at least 300 seconds after A, in that order.")
    samples = (left, right)
    required = set(TELEMETRY + BOUNDARIES)
    required.update(role + "." + check for role in ROLES for check in ROLE_CHECKS)
    missing = sum(len(required.difference(rows)) for rows in samples)
    failures = sum(row["status"] == "FAIL" for rows in samples for row in rows.values())
    unknown = sum(row["status"] == "NOT_VERIFIED" for rows in samples for row in rows.values())
    incomplete = bool(missing or unknown)
    finding = bool(failures)
    services = {}
    for role in ROLES:
        state = role + ".state"
        counters = [reading(rows, state, "restart_count", 2**63 - 1) for rows in samples]
        counters = [n if type(n) is int else None for n in counters]
        oom = [rows.get(state, {}).get("facts", {}).get("oom_killed") for rows in samples]
        oom = [v if isinstance(v, bool) else None for v in oom]
        cpu = [reading(rows, role + ".resources", "cpu_percent", 100000) for rows in samples]
        mem = [reading(rows, role + ".resources", "memory_limit_percent", 100) for rows in samples]
        delta = None if None in counters else counters[1] - counters[0]
        reset = delta is not None and delta < 0
        incomplete |= reset or None in counters + oom + cpu + mem
        finding |= True in oom or (delta is not None and delta > 0)
        services[role] = {"restarts": counters, "restart_delta": None if reset else delta,
                          "counter_decreased": reset, "oom": oom, "cpu_percent": cpu,
                          "memory_limit_percent": mem}
    storage = {k: [reading(rows, k, "free_percent", 100) for rows in samples]
               for k in ("docker_data.capacity", "prometheus_storage.capacity")}
    incomplete |= any(None in values for values in storage.values())
    telemetry = {key: [rows.get(key, {}).get("status", "NOT_VERIFIED") for rows in samples]
                 for key in TELEMETRY}
    metrics = {}
    for key in TELEMETRY[1:5]:
        values = [reading(rows, key, "minimum", 100) for rows in samples]
        for idx, rows in enumerate(samples):
            count = rows.get(key, {}).get("facts", {}).get("samples")
            if type(count) is not int or count < 1:
                values[idx] = None
            if key == "node_exporter_up" and values[idx] is not None:
                finding |= count != 1 or values[idx] != 1
        incomplete |= None in values
        metrics[key] = values
    outcome = "FINDINGS" if finding else "INCOMPLETE" if incomplete else "READY_FOR_REVIEW"
    return {"exercise_status": "IN_PROGRESS", "pair": outcome, "elapsed_seconds": seconds,
            "missing_checks": missing, "failed_checks": failures, "unverified_checks": unknown,
            "incomplete": incomplete, "services": services, "storage_free_percent": storage,
            "telemetry_status": telemetry, "metric_minima": metrics,
            "manual_review": ["same host, project and containers", "Grafana panel and Kuma history",
                              "storage identity, mounts, logs and permissions", "BH-01 to BH-14 and sanitisation"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=Path)
    parser.add_argument("b", type=Path)
    args = parser.parse_args()
    try:
        result = compare(read_private(args.a), read_private(args.b))
        print(json.dumps(result, indent=2, allow_nan=False))
        return {"READY_FOR_REVIEW": 0, "FINDINGS": 1, "INCOMPLETE": 2}[result["pair"]]
    except InvalidPair as exc:
        print("INVALID_PAIR:", exc, file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        print("INVALID_PAIR: unreadable or malformed private reports.", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
