import hashlib
import json
import math
import sqlite3
import subprocess
from pathlib import Path

root = Path.home() / "radio-dev-orville"
evidence = root / "validation/20261223T164552Z"
database = root / "database/orville.sqlite3"

source = root / "pilot/61396_000000_25.983MHz_32.108MHz.oims"
manifest = json.loads(
    source.with_name(source.name + ".manifest.json").read_text()
)

summary = json.loads(
    (evidence / "summary.json").read_text()
)

metadata = evidence / "integration-metadata.json"
records = json.loads(metadata.read_text())

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)

source_sha = sha(source)
decode_sha = sha(metadata)

assert source_sha == manifest["sha256"]
assert source_sha == summary["source_sha256"]
assert summary["decoder_validation"] == "PASS"
assert source.stat().st_size == manifest["bytes"]
assert len(records) == summary["integrations"]

revision = subprocess.check_output([
    "git", "-C",
    str(root / "upstream/orville_wideband_imager"),
    "rev-parse", "HEAD"
], text=True).strip()

con = sqlite3.connect(database)
con.execute("PRAGMA foreign_keys=ON")

version = con.execute("PRAGMA user_version").fetchone()[0]
assert version in (0, 1)

if version == 0:
    assert not con.execute("""
        SELECT name FROM sqlite_master WHERE type='table'
    """).fetchall()

con.executescript("""
BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS files (
    sha256 TEXT PRIMARY KEY CHECK(length(sha256)=64),
    station TEXT NOT NULL,
    source_url TEXT NOT NULL,
    local_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
    acquired_utc TEXT NOT NULL,
    manifest_json TEXT NOT NULL CHECK(json_valid(manifest_json))
) STRICT;

CREATE TABLE IF NOT EXISTS decodes (
    metadata_sha256 TEXT PRIMARY KEY,
    file_sha256 TEXT NOT NULL REFERENCES files(sha256),
    reader_revision TEXT NOT NULL,
    calibration_status TEXT NOT NULL,
    integration_count INTEGER NOT NULL,
    summary_json TEXT NOT NULL CHECK(json_valid(summary_json))
) STRICT;

CREATE TABLE IF NOT EXISTS integrations (
    decode_sha256 TEXT NOT NULL REFERENCES decodes(metadata_sha256),
    integration_index INTEGER NOT NULL,
    mjd_utc REAL NOT NULL,
    utc TEXT NOT NULL,
    duration_seconds REAL NOT NULL CHECK(duration_seconds > 0),
    station TEXT NOT NULL,
    start_freq_hz REAL NOT NULL,
    stop_freq_hz REAL NOT NULL,
    bandwidth_hz REAL NOT NULL,
    center_ra_deg REAL NOT NULL,
    center_dec_deg REAL NOT NULL,
    center_az_deg REAL,
    center_alt_deg REAL,
    pixel_size_deg REAL,
    nchan INTEGER NOT NULL,
    npol INTEGER NOT NULL,
    valid_fraction REAL NOT NULL
        CHECK(valid_fraction BETWEEN 0 AND 1),
    native_json TEXT NOT NULL CHECK(json_valid(native_json)),
    PRIMARY KEY(decode_sha256, integration_index)
) STRICT;

CREATE TABLE IF NOT EXISTS quality_entries (
    decode_sha256 TEXT NOT NULL,
    integration_index INTEGER NOT NULL,
    entry_index INTEGER NOT NULL,
    quality_score REAL,
    final_label TEXT,
    mapping_status TEXT NOT NULL,
    native_json TEXT NOT NULL CHECK(json_valid(native_json)),
    PRIMARY KEY(
        decode_sha256, integration_index, entry_index
    ),
    FOREIGN KEY(decode_sha256, integration_index)
        REFERENCES integrations(decode_sha256, integration_index)
) STRICT;

CREATE INDEX IF NOT EXISTS integration_time_idx
    ON integrations(mjd_utc);

CREATE INDEX IF NOT EXISTS integration_station_time_idx
    ON integrations(station, mjd_utc);

CREATE INDEX IF NOT EXISTS quality_label_idx
    ON quality_entries(final_label);

PRAGMA user_version=1;
""")

def insert_verified(table, values, key_count):
    cols = [
        row[1] for row in con.execute(
            f"PRAGMA table_info({table})"
        )
    ]

    where = " AND ".join(
        f"{col}=?" for col in cols[:key_count]
    )

    existing = con.execute(
        f"SELECT * FROM {table} WHERE {where}",
        values[:key_count]
    ).fetchone()

    if existing is None:
        placeholders = ",".join("?" for _ in values)
        con.execute(
            f"INSERT INTO {table} VALUES ({placeholders})",
            values
        )
    else:
        assert existing == values, (
            f"Conflicting existing evidence in {table}"
        )

quality_count = 0

try:
    insert_verified("files", (
        source_sha,
        manifest["station"],
        manifest["source_url"],
        str(source.relative_to(root)),
        source.stat().st_size,
        manifest["acquired_utc"],
        encode(manifest)
    ), 1)

    insert_verified("decodes", (
        decode_sha,
        source_sha,
        revision,
        summary["calibration_status"],
        len(records),
        encode(summary)
    ), 1)

    previous = -math.inf

    for i, r in enumerate(records):
        h = r["native_header"]
        mjd = r["mjd_utc"]

        assert r["integration"] == i
        assert math.isfinite(mjd) and mjd > previous
        assert r["shape"][1] == 4

        previous = mjd

        insert_verified("integrations", (
            decode_sha,
            i,
            mjd,
            r["utc"],
            r["duration_seconds"],
            h["station"],
            h["start_freq"],
            h["stop_freq"],
            h["bandwidth"],
            h["center_ra"],
            h["center_dec"],
            h["center_az"],
            h["center_alt"],
            h["pixel_size"],
            r["shape"][0],
            r["shape"][1],
            r["valid_fraction"],
            encode(h)
        ), 2)

        for j, q in enumerate(
            h.get("extended_attributes") or []
        ):
            insert_verified("quality_entries", (
                decode_sha,
                i,
                j,
                q.get("quality_score"),
                q.get("final_label"),
                "UNVERIFIED_FREQUENCY_MAPPING",
                encode(q)
            ), 3)

            quality_count += 1

    assert not con.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    assert con.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0] == "ok"

    assert con.execute("""
        SELECT count(*) FROM integrations
        WHERE decode_sha256=?
    """, (decode_sha,)).fetchone()[0] == len(records)

    assert con.execute("""
        SELECT count(*) FROM quality_entries
        WHERE decode_sha256=?
    """, (decode_sha,)).fetchone()[0] == quality_count

    con.commit()

except Exception:
    con.rollback()
    raise

print("=== ORVILLE DATABASE INVENTORY ===")

for table in (
    "files", "decodes", "integrations", "quality_entries"
):
    count = con.execute(
        f"SELECT count(*) FROM {table}"
    ).fetchone()[0]

    print(table, count)

print("\n=== NATIVE QUALITY CLASSIFICATIONS ===")

for label, count in con.execute("""
    SELECT final_label, count(*)
    FROM quality_entries
    GROUP BY final_label
    ORDER BY count(*) DESC
"""):
    print(label, count)

print("\nDatabase:", database)
print("Original evidence SHA256:", source_sha)
print("Decoded metadata SHA256:", decode_sha)
print("Reader revision:", revision)
print("Database integrity: PASS")
print("Foreign key integrity: PASS")

con.close()
