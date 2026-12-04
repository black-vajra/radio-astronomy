#!/usr/bin/env python3

import json
import hashlib
import sqlite3
import fcntl

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path("/home/sable/radio-live")
DB = ROOT / "database/radio.sqlite3"

VERSION = "1.0.0"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def inventory(report):

    path = ROOT / report["payload_path"]

    require(
        path.is_file()
        and not path.is_symlink()
        and path.resolve().is_relative_to(
            ROOT / "raw/chime-inventory"
        ),
        "Invalid inventory payload path"
    )

    require(
        digest(path) == report["payload_sha256"],
        "Inventory checksum mismatch"
    )

    data = json.loads(path.read_bytes())

    require(
        data == report["inventory"],
        "Report differs from raw inventory"
    )

    result = {}

    for catalog in data["catalogs"]:

        cid = catalog["id"]

        require(
            cid not in result,
            "Duplicate catalog identifier"
        )

        versions = {}

        for release in catalog["versions"]:

            version = release["version"]

            require(
                version not in versions,
                "Duplicate catalog version"
            )

            versions[version] = release

        require(
            catalog["latest_version"] in versions,
            "Latest version missing from inventory"
        )

        result[cid] = catalog

    return result

def main():

    print("RAD-P10-002 — CATALOG COMPARISON")

    before = digest(DB)

    reports = []

    for path in sorted(
        (ROOT / "reports").glob("chime-monitor-*.json")
    ):

        report = json.loads(path.read_text())

        if report.get("status") == "PASS":
            reports.append((path, report))

    require(reports, "No successful inventory reports")

    current_path, current_report = reports[-1]
    current = inventory(current_report)

    previous = None

    if len(reports) >= 2:
        previous = inventory(reports[-2][1])

    print("Current inventory:", current_path.name)
    print("Successful inventory checks:", len(reports))
    print("Remote catalog families:", len(current))

    conn = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    try:

        local = {
            (cid, version): expected
            for cid, version, expected in conn.execute("""
                SELECT catalog_id, version, expected_rows
                FROM catalog_releases
                WHERE source_id = 'chime-frb'
            """)
        }

        coverage = {
            (cid, version): (identities, rows)
            for cid, version, identities, rows
            in conn.execute("""
                SELECT s.catalog_id,
                       o.catalog_version,
                       COUNT(DISTINCT o.record_id),
                       COUNT(*)
                FROM observations o
                JOIN source_records s
                  ON s.record_id = o.record_id
                WHERE s.source_id = 'chime-frb'
                GROUP BY s.catalog_id, o.catalog_version
            """)
        }

        schema_version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if schema_version == 2:
            for cid, version, identities, rows in conn.execute("""
                SELECT catalog_id,
                       catalog_version,
                       COUNT(DISTINCT native_event_id),
                       COUNT(*)
                FROM radio_localizations
                WHERE source_id = 'chime-frb'
                  AND catalog_id = 'outriggers1'
                GROUP BY catalog_id, catalog_version
            """):
                coverage[(cid, version)] = (
                    identities, rows
                )

    finally:
        conn.close()

    results = []
    changes = []

    print("\n=== REMOTE / LOCAL COMPARISON ===")

    for cid, catalog in current.items():

        version = catalog["latest_version"]
        key = (cid, version)

        remote_rows = catalog["counts"]["rows"]

        identities, rows = coverage.get(key, (0, 0))

        if key in local:

            if (
                identities == remote_rows
                and rows == identities
                and local[key] == remote_rows
            ):
                status = "ARCHIVED_COMPLETE"
            else:
                status = "COVERAGE_REVIEW"

        elif any(
            known_id == cid
            for known_id, known_version in local
        ):
            status = "UNARCHIVED_LATEST_VERSION"

        else:
            status = "UNARCHIVED_CATALOG"

        item = {
            "catalog_id": cid,
            "name": catalog["name"],
            "latest_version": version,
            "published": catalog["published"],
            "remote_rows": remote_rows,
            "local_rows": rows,
            "local_identities": identities,
            "status": status
        }

        results.append(item)

        print(
            f"{cid:14s}",
            f"remote={remote_rows:5d}",
            f"local={rows:5d}",
            status
        )

    print("\n=== INVENTORY CHANGE DETECTION ===")

    if previous is None:

        print("First persistent inventory baseline.")
        print("Historical change detection not yet possible.")

    else:

        for cid in sorted(
            set(current) | set(previous)
        ):

            if cid not in previous:
                change = "CATALOG_ADDED_TO_INVENTORY"

            elif cid not in current:
                change = "CATALOG_REMOVED_FROM_INVENTORY"

            elif (
                current[cid]["latest_version"]
                != previous[cid]["latest_version"]
            ):
                change = "LATEST_VERSION_CHANGED"

            elif current[cid] != previous[cid]:
                change = "METADATA_CHANGED"

            else:
                continue

            changes.append({
                "catalog_id": cid,
                "change": change,
                "previous": previous.get(cid),
                "current": current.get(cid)
            })

            print(cid, change)

        if not changes:
            print("No inventory changes detected.")

    counts = dict(
        Counter(item["status"] for item in results)
    )

    print("\n=== SUMMARY ===")

    for status, count in sorted(counts.items()):
        print(status, count)

    print("Detected inventory changes:", len(changes))

    require(
        digest(DB) == before,
        "Canonical database changed"
    )

    completed = datetime.now(timezone.utc)

    output = {
        "comparison_version": VERSION,
        "generated_utc": completed.isoformat(),
        "database_sha256": before,
        "inventory_report": current_path.name,
        "inventory_sha256":
            current_report["payload_sha256"],
        "previous_inventory_report": (
            reports[-2][0].name
            if previous is not None else None
        ),
        "historical_comparison_available":
            previous is not None,
        "summary": counts,
        "catalogs": results,
        "changes": changes,
        "automatic_acquisition": False
    }

    stamp = completed.strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    path = ROOT / "reports" / f"chime-compare-{stamp}.json"

    with path.open("x") as handle:
        json.dump(output, handle, indent=2, allow_nan=False)
        handle.write("\n")

    print("\nReport:", path)
    print("Report SHA-256:", digest(path))
    print("[PASS] Inventory provenance verified")
    print("[PASS] Canonical database unchanged")
    print("[PASS] RAD-P10-002")
    print("No network requests performed.")

with (ROOT / "state/acquisition.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    main()
