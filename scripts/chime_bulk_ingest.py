#!/usr/bin/env python3

import os
import json
import math
import stat
import fcntl
import sqlite3
import hashlib

from pathlib import Path
from collections import Counter

import chime_acquire as adapter

ROOT = adapter.ROOT
DB = adapter.DB

NORMALIZATION_VERSION = "chime-json-v1"

SHA = (
    "97a1f129feb512a27ceb2305aea8b08d"
    "67848989e98092aedb0acd32a1743964"
)

EXPECTED_ROWS = 5045

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def normalize(row):
    clean = {}

    for field, value in row.items():

        if isinstance(value, float):

            if math.isnan(value):
                value = None

            elif math.isinf(value):
                raise ValueError(
                    f"Infinite measurement: {field}"
                )

            elif value.is_integer():
                value = int(value)

        clean[field] = value

    return clean

def count(conn, table):
    return conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

def verify_archive(conn):

    print("\n=== INDEPENDENT PROVENANCE VERIFICATION ===")

    payloads = {}

    for sha, relative, size in conn.execute("""
        SELECT sha256, relative_path, size_bytes
        FROM raw_payloads
    """):
        path = ROOT / relative

        require(
            not path.is_symlink()
            and path.is_file()
            and path.resolve().is_relative_to(
                ROOT / "raw"
            ),
            "Unsafe raw payload path"
        )

        payload = path.read_bytes()

        require(
            len(payload) == size,
            "Raw payload size mismatch"
        )

        require(
            adapter.digest(payload) == sha,
            "Raw payload checksum mismatch"
        )

        require(
            stat.S_IMODE(path.stat().st_mode) == 0o400,
            "Unexpected raw payload permissions"
        )

        payloads[sha] = json.loads(payload)

    verified = 0

    for obs_id, row_sha, native, sha, index in conn.execute("""
        SELECT o.observation_id,
               o.row_sha256,
               o.native_json,
               l.sha256,
               l.row_index
        FROM observations o
        JOIN observation_links l
          ON l.observation_id = o.observation_id
    """):

        require(
            adapter.digest(native.encode("utf-8"))
            == row_sha,
            f"Observation checksum mismatch: {obs_id}"
        )

        data = payloads[sha]

        if isinstance(data, list):
            original = normalize(data[index])
        else:
            original = data["rows"][index]

        require(
            adapter.canonical(original) == native,
            f"Provenance mismatch: {obs_id}"
        )

        verified += 1

    require(
        verified == count(conn, "observation_links"),
        "Incomplete provenance verification"
    )

    require(
        conn.execute("""
            SELECT COUNT(*)
            FROM observations o
            WHERE NOT EXISTS (
                SELECT 1 FROM observation_links l
                WHERE l.observation_id = o.observation_id
            )
        """).fetchone() == (0,),
        "Observation without provenance"
    )

    print("[PASS] All raw payload checksums")
    print("[PASS] All observation checksums")
    print("[PASS] All observation provenance links")
    print("Verified links:", verified)

def main(conn):

    require(
        conn.execute(
            "PRAGMA user_version"
        ).fetchone() in ((1,), (2,)),
        "Unsupported schema version"
    )

    require(
        adapter.CONFIG["acquisition"]["enabled"] is False,
        "Unexpected acquisition configuration"
    )

    adapter.storage_check()

    release = conn.execute("""
        SELECT expected_rows, published_at
        FROM catalog_releases
        WHERE source_id = ?
          AND catalog_id = ?
          AND version = ?
    """, (
        adapter.SOURCE,
        adapter.CATALOG,
        adapter.VERSION
    )).fetchone()

    require(
        release is not None
        and release[0] == EXPECTED_ROWS,
        "Unexpected catalog release"
    )

    provenance = conn.execute("""
        SELECT p.relative_path,
               p.size_bytes,
               l.run_id,
               l.retrieved_utc
        FROM raw_payloads p
        JOIN fetch_payloads l
          ON l.sha256 = p.sha256
        JOIN fetch_runs f
          ON f.run_id = l.run_id
        WHERE p.sha256 = ?
          AND f.status = 'success'
          AND f.source_id = 'chime-frb'
          AND f.request_url = ?
        ORDER BY l.retrieved_utc
        LIMIT 1
    """, (
        SHA,
        "https://assets.chime-frb.ca/catalogs/"
        "catalog2/releases/20251231/data/"
        "chimefrbcat2.json"
    )).fetchone()

    require(
        provenance is not None,
        "Missing original download provenance"
    )

    relative, size, run_id, retrieved = provenance

    path = ROOT / relative

    require(
        path.resolve().is_relative_to(ROOT / "raw")
        and not path.is_symlink(),
        "Unsafe catalog path"
    )

    payload = path.read_bytes()

    require(
        len(payload) == size
        and adapter.digest(payload) == SHA,
        "Original catalog integrity failure"
    )

    print("[PASS] Original catalog verified")
    print("Original retrieval UTC:", retrieved)
    print("Publication date:", release[1])
    print("Normalization:", NORMALIZATION_VERSION)

    rows = json.loads(payload)

    require(
        isinstance(rows, list)
        and len(rows) == EXPECTED_ROWS,
        "Unexpected catalog row count"
    )

    normalized = []
    identities = {}

    missing = Counter()

    for index, row in enumerate(rows):

        require(
            isinstance(row, dict),
            "Invalid scientific row"
        )

        clean = normalize(row)

        adapter.canonical(clean)

        event = clean.get("event_id")
        sub = clean.get("sub_num")

        require(
            isinstance(event, str)
            and bool(event.strip()),
            "Invalid event identifier"
        )

        require(
            type(sub) is int and sub >= 0,
            "Invalid sub-burst identifier"
        )

        key = (event, sub)

        require(
            key not in identities,
            f"Duplicate identity: {key}"
        )

        identities[key] = clean
        normalized.append(clean)

        for field, value in clean.items():
            if value is None:
                missing[field] += 1

    print("[PASS] All catalog identities unique")
    print("[PASS] Strict JSON normalization")

    existing = conn.execute("""
        SELECT s.native_event_id,
               s.native_sub_num,
               o.native_json
        FROM observations o
        JOIN source_records s
          ON s.record_id = o.record_id
        WHERE s.source_id = ?
          AND s.catalog_id = ?
          AND o.catalog_version = ?
    """, (
        adapter.SOURCE,
        adapter.CATALOG,
        adapter.VERSION
    )).fetchall()

    for event, sub, native in existing:

        require(
            (event, sub) in identities,
            "Existing identity missing from catalog"
        )

        require(
            adapter.canonical(
                identities[(event, sub)]
            ) == native,
            "Existing observation differs from catalog"
        )

    print("[PASS] Existing observations compatible")
    print("Existing observations:", len(existing))

    before_fetches = count(conn, "fetch_runs")
    before_payloads = count(conn, "raw_payloads")

    print("\n=== TRANSACTIONAL BULK INGESTION ===")

    conn.execute("BEGIN IMMEDIATE")

    try:
        inserted, reused = adapter.ingest(
            conn,
            normalized,
            run_id,
            SHA,
            retrieved
        )

        require(
            count(conn, "source_records")
            == EXPECTED_ROWS,
            "Native record coverage mismatch"
        )

        require(
            count(conn, "observations")
            == EXPECTED_ROWS,
            "Observation coverage mismatch"
        )

        require(
            conn.execute("""
                SELECT COUNT(*)
                FROM observation_links
                WHERE sha256 = ?
            """, (SHA,)).fetchone()
            == (EXPECTED_ROWS,),
            "Incomplete bulk provenance"
        )

        stored_identities = set(conn.execute("""
            SELECT native_event_id, native_sub_num
            FROM source_records
            WHERE source_id = ?
              AND catalog_id = ?
        """, (
            adapter.SOURCE,
            adapter.CATALOG
        )).fetchall())

        require(
            stored_identities == set(identities),
            "Complete identity coverage check failed"
        )

        require(
            count(conn, "fetch_runs") == before_fetches,
            "Unexpected acquisition history change"
        )

        require(
            count(conn, "raw_payloads") == before_payloads,
            "Unexpected raw archive change"
        )

        verify_archive(conn)

        require(
            conn.execute(
                "PRAGMA integrity_check"
            ).fetchone() == ("ok",),
            "Database integrity failure"
        )

        require(
            conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall() == [],
            "Foreign key integrity failure"
        )

        conn.commit()

    except BaseException:
        conn.rollback()
        print("[FAIL] Bulk transaction rolled back")
        raise

    print("\n[PASS] Complete catalog transaction committed")

    print("New observations:", inserted)
    print("Existing observations:", reused)
    print("Catalog coverage:", EXPECTED_ROWS)
    print("Coverage percentage: 100.0")

    print("\n=== ARCHIVE INVENTORY ===")

    for table in (
        "sources",
        "catalog_releases",
        "fetch_runs",
        "raw_payloads",
        "fetch_payloads",
        "source_records",
        "observations",
        "observation_links",
        "checkpoints"
    ):
        print(f"{table:24s} {count(conn, table):8d}")

    print("\n=== SCIENTIFIC QUALITY SUMMARY ===")

    for flag, total in conn.execute("""
        SELECT excluded_flag, COUNT(*)
        FROM observations
        GROUP BY excluded_flag
    """):
        print("Excluded flag:", flag, "| Rows:", total)

    for field in (
        "dm_fitb",
        "fluence",
        "flux",
        "ra",
        "dec"
    ):
        print(
            f"Missing {field}:",
            missing[field]
        )

    print("\n[PASS] Complete catalog identity coverage")
    print("[PASS] Database integrity")
    print("[PASS] Foreign key integrity")

    # The pagination checkpoint is deliberately
    # retained independently of bulk coverage.

    print("\n=== PAGINATION CHECKPOINT ===")

    for row in conn.execute("""
        SELECT stream_id, next_page,
               page_size, completed
        FROM checkpoints
    """):
        print(row)

def run():
    require(
        os.uname().nodename == "sable-hp",
        "Incorrect execution host"
    )

    with open(
        ROOT / "state/acquisition.lock", "a"
    ) as lock:

        fcntl.flock(
            lock,
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )

        conn = sqlite3.connect(DB)

        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA synchronous = FULL")
            conn.execute("PRAGMA busy_timeout = 5000")

            print("RAD-P06-004 — BULK INGESTION")
            print("Started:", adapter.utc())

            main(conn)

        finally:
            conn.close()

    conn = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        require(
            count(conn, "observations") == EXPECTED_ROWS,
            "Persistent observation count mismatch"
        )
    finally:
        conn.close()

    print("[PASS] Persistent archive reopened")
    print("[PASS] RAD-P06-004")
    print("Completed:", adapter.utc())
    print("No network requests performed.")

if __name__ == "__main__":
    run()
