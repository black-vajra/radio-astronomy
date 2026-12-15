#!/usr/bin/env python3

import json
import fcntl
import shutil
import sqlite3
import hashlib
import os
import tempfile
from contextlib import closing

from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path("/home/sable/radio-live")
DB = ROOT / "database/radio.sqlite3"

def utc():
    return datetime.now(timezone.utc).isoformat()

def digest(path):
    h = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1048576), b""):
            h.update(chunk)

    return h.hexdigest()

def main():

    config = json.loads(
        (ROOT / "config/project.json").read_text()
    )

    with closing(sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )) as conn:

        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")

        report = {
            "report_version": "1.1.0",
            "generated_utc": utc(),
            "host": os.uname().nodename,
            "database_sha256": digest(DB),
            "counts": {},
            "catalogs": [],
            "warnings": []
        }

        print("RAD-P08-001 — OPERATIONAL HEALTH")
        print("UTC:", report["generated_utc"])

        print("\n=== ARCHIVE INVENTORY ===")

        for table in (
            "sources",
            "catalog_releases",
            "fetch_runs",
            "raw_payloads",
            "source_records",
            "observations",
            "observation_links",
            "checkpoints"
        ):
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            report["counts"][table] = count
            print(f"{table:24s} {count:8d}")

        schema_version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        report["schema_version"] = schema_version

        if schema_version not in (1, 2):
            raise RuntimeError(
                f"Unsupported database schema: {schema_version}"
            )

        if schema_version == 2:
            for table in (
                "radio_localizations",
                "localization_links",
                "optical_host_candidates",
                "persistent_radio_measurements",
                "cross_catalog_links"
            ):
                count = conn.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]

                report["counts"][table] = count
                print(f"{table:32s} {count:8d}")

        print("\n=== ACQUISITION HISTORY ===")

        report["fetch_status"] = dict(conn.execute("""
            SELECT status, COUNT(*)
            FROM fetch_runs
            GROUP BY status
        """).fetchall())

        for status, count in report["fetch_status"].items():
            print(status, count)

        report["last_successful_fetch"] = conn.execute("""
            SELECT MAX(completed_utc)
            FROM fetch_runs
            WHERE status = 'success'
        """).fetchone()[0]

        print("Last successful retrieval:",
              report["last_successful_fetch"])

        print("\n=== CATALOG COVERAGE AND FRESHNESS ===")

        releases = conn.execute("""
            SELECT source_id, catalog_id,
                   version, published_at, expected_rows
            FROM catalog_releases
        """).fetchall()

        epoch = datetime(
            1858, 11, 17, tzinfo=timezone.utc
        )

        for release in releases:

            item = dict(release)

            actual, identities, earliest, latest = conn.execute("""
                SELECT COUNT(*),
                       COUNT(DISTINCT o.record_id),
                       MIN(o.mjd_400),
                       MAX(o.mjd_400)
                FROM observations o
                JOIN source_records s
                  ON s.record_id = o.record_id
                WHERE s.source_id = ?
                  AND s.catalog_id = ?
                  AND o.catalog_version = ?
            """, (
                release["source_id"],
                release["catalog_id"],
                release["version"]
            )).fetchone()

            item["record_type"] = "burst_measurement"

            if (
                schema_version == 2
                and release["catalog_id"] == "outriggers1"
                and release["source_id"] == "chime-frb"
            ):
                actual, identities = conn.execute("""
                    SELECT COUNT(*),
                           COUNT(DISTINCT native_event_id)
                    FROM radio_localizations
                    WHERE source_id = ?
                      AND catalog_id = ?
                      AND catalog_version = ?
                """, (
                    release["source_id"],
                    release["catalog_id"],
                    release["version"]
                )).fetchone()

                earliest = None
                latest = None
                item["record_type"] = "radio_localization"

            item["archived_rows"] = actual
            item["distinct_native_records"] = identities
            expected = release["expected_rows"]

            if type(expected) is not int or expected <= 0:
                raise RuntimeError(
                    "Invalid expected catalogue row count: "
                    f"{release['catalog_id']}: {expected}"
                )

            item["coverage_percent"] = (
                identities / expected * 100
            )

            item["earliest_mjd"] = earliest
            item["latest_mjd"] = latest

            if earliest is not None:
                item["earliest_observation_utc_approx"] = (
                    epoch + timedelta(days=earliest)
                ).isoformat()

            if latest is not None:
                latest_date = epoch + timedelta(days=latest)

                item["latest_observation_utc_approx"] = (
                    latest_date.isoformat()
                )

                item["observation_age_days"] = (
                    datetime.now(timezone.utc) - latest_date
                ).days

            item["published_version_complete"] = (
                identities == release["expected_rows"]
                and actual == identities
            )

            report["catalogs"].append(item)

            for key, value in item.items():
                print(f"{key}: {value}")

        print("\n=== RAW PAYLOAD INTEGRITY ===")

        verified = 0
        raw_bytes = 0

        for sha, relative, size in conn.execute("""
            SELECT sha256, relative_path, size_bytes
            FROM raw_payloads
        """):
            path = ROOT / relative

            if (
                path.is_symlink()
                or not path.is_file()
                or not path.resolve().is_relative_to(ROOT / "raw")
                or path.stat().st_size != size
                or digest(path) != sha
            ):
                raise RuntimeError(
                    f"Raw payload integrity failure: {relative}"
                )

            verified += 1
            raw_bytes += size

        report["verified_raw_payloads"] = verified
        report["raw_bytes"] = raw_bytes

        print("[PASS] Verified raw payloads:", verified)

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        if [row[0] for row in integrity] != ["ok"]:
            raise RuntimeError("Database integrity check failed")

        foreign_keys = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_keys:
            raise RuntimeError("Foreign key integrity check failed")

        print("[PASS] Database integrity")
        print("[PASS] Foreign key integrity")


    final_digest = digest(DB)

    report["database_final_sha256"] = final_digest
    report["canonical_database_unchanged"] = (
        final_digest == report["database_sha256"]
    )

    if not report["canonical_database_unchanged"]:
        raise RuntimeError(
            "Canonical database changed during health check"
        )

    print("[PASS] Canonical database unchanged")

    print("\n=== STORAGE HEALTH ===")

    used = sum(
        p.stat().st_size
        for p in ROOT.rglob("*")
        if p.is_file() and not p.is_symlink()
    )

    free = shutil.disk_usage(ROOT).free
    limits = config["storage"]

    report["storage"] = {
        "project_file_bytes": used,
        "filesystem_free_bytes": free,
        "warning_bytes": limits["warning_bytes"],
        "maximum_bytes": limits["maximum_bytes"]
    }

    if used >= limits["warning_bytes"]:
        report["warnings"].append(
            "Project storage warning threshold"
        )

    if used >= limits["maximum_bytes"]:
        report["warnings"].append(
            "Project storage ceiling reached"
        )

    if free < limits["minimum_free_bytes"]:
        report["warnings"].append(
            "Insufficient filesystem free space"
        )

    print("Project usage MiB:", round(used / 1048576, 2))
    print("Filesystem free GiB:", round(free / 1073741824, 2))

    report["continuous_acquisition_enabled"] = (
        config["acquisition"]["enabled"]
    )

    report["remote_source_checked"] = False
    report["database_integrity"] = "PASS"
    report["status"] = (
        "WARNING" if report["warnings"] else "PASS"
    )

    print("\n=== OPERATIONAL STATUS ===")
    print("Status:", report["status"])
    print("Warnings:", report["warnings"])
    print("Continuous acquisition:",
          report["continuous_acquisition_enabled"])

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    path = ROOT / "reports" / f"radio-health-{stamp}.json"

    fd, temporary = tempfile.mkstemp(
        prefix=".health-",
        dir=path.parent
    )

    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

        os.link(temporary, path)

        dfd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)

    finally:
        os.unlink(temporary)

    print("Report:", path)
    print("Report SHA-256:", digest(path))
    if report["status"] == "PASS":
        print("[PASS] RAD-P08-001")
    else:
        print("[WARNING] RAD-P08-001")
        raise SystemExit(2)

def run_locked():

    try:
        lock = (ROOT / "state/acquisition.lock").open("a")
    except OSError as exc:
        print("[FAIL] Acquisition lock access:", exc, flush=True)
        raise SystemExit(1) from exc

    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            print("[FAIL] Acquisition lock occupied", flush=True)
            raise SystemExit(1) from exc
        except OSError as exc:
            print("[FAIL] Acquisition lock error:", exc, flush=True)
            raise SystemExit(1) from exc

        try:
            main()
        except Exception as exc:
            print(
                "[FAIL] Health check:",
                type(exc).__name__, str(exc),
                flush=True
            )
            raise SystemExit(1) from exc


if __name__ == "__main__":
    run_locked()
