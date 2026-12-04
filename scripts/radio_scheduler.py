#!/usr/bin/env python3

import json
import argparse

from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path.home() / "radio-live"

VERSION = "0.1.0"

TASKS = {
    "local_health": {
        "pattern": "radio-health-*.json",
        "timestamp": "generated_utc",
        "interval": 3600,
        "retry": 3600,
        "network": False
    },
    "chime_inventory": {
        "pattern": "chime-monitor-*.json",
        "timestamp": "completed_utc",
        "interval": 86400,
        "retry": 3600,
        "network": True
    }
}

def parse_time(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("Timestamp lacks timezone")
    return result.astimezone(timezone.utc)

def history(task):
    attempts = []
    successes = []

    for path in (ROOT / "reports").glob(task["pattern"]):

        report = json.loads(path.read_text())
        stamp = parse_time(report[task["timestamp"]])

        attempts.append(stamp)

        if report.get("status") == "PASS":
            successes.append(stamp)

    return (
        max(attempts, default=None),
        max(successes, default=None)
    )

def evaluate(now, attempt, success, interval, retry):

    if any(
        value is not None and value > now
        for value in (attempt, success)
    ):
        return "CLOCK_REVIEW", None

    due = (
        success + timedelta(seconds=interval)
        if success else now
    )

    if attempt and (not success or attempt > success):

        retry_at = attempt + timedelta(seconds=retry)

        if retry_at > now:
            return "RETRY_WAIT", max(due, retry_at)

    if now >= due:
        return "DUE", due

    return "WAIT", due

def self_test():

    now = datetime(2026, 12, 3, tzinfo=timezone.utc)

    cases = [
        ("First execution", None, None, "DUE"),
        ("Recent success",
         now - timedelta(minutes=10),
         now - timedelta(minutes=10), "WAIT"),
        ("Extended downtime",
         now - timedelta(days=3),
         now - timedelta(days=3), "DUE"),
        ("Recent failure",
         now - timedelta(minutes=10),
         now - timedelta(days=2), "RETRY_WAIT"),
        ("Retry delay elapsed",
         now - timedelta(hours=2),
         now - timedelta(days=2), "DUE"),
        ("Future timestamp",
         now + timedelta(hours=1),
         None, "CLOCK_REVIEW")
    ]

    for label, attempt, success, expected in cases:

        actual, _ = evaluate(
            now, attempt, success, 86400, 3600
        )

        if actual != expected:
            raise RuntimeError(
                f"{label}: expected {expected}, got {actual}"
            )

        print("[PASS]", label)

def main():

    now = datetime.now(timezone.utc)

    print("RAD-P12-001 — PERSISTENT SCHEDULER")
    print("Version:", VERSION)
    print("UTC:", now.isoformat())
    print("Mode: PLANNING ONLY")

    for name, task in TASKS.items():

        attempt, success = history(task)

        status, due = evaluate(
            now, attempt, success,
            task["interval"], task["retry"]
        )

        print(f"\n--- {name.upper()} ---")
        print("Last attempt:", attempt)
        print("Last success:", success)
        print("Next eligible execution:", due)
        print("Status:", status)
        print("Requires network:", task["network"])

        if success:
            elapsed = (now - success).total_seconds()
            print("Hours since success:",
                  round(elapsed / 3600, 3))

    print("\nNo tasks executed.")
    print("Network requests: 0")
    print("Automatic acquisition: disabled")

parser = argparse.ArgumentParser()
parser.add_argument("--self-test", action="store_true")
args = parser.parse_args()

if args.self_test:
    self_test()
else:
    main()
