#!/usr/bin/env python3

import json
import math
import uuid
import sqlite3
import hashlib
import fcntl
import tempfile

from pathlib import Path

import chime_acquire as adapter

ROOT = adapter.ROOT
DB = adapter.DB

SOURCE = "chime-frb"
CATALOG = "outriggers1"
VERSION = "2502.11217v2"
ADAPTER = "outrigger-1.0.0"

PREFLIGHT = (
    "outrigger-preflight-20261203T200739946081Z.json"
)

FULL = (
    "outrigger-full-20261203T201050029511Z.json"
)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_digest(path):
    return digest(path.read_bytes())

def load_report(name):
    data = json.loads(
        (ROOT / "reports" / name).read_text()
    )
    require(data["status"] == "PASS", "Invalid report")
    return data

def verify_payload(relative, sha):
    path = ROOT / relative

    require(
        path.is_file()
        and not path.is_symlink()
        and path.resolve().is_relative_to(
            ROOT / "raw/chime-outriggers"
        ),
        "Invalid raw payload path"
    )

    payload = path.read_bytes()

    require(
        digest(payload) == sha,
        "Raw payload checksum mismatch"
    )

    return payload

def register_payload(conn, item):

    sha = item["sha256"]
    relative = item["relative_path"]
    retrieved = item["retrieved_utc"]
    url = item["request_url"]

    payload = verify_payload(relative, sha)

    # Stable identity for previously recorded retrieval.
    run_id = str(uuid.uuid5(
        uuid.NAMESPACE_URL,
        SOURCE + "|" + url + "|" + retrieved
    ))

    conn.execute("""
        INSERT INTO fetch_runs (
            run_id, source_id, request_url,
            started_utc, completed_utc,
            status, http_status, adapter_version
        ) VALUES (?, ?, ?, ?, ?, 'success', 200, ?)
        ON CONFLICT DO NOTHING
    """, (
        run_id, SOURCE, url,
        item["started_utc"], retrieved, ADAPTER
    ))

    conn.execute("""
        INSERT INTO raw_payloads (
            sha256, relative_path,
            size_bytes, first_retrieved_utc
        ) VALUES (?, ?, ?, ?)
        ON CONFLICT DO NOTHING
    """, (
        sha, relative, len(payload), retrieved
    ))

    stored = conn.execute("""
        SELECT relative_path, size_bytes
        FROM raw_payloads
        WHERE sha256 = ?
    """, (sha,)).fetchone()

    require(
        stored == (relative, len(payload)),
        "Existing payload provenance differs"
    )

    headers = item["headers"]

    content_type = next(
        (
            value for key, value in headers.items()
            if key.lower() == "content-type"
        ),
        None
    )

    conn.execute("""
        INSERT INTO fetch_payloads (
            run_id, sha256, retrieved_utc,
            final_url, content_type, headers_json
        ) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT DO NOTHING
    """, (
        run_id, sha, retrieved,
        url, content_type,
        adapter.canonical(headers)
    ))

    return run_id, json.loads(payload)

def ingest(conn):

    preflight = load_report(PREFLIGHT)
    full = load_report(FULL)

    provenance = preflight["provenance"]

    metadata_run, metadata = register_payload(
        conn, provenance[0]
    )

    sample_run, sample = register_payload(
        conn, provenance[1]
    )

    require(
        metadata == preflight["metadata"],
        "Metadata report differs from raw data"
    )

    require(
        sample == preflight["sample"],
        "Sample report differs from raw data"
    )

    full_item = {
        "sha256": full["payload_sha256"],
        "relative_path": full["payload_path"],
        "retrieved_utc": full["retrieved_utc"],
        "started_utc": full["started_utc"],
        "request_url": full["request_url"],
        "headers": full["headers"]
    }

    full_run, data = register_payload(
        conn, full_item
    )

    require(
        metadata["id"] == CATALOG
        and metadata["version"] == VERSION
        and metadata["counts"]["rows"] == 83,
        "Unexpected metadata"
    )

    require(
        data["catalog"] == CATALOG
        and data["version"] == VERSION
        and data["total"] == 83
        and len(data["rows"]) == 83,
        "Unexpected full catalog"
    )

    conn.execute("""
        INSERT INTO catalog_releases (
            source_id, catalog_id, version,
            published_at, expected_rows, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT DO NOTHING
    """, (
        SOURCE, CATALOG, VERSION,
        metadata.get("published_at"),
        83, adapter.canonical(metadata)
    ))

    release = conn.execute("""
        SELECT expected_rows, metadata_json
        FROM catalog_releases
        WHERE source_id = ?
          AND catalog_id = ?
          AND version = ?
    """, (SOURCE, CATALOG, VERSION)).fetchone()

    require(
        release == (83, adapter.canonical(metadata)),
        "Existing release metadata differs"
    )

    inserted = 0
    reused = 0
    identities = {}
    seen = set()

    for index, row in enumerate(data["rows"]):

        event = row["event_id"]

        require(
            isinstance(event, str)
            and bool(event.strip())
            and event not in seen,
            "Invalid or duplicate event identifier"
        )

        seen.add(event)

        native = adapter.canonical(row)
        sha = digest(native.encode())

        values = {
            "source_id": SOURCE,
            "catalog_id": CATALOG,
            "catalog_version": VERSION,
            "native_event_id": event,
            "tns_name": row["tns_name"],
            "repeater_name": row["repeater_name"],
            "ra_deg": row["ra"],
            "dec_deg": row["dec"],
            "coordinate_reference": "ICRS",
            "major_sigma_arcmin": row["a_err"],
            "minor_sigma_arcmin": row["b_err"],
            "position_angle_deg": row["theta"],
            "dm": row["dm"],
            "dm_ne2001": row["dm_ne2001"],
            "dm_halo_yt20": row["dm_halo_yt20"],
            "flux_jy": row["flux"],
            "flux_err_jy": row["flux_err"],
            "fluence_jy_ms": row["fluence"],
            "fluence_err_jy_ms": row["fluence_err"],
            "host_class": row["host_class"],
            "host_notes": row["host_notes"],
            "native_json": native,
            "row_sha256": sha,
            "first_retrieved_utc": full["retrieved_utc"]
        }

        columns = ",".join(values)
        placeholders = ",".join("?" for _ in values)

        cursor = conn.execute(
            f"INSERT INTO radio_localizations "
            f"({columns}) VALUES ({placeholders}) "
            "ON CONFLICT DO NOTHING",
            tuple(values.values())
        )

        if cursor.rowcount == 1:
            inserted += 1
        else:
            reused += 1

        loc_id = conn.execute("""
            SELECT localization_id
            FROM radio_localizations
            WHERE source_id = ?
              AND catalog_id = ?
              AND catalog_version = ?
              AND native_event_id = ?
              AND row_sha256 = ?
        """, (
            SOURCE, CATALOG, VERSION, event, sha
        )).fetchone()[0]

        identities[event] = (loc_id, native)

        conn.execute("""
            INSERT INTO localization_links
            VALUES (?, ?, ?, ?)
            ON CONFLICT DO NOTHING
        """, (
            loc_id, full_run,
            full["payload_sha256"], index
        ))

        for rank, prefix in ((1, "host"), (2, "second")):

            fields = (
                loc_id,
                rank,
                row.get(prefix + "_id"),
                row.get(prefix + "_ra"),
                row.get(prefix + "_dec"),
                row.get(prefix + "_p_ox"),
                row.get(prefix + "_mag"),
                row.get(prefix + "_z_spec"),
                row.get(prefix + "_z_spec_source"),
                row.get(prefix + "_z_phot"),
                row.get(prefix + "_z_phot_l95"),
                row.get(prefix + "_z_phot_u95")
            )

            conn.execute("""
                INSERT INTO optical_host_candidates (
                    localization_id,
                    candidate_rank,
                    native_host_id,
                    ra_deg,
                    dec_deg,
                    association_probability,
                    r_magnitude,
                    spectroscopic_redshift,
                    spectroscopic_redshift_source,
                    photometric_redshift,
                    photometric_redshift_l95,
                    photometric_redshift_u95
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
            """, fields)

        value = row["prs_lum"]

        if value is not None:

            if isinstance(value, str):
                require(
                    value.startswith("<"),
                    "Unexpected luminosity qualifier"
                )
                kind = "upper_limit"
                luminosity = float(value[1:])
            else:
                require(
                    type(value) in (int, float),
                    "Unexpected luminosity type"
                )
                kind = "detection"
                luminosity = float(value)

            require(
                math.isfinite(luminosity)
                and luminosity >= 0,
                "Invalid luminosity"
            )

            name = row["tns_name"].replace(" ", "")

            frequency = (
                1400.0
                if name == "FRB20231128A"
                else 3000.0
            )

            conn.execute("""
                INSERT INTO persistent_radio_measurements (
                    localization_id,
                    luminosity_erg_s_hz,
                    measurement_kind,
                    frequency_mhz,
                    native_value,
                    provider_notes
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
            """, (
                loc_id, luminosity, kind,
                frequency, str(value),
                row["prs_notes"]
            ))

        matches = conn.execute("""
            SELECT record_id
            FROM source_records
            WHERE source_id = ?
              AND catalog_id = 'catalog2'
              AND native_event_id = ?
        """, (SOURCE, event)).fetchall()

        for (record_id,) in matches:

            conn.execute("""
                INSERT INTO cross_catalog_links (
                    localization_id,
                    record_id,
                    match_method,
                    verification_status
                ) VALUES (?, ?, ?, ?)
                ON CONFLICT DO NOTHING
            """, (
                loc_id, record_id,
                "exact_chime_event_id",
                "identifier_match"
            ))

    # Preserve the earlier sample's independent provenance.
    for index, row in enumerate(sample["rows"]):

        loc_id, native = identities[row["event_id"]]

        require(
            adapter.canonical(row) == native,
            "Sample compatibility failure"
        )

        conn.execute("""
            INSERT INTO localization_links
            VALUES (?, ?, ?, ?)
            ON CONFLICT DO NOTHING
        """, (
            loc_id, sample_run,
            provenance[1]["sha256"], index
        ))

    return inserted, reused

def verify(conn):

    expected = {
        "observations": 5045,
        "radio_localizations": 83,
        "optical_host_candidates": 166,
        "persistent_radio_measurements": 17,
        "localization_links": 86
    }

    for table, target in expected.items():

        actual = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        require(
            actual == target,
            f"{table}: expected {target}, got {actual}"
        )

        print(f"[PASS] {table}: {actual}")

    overlap, links = conn.execute("""
        SELECT COUNT(DISTINCT localization_id),
               COUNT(*)
        FROM cross_catalog_links
    """).fetchone()

    require(overlap == 23, "Unexpected event overlap")

    print("[PASS] Overlapping events:", overlap)
    print("Cross-catalog sub-burst links:", links)

    kinds = dict(conn.execute("""
        SELECT measurement_kind, COUNT(*)
        FROM persistent_radio_measurements
        GROUP BY measurement_kind
    """).fetchall())

    require(
        kinds == {"detection": 2, "upper_limit": 15},
        "Luminosity classification mismatch"
    )

    print("[PASS] Luminosity representation:", kinds)

    payloads = {}
    verified = 0

    for native, row_sha, relative, sha, index in conn.execute("""
        SELECT r.native_json,
               r.row_sha256,
               p.relative_path,
               p.sha256,
               l.row_index
        FROM radio_localizations r
        JOIN localization_links l
          ON l.localization_id = r.localization_id
        JOIN raw_payloads p
          ON p.sha256 = l.sha256
    """):

        if sha not in payloads:
            payloads[sha] = json.loads(
                verify_payload(relative, sha)
            )

        require(
            digest(native.encode()) == row_sha,
            "Row checksum mismatch"
        )

        require(
            adapter.canonical(
                payloads[sha]["rows"][index]
            ) == native,
            "Scientific provenance mismatch"
        )

        verified += 1

    require(verified == 86, "Incomplete verification")

    print("[PASS] Verified localization links:", verified)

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

    print("[PASS] Database and foreign key integrity")

def simulate():

    before = file_digest(DB)

    with tempfile.TemporaryDirectory(
        prefix="outrigger-ingest-test-"
    ) as directory:

        target = Path(directory) / "radio-test.sqlite3"

        source = sqlite3.connect(
            DB.as_uri() + "?mode=ro", uri=True
        )

        conn = sqlite3.connect(target)

        source.backup(conn)
        source.close()

        conn.execute("PRAGMA foreign_keys = ON")

        schema = (
            ROOT / "database/schema-v2.sql"
        ).read_text()

        require(
            conn.execute(
                "PRAGMA user_version"
            ).fetchone() == (1,),
            "Unexpected schema version"
        )

        conn.executescript(
            "BEGIN IMMEDIATE;\n"
            + schema
            + "\nCOMMIT;"
        )

        print("=== FIRST INGESTION ===")

        with conn:
            result = ingest(conn)
            require(
                result == (83, 0),
                f"Unexpected ingestion result: {result}"
            )
            verify(conn)

        print("Inserted/reused:", result)

        initial_hash = file_digest(target)

        print("\n=== COMPLETE REPLAY ===")

        with conn:
            result = ingest(conn)
            require(
                result == (0, 83),
                f"Unexpected replay result: {result}"
            )
            verify(conn)

        print("Inserted/reused:", result)

        conn.close()

        require(
            file_digest(target) == initial_hash,
            "Temporary database changed during replay"
        )

        print("[PASS] Byte-for-byte replay integrity")

    require(
        file_digest(DB) == before,
        "Canonical database changed"
    )

    print("[PASS] Canonical database unchanged")
    print("[PASS] RAD-P13-004")
    print("Network requests: 0")

if __name__ == "__main__":

    with (ROOT / "state/acquisition.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        simulate()
