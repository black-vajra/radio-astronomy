#!/usr/bin/env python3

import json
import math
import fcntl
import hashlib
import sqlite3
import statistics

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path("/home/sable/radio-live")
DB = ROOT / "database/radio.sqlite3"

VERSION = "1.0.0"

def utc():
    return datetime.now(timezone.utc).isoformat()

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def percentile(values, fraction):
    position = (len(values) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)

    return (
        values[lower]
        + (values[upper] - values[lower])
        * (position - lower)
    )

def describe(values):
    values = sorted(values)

    if not values:
        return {"count": 0}

    return {
        "count": len(values),
        "minimum": values[0],
        "p05": percentile(values, 0.05),
        "p25": percentile(values, 0.25),
        "median": statistics.median(values),
        "mean": statistics.mean(values),
        "p75": percentile(values, 0.75),
        "p95": percentile(values, 0.95),
        "p99": percentile(values, 0.99),
        "maximum": values[-1],
        "standard_deviation": statistics.pstdev(values)
    }

def run():
    started = utc()

    database_hash = sha256(DB)

    conn = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA query_only = ON")
    conn.execute("BEGIN")

    observations = conn.execute("""
        SELECT o.*, s.native_event_id, s.native_sub_num
        FROM observations o
        JOIN source_records s
          ON s.record_id = o.record_id
        WHERE s.source_id = 'chime-frb'
          AND s.catalog_id = 'catalog2'
          AND o.catalog_version = '20251231'
    """).fetchall()

    if len(observations) != 5045:
        raise RuntimeError("Unexpected catalog coverage")

    eligible = [
        row for row in observations
        if row["excluded_flag"] == 0
        and row["sidelobe_flag"] == 0
    ]

    report = {
        "analysis": "CHIME/FRB descriptive baseline",
        "analysis_version": VERSION,
        "started_utc": started,
        "catalog": "catalog2",
        "catalog_version": "20251231",
        "database_sha256": database_hash,
        "script_sha256": sha256(Path(__file__)),
        "total_rows": len(observations),
        "eligible_rows": len(eligible),
        "selection": {
            "excluded_flag": 0,
            "sidelobe_flag": 0,
            "unit_of_analysis": "catalog row / sub-burst",
            "missing_values": "omitted per measurement",
            "interpretation": "descriptive, not population inference"
        },
        "statistics": {},
        "repeaters": [],
        "high_dm_review_list": []
    }

    print("RAD-P07-001 — SCIENTIFIC BASELINE")
    print("Started:", started)
    print("Total catalog rows:", len(observations))
    print("Quality-filtered rows:", len(eligible))

    fields = {
        "dm_fitb": "pc cm^-3",
        "bonsai_dm": "pc cm^-3",
        "dm_exc_ne2001": "pc cm^-3",
        "dm_exc_ymw16": "pc cm^-3",
        "fluence_jy_ms": "Jy ms",
        "flux_jy": "Jy",
        "width_seconds": "s",
        "scattering_seconds": "s",
        "low_freq_mhz": "MHz",
        "high_freq_mhz": "MHz",
        "peak_freq_mhz": "MHz",
        "snr_fitb": "dimensionless"
    }

    print("\n=== DESCRIPTIVE STATISTICS ===")

    for field, unit in fields.items():

        values = [
            row[field]
            for row in eligible
            if row[field] is not None
            and math.isfinite(row[field])
        ]

        result = describe(values)
        result["unit"] = unit
        result["missing"] = len(eligible) - len(values)

        report["statistics"][field] = result

        print(f"\n--- {field} ({unit}) ---")

        for key, value in result.items():
            if isinstance(value, float):
                print(f"{key:22s} {value:.8g}")
            else:
                print(f"{key:22s} {value}")

    print("\n=== REPEATING SOURCES ===")

    repeaters = conn.execute("""
        SELECT repeater_name,
               COUNT(*) AS measurement_rows,
               COUNT(DISTINCT native_event_id) AS events,
               MIN(mjd_400) AS earliest_mjd,
               MAX(mjd_400) AS latest_mjd,
               MIN(dm_fitb) AS minimum_dm,
               MAX(dm_fitb) AS maximum_dm
        FROM observations o
        JOIN source_records s
          ON s.record_id = o.record_id
        WHERE s.source_id = 'chime-frb'
          AND s.catalog_id = 'catalog2'
          AND o.catalog_version = '20251231'
          AND repeater_name IS NOT NULL
          AND repeater_name <> ''
        GROUP BY repeater_name
        ORDER BY events DESC, repeater_name
    """).fetchall()

    report["repeaters"] = [
        dict(row) for row in repeaters
    ]

    print("Distinct repeating sources:", len(repeaters))

    for row in repeaters[:15]:
        print(
            f"{row['repeater_name']:20s}",
            f"events={row['events']:4d}",
            f"rows={row['measurement_rows']:4d}"
        )

    print("\n=== HIGH DISPERSION MEASURE REVIEW ===")

    ranked = sorted(
        [
            row for row in eligible
            if row["dm_fitb"] is not None
            and math.isfinite(row["dm_fitb"])
        ],
        key=lambda row: row["dm_fitb"],
        reverse=True
    )

    seen = set()

    for row in ranked:

        event = row["native_event_id"]

        if event in seen:
            continue

        seen.add(event)

        record = {
            key: row[key]
            for key in (
                "observation_id",
                "native_event_id",
                "native_sub_num",
                "tns_name",
                "repeater_name",
                "mjd_400",
                "ra_deg",
                "dec_deg",
                "dm_fitb",
                "dm_fitb_err",
                "dm_exc_ne2001",
                "dm_exc_ymw16",
                "snr_fitb",
                "flag_frac"
            )
        }

        record["classification"] = (
            "descriptive high-DM review item"
        )

        report["high_dm_review_list"].append(record)

        print(
            row["tns_name"],
            "DM:", row["dm_fitb"],
            "DM excess NE2001:", row["dm_exc_ne2001"],
            "S/N:", row["snr_fitb"]
        )

        if len(seen) >= 10:
            break

    conn.close()

    if sha256(DB) != database_hash:
        raise RuntimeError(
            "Database changed during analysis"
        )

    report["completed_utc"] = utc()

    report["limitations"] = [
        "Catalog rows are not independent bursts.",
        "Repeater counts include all quality flags.",
        "Exposure and sensitivity effects are not corrected.",
        "Flux and fluence may be lower limits.",
        "High DM alone does not establish an anomaly.",
        "No discovery or physical association is claimed.",
        "This catalog does not provide raw spectral data."
    ]

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    output = (
        ROOT / "reports"
        / f"chime-baseline-{stamp}.json"
    )

    with output.open("x") as handle:
        json.dump(
            report,
            handle,
            indent=2,
            allow_nan=False
        )
        handle.write("\n")

    print("\n=== ANALYSIS MANIFEST ===")
    print("Database SHA-256:", database_hash)
    print("Report:", output)
    print("Report SHA-256:", sha256(output))
    print("[PASS] Canonical database unchanged")
    print("[PASS] Scientific baseline preserved")
    print("[PASS] RAD-P07-001")

with (ROOT / "state/acquisition.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    run()
