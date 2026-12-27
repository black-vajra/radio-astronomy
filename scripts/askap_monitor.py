#!/usr/bin/env python3
"""Bounded ASKAP CASDA observation lifecycle acquisition."""

import argparse
import hashlib
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"

ENDPOINT = "https://casda.csiro.au/casda_vo_tools/tap/sync"

MAX_ROWS = 1000
MAX_BYTES = 8 * 1024 * 1024

QUERY = """
SELECT TOP 1001
    event_id, obs_id, sbid, event_type, event_date,
    obs_start, obs_end, obs_start_mjd, obs_end_mjd,
    project_code, project_name, telescope
FROM casda.observation_event
WHERE project_code = 'AS331'
ORDER BY event_date DESC
""".strip()


def acquire():
    parameters = urllib.parse.urlencode({
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "votable",
        "MAXREC": MAX_ROWS + 1,
        "QUERY": QUERY,
    })

    request = urllib.request.Request(
        ENDPOINT + "?" + parameters,
        headers={"User-Agent": "Rubin-Radio-Research/0.1.0"},
    )

    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read(MAX_BYTES + 1)

    if len(data) > MAX_BYTES:
        raise ValueError("Response exceeds safety limit")

    return data


def decode(data):
    root = ET.fromstring(data)

    statuses = [
        item.get("value", "").upper()
        for item in root.findall(".//{*}INFO")
        if item.get("name", "").upper() == "QUERY_STATUS"
    ]

    if not statuses or any(s != "OK" for s in statuses):
        raise ValueError(f"Unsuccessful TAP result: {statuses}")

    table = root.find(".//{*}TABLE")

    if table is None:
        raise ValueError("Response contains no table")

    fields = [
        item.get("name", "").lower()
        for item in table.findall("{*}FIELD")
    ]

    required = {
        "event_id", "obs_id", "sbid",
        "event_type", "event_date", "project_code",
    }

    if not required.issubset(fields):
        raise ValueError("Required metadata fields missing")

    tabledata = table.find(".//{*}TABLEDATA")

    if tabledata is None:
        raise ValueError("Unsupported VOTable serialization")

    rows = []

    for tr in tabledata.findall("{*}TR"):
        values = [
            td.text or ""
            for td in tr.findall("{*}TD")
        ]

        if len(values) != len(fields):
            raise ValueError("Invalid row length")

        row = dict(zip(fields, values))

        if row["project_code"] != "AS331":
            raise ValueError("Unexpected project")

        if not all(row[key] for key in required):
            raise ValueError("Missing event identity")

        rows.append(row)

    if len(rows) > MAX_ROWS:
        raise ValueError("Inventory cap reached")

    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    started = datetime.now(timezone.utc)
    raw = acquire()
    rows = decode(raw)

    generation = started.strftime("%Y%m%dT%H%M%S%fZ")
    final_destination = args.output / generation
    destination = args.output / ('.pending-' + generation)
    destination.mkdir(parents=True, exist_ok=False)

    latest = {}

    for row in sorted(
        rows,
        key=lambda r: r["event_date"],
        reverse=True,
    ):
        latest.setdefault(row["sbid"], row)

    (destination / "response.xml").write_bytes(raw)

    (destination / "events.json").write_text(
        json.dumps(rows, indent=2) + "\n"
    )

    manifest = {
        "schema": "radio-askap-inventory/1",
        "version": VERSION,
        "status": "PASS",
        "generation": generation,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": ENDPOINT,
        "query": QUERY,
        "project": "AS331",
        "response_sha256": hashlib.sha256(raw).hexdigest(),
        "response_bytes": len(raw),
        "event_count": len(rows),
        "distinct_observations": len(latest),
        "latest_events": list(latest.values()),
        "scope": "Events currently exposed by CASDA",
        "scientific_data_acquired": False,
    }

    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )

    destination.rename(final_destination)
    destination = final_destination

    print("Generation:", generation)
    print("Events:", len(rows))
    print("Distinct observations:", len(latest))
    print("Response SHA256:", manifest["response_sha256"])
    print("Evidence:", destination)

    for row in list(latest.values())[:10]:
        print(
            row["sbid"],
            row["event_type"],
            row["event_date"],
        )

    print("ASKAP METADATA ACQUISITION: PASS")


if __name__ == "__main__":
    main()
