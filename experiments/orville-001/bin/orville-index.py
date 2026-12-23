import hashlib
import re
import sqlite3
import time

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from urllib.parse import urlsplit
from html.parser import HTMLParser

ROOT = Path.home() / "radio-dev-orville"
DB = ROOT / "database/archive-index.sqlite3"

BASE = "https://lda10g.alliance.unm.edu"

STATIONS = {
    "LWA-SV": "Orville",
    "LWA-NA": "Orville-NA",
    "LWA1": "Orville1"
}

EPOCH = datetime(1858, 11, 17, tzinfo=timezone.utc)

PATTERN = re.compile(
    r"(\d{5})_(\d{2})(\d{2})(\d{2})_"
    r"(\d+(?:\.\d+)?)MHz_(\d+(?:\.\d+)?)MHz\.oims"
)

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.endswith(".oims"):
                self.files.add(href)

def now():
    return datetime.now(timezone.utc).isoformat()

con = sqlite3.connect(DB, timeout=30)

con.execute("PRAGMA foreign_keys=ON")

con.executescript("""
CREATE TABLE IF NOT EXISTS scans (
    scan_id INTEGER PRIMARY KEY,
    station TEXT NOT NULL,
    mjd INTEGER NOT NULL,
    observation_date TEXT NOT NULL,
    checked_utc TEXT NOT NULL,
    source_url TEXT NOT NULL,
    status TEXT NOT NULL,
    http_status INTEGER,
    sha256 TEXT,
    raw_listing BLOB,
    error_message TEXT
) STRICT;

CREATE TABLE IF NOT EXISTS archive_files (
    scan_id INTEGER NOT NULL REFERENCES scans(scan_id),
    filename TEXT NOT NULL,
    nominal_start_utc TEXT NOT NULL,
    nominal_end_utc TEXT NOT NULL,
    low_freq_mhz REAL NOT NULL,
    high_freq_mhz REAL NOT NULL,
    source_url TEXT NOT NULL,
    PRIMARY KEY(scan_id, filename)
) STRICT;

CREATE INDEX IF NOT EXISTS scan_lookup_idx
    ON scans(station, mjd, scan_id);

CREATE INDEX IF NOT EXISTS archive_time_idx
    ON archive_files(nominal_start_utc);

CREATE VIEW IF NOT EXISTS latest_scans AS
    SELECT s.*
    FROM scans s
    JOIN (
        SELECT station, mjd, MAX(scan_id) AS scan_id
        FROM scans
        GROUP BY station, mjd
    ) latest USING(scan_id);

CREATE VIEW IF NOT EXISTS latest_archive_files AS
    SELECT s.station, s.mjd, s.checked_utc, f.*
    FROM archive_files f
    JOIN latest_scans s USING(scan_id)
    WHERE s.status = 'SUCCESS';
""")

today = datetime.now(timezone.utc).replace(
    hour=0, minute=0, second=0, microsecond=0
)

errors = 0

for offset in (2, 1, 0):

    day = today - timedelta(days=offset)
    mjd = (day - EPOCH).days

    for station, directory in STATIONS.items():

        url = f"{BASE}/{directory}/{mjd}/"

        status = "SUCCESS"
        code = None
        raw = None
        digest = None
        error = None
        entries = []

        try:
            request = Request(url, headers={
                "User-Agent": "Sable-Orville-Research/1.0"
            })

            with urlopen(request, timeout=30) as response:

                code = response.status

                assert urlsplit(response.geturl()).hostname == \
                    "lda10g.alliance.unm.edu"

                raw = response.read(2_000_001)

            if len(raw) > 2_000_000:
                raise ValueError("Directory listing exceeds limit")

            digest = hashlib.sha256(raw).hexdigest()

            parser = Links()
            parser.feed(raw.decode("utf-8"))

            for filename in sorted(parser.files):

                match = PATTERN.fullmatch(filename)

                if not match:
                    raise ValueError(
                        f"Unexpected filename: {filename}"
                    )

                fmjd, hour, minute, second, low, high = \
                    match.groups()

                assert int(fmjd) == mjd
                assert 0 < float(low) < float(high)

                start = day.replace(
                    hour=int(hour),
                    minute=int(minute),
                    second=int(second)
                )

                entries.append((
                    filename,
                    start.isoformat(),
                    (start + timedelta(hours=1)).isoformat(),
                    float(low),
                    float(high),
                    url + filename
                ))

            if not entries:
                status = "EMPTY_LISTING"

        except HTTPError as exc:
            code = exc.code
            status = (
                "ARCHIVE_NOT_AVAILABLE"
                if code == 404 else "ERROR"
            )
            error = str(exc)

        except Exception as exc:
            status = "ERROR"
            error = str(exc)

        if status == "ERROR":
            errors += 1

        with con:

            cursor = con.execute("""
                INSERT INTO scans (
                    station, mjd, observation_date,
                    checked_utc, source_url, status,
                    http_status, sha256, raw_listing,
                    error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                station, mjd, str(day.date()),
                now(), url, status, code,
                digest, raw, error
            ))

            if status == "SUCCESS":
                con.executemany("""
                    INSERT INTO archive_files
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, [
                    (cursor.lastrowid, *entry)
                    for entry in entries
                ])

        print(
            station, day.date(), status,
            len(entries) if status == "SUCCESS" else 0,
            "files",
            error or "",
            flush=True
        )

        time.sleep(1)

print("\n=== CURRENT ARCHIVE AVAILABILITY ===")

for row in con.execute("""
    SELECT station, mjd, COUNT(*)
    FROM latest_archive_files
    GROUP BY station, mjd
    ORDER BY mjd, station
"""):
    print(*row)

print("\n=== DATABASE VALIDATION ===")

assert con.execute(
    "PRAGMA integrity_check"
).fetchone()[0] == "ok"

assert not con.execute(
    "PRAGMA foreign_key_check"
).fetchall()

print("Archive index:", DB)
print("Database integrity: PASS")
print("Foreign key integrity: PASS")
print("Unexpected errors:", errors)

con.close()

if errors:
    raise SystemExit(2)

