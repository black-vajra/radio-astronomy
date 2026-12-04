#!/usr/bin/env python3

import os
import sys
import ssl
import json
import time
import uuid
import fcntl
import shutil
import hashlib
import sqlite3
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen

ROOT = Path("/home/sable/radio-live")
DB = ROOT / "database/radio.sqlite3"

SOURCE = "chime-frb"
CATALOG = "catalog2"
VERSION = "20251231"
ADAPTER = "0.1.0"

BASE = "https://chime-frb.ca/api/v1"
PAGE = 1
PAGE_SIZE = 5

CONFIG = json.loads(
    (ROOT / "config/project.json").read_text()
)

LIMIT = min(
    CONFIG["acquisition"]["maximum_response_bytes"],
    2 * 1024 * 1024
)

CTX = ssl.create_default_context()

def utc():
    return datetime.now(timezone.utc).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    )

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def storage_check():
    limits = CONFIG["storage"]

    free = shutil.disk_usage(ROOT).free

    used = sum(
        p.stat().st_size
        for p in ROOT.rglob("*")
        if p.is_file() and not p.is_symlink()
    )

    reserve = LIMIT + 16 * 1024 * 1024

    require(
        free - reserve >= limits["minimum_free_bytes"],
        "Filesystem free-space threshold reached"
    )

    require(
        used + reserve <= limits["maximum_bytes"],
        "Project storage ceiling reached"
    )

    if used >= limits["warning_bytes"]:
        print("[WARNING] Project storage warning threshold")

def preserve(payload):
    sha = digest(payload)

    directory = ROOT / "raw" / SOURCE / sha[:2]
    directory.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700
    )

    path = directory / f"{sha}.json"

    require(
        not path.is_symlink(),
        "Unexpected raw payload symlink"
    )

    if path.exists():
        require(
            digest(path.read_bytes()) == sha,
            "Existing raw payload checksum mismatch"
        )

        print("[REUSED] Raw payload:", sha)

    else:
        fd, temporary = tempfile.mkstemp(
            prefix=".payload-",
            dir=directory
        )

        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fchmod(handle.fileno(), 0o400)
                os.fsync(handle.fileno())

            os.link(temporary, path)

            dfd = os.open(directory, os.O_DIRECTORY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)

        finally:
            os.unlink(temporary)

        print("[SAVED] Raw payload:", sha)

    return sha, str(path.relative_to(ROOT))

def fetch(conn, endpoint):
    storage_check()

    run_id = str(uuid.uuid4())
    url = BASE + endpoint

    with conn:
        conn.execute("""
            INSERT INTO fetch_runs (
                run_id, source_id, request_url,
                started_utc, status, adapter_version
            ) VALUES (?, ?, ?, ?, 'running', ?)
        """, (
            run_id, SOURCE, url, utc(), ADAPTER
        ))

    print("\nRequest:", url)
    print("Run ID:", run_id)

    status = None

    try:
        request = Request(
            url,
            headers={
                "User-Agent":
                    "RadioAstronomyDataAnalysis/0.1",
                "Accept": "application/json",
                "Accept-Encoding": "identity"
            }
        )

        with urlopen(
            request,
            context=CTX,
            timeout=20
        ) as response:

            status = response.status
            final_url = response.url
            content_type = response.headers.get(
                "Content-Type"
            )
            headers = dict(response.headers.items())

            payload = response.read(LIMIT + 1)

        require(
            len(payload) <= LIMIT,
            "Response size limit exceeded"
        )

        retrieved = utc()

        sha, relative_path = preserve(payload)

        with conn:
            conn.execute("""
                INSERT INTO raw_payloads VALUES (
                    ?, ?, ?, ?
                )
                ON CONFLICT(sha256) DO NOTHING
            """, (
                sha, relative_path,
                len(payload), retrieved
            ))

            conn.execute("""
                INSERT INTO fetch_payloads VALUES (
                    ?, ?, ?, ?, ?, ?
                )
            """, (
                run_id, sha, retrieved,
                final_url, content_type,
                canonical(headers)
            ))

        require(status == 200, "Unexpected HTTP status")

        result = json.loads(payload)

        require(
            isinstance(result, dict),
            "Invalid top-level JSON structure"
        )

        print("[PASS] HTTP", status)
        print("Bytes:", len(payload))
        print("Retrieved:", retrieved)

        return result, run_id, sha, retrieved

    except BaseException as exc:
        with conn:
            conn.execute("""
                UPDATE fetch_runs
                SET status = 'failed',
                    completed_utc = ?,
                    http_status = ?,
                    error_message = ?
                WHERE run_id = ?
            """, (
                utc(), status, str(exc), run_id
            ))

        raise

def finish(conn, run_id):
    conn.execute("""
        UPDATE fetch_runs
        SET status = 'success',
            completed_utc = ?,
            http_status = 200
        WHERE run_id = ?
    """, (utc(), run_id))

def fail_run(conn, run_id, exc):
    with conn:
        conn.execute("""
            UPDATE fetch_runs
            SET status = 'failed',
                completed_utc = ?,
                error_message = ?
            WHERE run_id = ?
        """, (utc(), str(exc), run_id))

FIELDS = {
    "tns_name": "tns_name",
    "repeater_name": "repeater_name",
    "mjd_400": "mjd_400",
    "mjd_400_err": "mjd_400_err",
    "mjd_inf": "mjd_inf",
    "mjd_inf_err": "mjd_inf_err",
    "ra_deg": "ra",
    "ra_err_deg": "ra_err",
    "dec_deg": "dec",
    "dec_err_deg": "dec_err",
    "dm_fitb": "dm_fitb",
    "dm_fitb_err": "dm_fitb_err",
    "bonsai_dm": "bonsai_dm",
    "dm_exc_ne2001": "dm_exc_ne2001",
    "dm_exc_ymw16": "dm_exc_ymw16",
    "snr_fitb": "snr_fitb",
    "bonsai_snr": "bonsai_snr",
    "fluence_jy_ms": "fluence",
    "fluence_err_jy_ms": "fluence_err",
    "flux_jy": "flux",
    "flux_err_jy": "flux_err",
    "width_seconds": "width_fitb",
    "width_err_seconds": "width_fitb_err",
    "scattering_seconds": "scat_time",
    "scattering_err_seconds": "scat_time_err",
    "low_freq_mhz": "low_freq",
    "high_freq_mhz": "high_freq",
    "peak_freq_mhz": "peak_freq",
    "excluded_flag": "excluded_flag",
    "sidelobe_flag": "sidelobe_flag",
    "catalog1_flag": "catalog1_flag",
    "flag_frac": "flag_frac"
}

def ingest(conn, rows, run_id, sha, retrieved):
    inserted = 0
    reused = 0

    for index, row in enumerate(rows):

        event = row.get("event_id")
        sub = row.get("sub_num")

        require(
            isinstance(event, str) and event.strip(),
            "Missing native event identifier"
        )

        require(
            type(sub) is int and sub >= 0,
            "Invalid sub-burst number"
        )

        native = canonical(row)
        row_sha = digest(native.encode("utf-8"))

        conn.execute("""
            INSERT INTO source_records (
                source_id, catalog_id,
                native_event_id, native_sub_num,
                first_seen_utc
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (
                source_id, catalog_id,
                native_event_id, native_sub_num
            ) DO NOTHING
        """, (
            SOURCE, CATALOG, event, sub, retrieved
        ))

        record_id = conn.execute("""
            SELECT record_id FROM source_records
            WHERE source_id = ?
              AND catalog_id = ?
              AND native_event_id = ?
              AND native_sub_num = ?
        """, (
            SOURCE, CATALOG, event, sub
        )).fetchone()[0]

        values = {
            "record_id": record_id,
            "catalog_version": VERSION,
            "row_sha256": row_sha,
            "native_json": native,
            "first_retrieved_utc": retrieved,
            "time_scale": "UTC",
            "coordinate_reference": "J2000"
        }

        values.update({
            target: row.get(original)
            for target, original in FIELDS.items()
        })

        columns = ", ".join(values)
        placeholders = ", ".join(
            "?" for _ in values
        )

        cursor = conn.execute(
            f"INSERT INTO observations ({columns}) "
            f"VALUES ({placeholders}) "
            "ON CONFLICT "
            "(record_id, catalog_version, row_sha256) "
            "DO NOTHING",
            tuple(values.values())
        )

        if cursor.rowcount == 1:
            inserted += 1
        else:
            reused += 1

        observation_id = conn.execute("""
            SELECT observation_id FROM observations
            WHERE record_id = ?
              AND catalog_version = ?
              AND row_sha256 = ?
        """, (
            record_id, VERSION, row_sha
        )).fetchone()[0]

        conn.execute("""
            INSERT INTO observation_links
            VALUES (?, ?, ?, ?)
            ON CONFLICT DO NOTHING
        """, (
            observation_id, run_id, sha, index
        ))

    return inserted, reused

def main():
    require(
        os.uname().nodename == "sable-hp",
        "Incorrect execution host"
    )

    require(DB.is_file(), "Database missing")

    # This adapter is manual-sample-only.
    require(
        CONFIG["acquisition"]["enabled"] is False,
        "Unexpected continuous acquisition state"
    )

    lock = open(ROOT / "state/acquisition.lock", "a")

    fcntl.flock(
        lock,
        fcntl.LOCK_EX | fcntl.LOCK_NB
    )

    conn = sqlite3.connect(DB)

    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA synchronous = FULL")

        require(
            conn.execute(
                "PRAGMA user_version"
            ).fetchone() in ((1,), (2,)),
            "Unsupported database schema"
        )

        with conn:
            cursor = conn.execute("""
                UPDATE fetch_runs
                SET status = 'interrupted',
                    completed_utc = ?,
                    error_message =
                        'Recovered unfinished manual run'
                WHERE status = 'running'
                  AND source_id = ?
            """, (utc(), SOURCE))

        print("Recovered unfinished runs:",
              cursor.rowcount)

        print("\n=== CATALOG METADATA ===")

        metadata, run_id, sha, retrieved = fetch(
            conn,
            f"/catalogs/{CATALOG}?version={VERSION}"
        )

        try:
            require(
                metadata.get("id") == CATALOG,
                "Catalog identity mismatch"
            )

            require(
                metadata.get("version") == VERSION,
                "Catalog version mismatch"
            )

            expected = metadata["counts"]["rows"]

            require(
                type(expected) is int and expected > 0,
                "Invalid catalog row count"
            )

            native = canonical(metadata)

            with conn:
                conn.execute("""
                    INSERT INTO catalog_releases
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT DO NOTHING
                """, (
                    SOURCE, CATALOG, VERSION,
                    metadata.get("published_at"),
                    expected, native
                ))

                stored = conn.execute("""
                    SELECT metadata_json
                    FROM catalog_releases
                    WHERE source_id = ?
                      AND catalog_id = ?
                      AND version = ?
                """, (
                    SOURCE, CATALOG, VERSION
                )).fetchone()[0]

                require(
                    stored == native,
                    "Same-version catalog metadata changed"
                )

                finish(conn, run_id)

        except BaseException as exc:
            fail_run(conn, run_id, exc)
            raise

        print("[PASS] Catalog metadata registered")
        print("Expected catalog rows:", expected)

        time.sleep(3)

        print("\n=== FIVE-ROW SCIENTIFIC SAMPLE ===")

        sample, run_id, sha, retrieved = fetch(
            conn,
            f"/catalogs/{CATALOG}/bursts"
            f"?version={VERSION}"
            f"&page={PAGE}&per_page={PAGE_SIZE}"
        )

        try:
            require(
                sample.get("catalog") == CATALOG,
                "Sample catalog mismatch"
            )

            require(
                sample.get("version") == VERSION,
                "Sample version mismatch"
            )

            require(
                sample.get("page") == PAGE,
                "Unexpected page number"
            )

            require(
                sample.get("per_page") == PAGE_SIZE,
                "Unexpected page size"
            )

            require(
                sample.get("total") == expected,
                "Catalog row-count mismatch"
            )

            rows = sample["rows"]

            require(
                isinstance(rows, list)
                and len(rows) == PAGE_SIZE,
                "Unexpected sample row count"
            )

            require(
                all(isinstance(r, dict) for r in rows),
                "Invalid scientific row structure"
            )

            identities = [
                (r.get("event_id"), r.get("sub_num"))
                for r in rows
            ]

            require(
                len(set(identities)) == len(rows),
                "Duplicate native identity in page"
            )

            with conn:
                inserted, reused = ingest(
                    conn, rows, run_id,
                    sha, retrieved
                )

                finish(conn, run_id)

        except BaseException as exc:
            fail_run(conn, run_id, exc)
            raise

        print("\n=== INGESTION RESULTS ===")
        print("Rows received:", len(rows))
        print("New observations:", inserted)
        print("Existing observations:", reused)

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

        print("[PASS] Database integrity")
        print("[PASS] Foreign key integrity")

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
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table:24s} {count:8d}")

        print("\n=== SCIENTIFIC RECORDS ===")

        for row in conn.execute("""
            SELECT tns_name, mjd_400,
                   dm_fitb, excluded_flag
            FROM observations
            ORDER BY mjd_400
        """):
            print(row)

        print("\n[PASS] Manual sample acquisition")
        print("Completed:", utc())

    finally:
        conn.close()
        lock.close()

if __name__ == "__main__":
    main()
