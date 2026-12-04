#!/usr/bin/env python3

import json
import time
import shutil
import sqlite3
import argparse

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "radio-live"
DB = ROOT / "database/radio.sqlite3"
BACKUPS = Path.home() / "radio-backups/snapshots"

def utc():
    return datetime.now(timezone.utc)

def latest_report(pattern, successful=False):

    for path in sorted(
        (ROOT / "reports").glob(pattern),
        reverse=True
    ):
        try:
            data = json.loads(path.read_text())

            if successful and data.get("status") != "PASS":
                continue

            return path, data

        except (OSError, ValueError):
            continue

    return None, {}

def age(timestamp):

    if not timestamp:
        return "Unknown"

    try:
        elapsed = (
            utc() - datetime.fromisoformat(timestamp)
        ).total_seconds()

        if elapsed < 0:
            return "Clock discrepancy"

        days, seconds = divmod(int(elapsed), 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)

        return f"{days}d {hours:02d}h {minutes:02d}m"

    except (ValueError, TypeError):
        return "Unknown"

def render(cycle):

    config = json.loads(
        (ROOT / "config/project.json").read_text()
    )

    conn = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True,
        timeout=5
    )

    try:
        conn.execute("PRAGMA query_only = ON")
        conn.execute("BEGIN")

        counts = {
            table: conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            for table in (
                "observations",
                "source_records",
                "raw_payloads",
                "fetch_runs",
                "observation_links",
                "catalog_releases"
            )
        }

        schema_version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if schema_version == 2:
            for table in (
                "radio_localizations",
                "optical_host_candidates",
                "persistent_radio_measurements",
                "localization_links",
                "cross_catalog_links"
            ):
                counts[table] = conn.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]

            counts["combined_chime_event_ids"] = conn.execute("""
                SELECT COUNT(*) FROM (
                    SELECT native_event_id
                    FROM source_records
                    WHERE source_id = 'chime-frb'
                      AND catalog_id = 'catalog2'

                    UNION

                    SELECT native_event_id
                    FROM radio_localizations
                    WHERE source_id = 'chime-frb'
                      AND catalog_id = 'outriggers1'
                )
            """).fetchone()[0]

        events = conn.execute("""
            SELECT COUNT(DISTINCT native_event_id)
            FROM source_records
            WHERE source_id = 'chime-frb'
              AND catalog_id = 'catalog2'
        """).fetchone()[0]

        repeaters = conn.execute("""
            SELECT COUNT(DISTINCT o.repeater_name)
            FROM observations o
            JOIN source_records s
              ON s.record_id = o.record_id
            WHERE s.source_id = 'chime-frb'
              AND s.catalog_id = 'catalog2'
              AND o.catalog_version = '20251231'
              AND o.repeater_name IS NOT NULL
              AND o.repeater_name <> ''
        """).fetchone()[0]

    finally:
        conn.close()

    _, health = latest_report("radio-health-*.json")
    _, remote = latest_report("chime-monitor-*.json")
    _, success = latest_report(
        "chime-monitor-*.json",
        successful=True
    )

    _, comparison = latest_report(
        "chime-compare-*.json"
    )

    scientific_path, _ = latest_report(
        "chime-baseline-*.json"
    )

    free = shutil.disk_usage(ROOT).free

    uptime = float(
        Path("/proc/uptime").read_text().split()[0]
    )

    snapshots = sorted(
        p for p in BACKUPS.glob("*")
        if p.is_dir()
        and (p / "SHA256SUMS").is_file()
        and (p / "radio-live.tar.gz").is_file()
    )

    print("=" * 66)
    print("         RADIO ASTRONOMY RESEARCH MONITOR")
    print("=" * 66)
    print("Host: sable-hp")
    print("UTC:", utc().isoformat(timespec="seconds"))
    print("Cycle:", cycle)
    print("System uptime:", round(uptime / 3600, 2), "hours")
    print("Filesystem free:", round(free / 2**30, 2), "GiB")

    print("\n--- CUMULATIVE SCIENTIFIC ARCHIVE ---")

    for label, value in counts.items():
        print(f"{label:28s} {value:10,d}")

    print(f"{'CHIME Catalog 2 events':28s} {events:10,d}")
    print(f"{'CHIME repeating sources':28s} {repeaters:10,d}")

    print("\n--- REMOTE CATALOG STATUS ---")

    for catalog in comparison.get("catalogs", []):

        print(
            f"{catalog['catalog_id']:14s}",
            f"{catalog['local_rows']:5d}/"
            f"{catalog['remote_rows']:<5d}",
            catalog["status"]
        )

    print("\n--- OPERATIONAL STATUS ---")

    print("Last recorded health:",
          health.get("status", "Unknown"))

    print("Last health report age:",
          age(health.get("generated_utc")))

    print("Latest remote check:",
          remote.get("status", "Unknown"))

    print("Last successful remote check:",
          success.get("completed_utc", "Unknown"))

    print("Remote check age:",
          age(success.get("completed_utc")))

    print("Revision comparison available:",
          comparison.get(
              "historical_comparison_available", False
          ))

    print("\n--- BACKUP AND SCIENTIFIC REPORTS ---")

    print("Local snapshots:", len(snapshots))
    print("Latest snapshot:",
          snapshots[-1].name if snapshots else "None")

    print("Latest scientific report:",
          scientific_path.name if scientific_path else "None")

    print("\n--- ACQUISITION STATE ---")

    print("Automatic acquisition:",
          config["acquisition"]["enabled"])

    print("Remote polling: DISABLED")
    print("Mode: LOCAL MONITORING")
    print("Network requests this cycle: 0")
    print("=" * 66, flush=True)

parser = argparse.ArgumentParser()

parser.add_argument(
    "--interval", type=int, default=30
)

parser.add_argument(
    "--cycles", type=int, default=0
)

args = parser.parse_args()

if args.interval < 5 or args.cycles < 0:
    parser.error("Invalid monitoring interval or cycle count")

cycle = 0

try:
    while True:

        cycle += 1

        try:
            render(cycle)
        except Exception as exc:
            print("[FAIL] Monitoring cycle:", exc, flush=True)

        if args.cycles and cycle >= args.cycles:
            break

        time.sleep(args.interval)

except KeyboardInterrupt:
    print("\nMonitor stopped cleanly.")
