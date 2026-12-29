import hashlib
import json
import sqlite3
import sys

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import astropy.units as u
from astropy.coordinates import SkyCoord, EarthLocation, AltAz
from astropy.time import Time
from astropy.utils import iers

iers.conf.auto_download = False

raw = sys.stdin.buffer.read()
request = json.loads(raw)

assert request["schema"] == "rubin-orville-referral/1"

db = Path.home() / \
    "radio-dev-orville/database/archive-index.sqlite3"

con = sqlite3.connect(
    db.resolve().as_uri() + "?mode=ro",
    uri=True
)

con.row_factory = sqlite3.Row
con.execute("PRAGMA query_only=ON")
con.execute("BEGIN")

stations = {
    "LWA-SV": (34.348358, -106.885783, 1477.8),
    "LWA-NA": (34.247, -107.64, 2133.6),
    "LWA1": (34.068894, -107.62835, 2133.6)
}

scans = {
    (r["station"], r["observation_date"]): dict(r)
    for r in con.execute("""
        SELECT scan_id, station, observation_date,
               checked_utc, status, sha256
        FROM latest_scans
    """)
}

files = {}

for r in con.execute("""
    SELECT station, scan_id, nominal_start_utc,
           nominal_end_utc, filename, source_url,
           low_freq_mhz, high_freq_mhz
    FROM latest_archive_files
"""):
    files.setdefault(
        (r["station"], r["scan_id"]), []
    ).append(dict(r))

results = []
acquisition = {}

for candidate in request["candidates"]:

    target = SkyCoord(
        candidate["ra_deg"] * u.deg,
        candidate["dec_deg"] * u.deg,
        frame="icrs"
    )

    epochs = candidate["observations"]

    if not epochs:
        continue

    utc_values = []

    for observation in epochs:
        value = observation["utc"]

        if value.endswith("Z"):
            utc_values.append(value[:-1])
        elif value.endswith("+00:00"):
            utc_values.append(value[:-6])
        else:
            raise ValueError(
                "Explicit UTC timestamp required: " + value
            )

    times = Time(
        utc_values,
        format="isot",
        scale="utc"
    )

    for station, (lat, lon, height) in stations.items():

        location = EarthLocation.from_geodetic(
            lon * u.deg, lat * u.deg, height * u.m
        )

        altitudes = target.transform_to(
            AltAz(
                obstime=times,
                location=location,
                pressure=0 * u.hPa
            )
        ).alt.deg

        for obs, altitude in zip(epochs, altitudes):

            epoch = datetime.fromisoformat(
                obs["utc"].replace("Z", "+00:00")
            )

            scan = scans.get((station, str(epoch.date())))
            matches = []

            if altitude < 20:
                status = "OUTSIDE_SCREENING_ELEVATION"

            elif scan is None:
                status = "NOT_INDEXED"

            elif scan["status"] != "SUCCESS":
                status = scan["status"]

            else:
                for f in files.get(
                    (station, scan["scan_id"]), []
                ):
                    start = datetime.fromisoformat(
                        f["nominal_start_utc"]
                    )
                    end = datetime.fromisoformat(
                        f["nominal_end_utc"]
                    )

                    if start <= epoch < end:
                        matches.append(f)

                        acquisition[f["source_url"]] = f

                status = (
                    "POTENTIAL_COVERAGE"
                    if matches else "NO_LISTED_FILE"
                )

            results.append({
                "object_id": candidate["object_id"],
                "optical_source_id": obs["source_id"],
                "optical_utc": obs["utc"],
                "optical_band": obs["band"],
                "station": station,
                "elevation_deg": round(float(altitude), 4),
                "status": status,
                "archive_scan": scan,
                "matching_files": matches
            })

con.close()

report = {
    "schema": "rubin-orville-correlation/1",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "referral_sha256": hashlib.sha256(raw).hexdigest(),
    "publication_generation": request["publication_generation"],
    "geometry_threshold_deg": 20,
    "candidate_count": len(request["candidates"]),
    "status_counts": dict(Counter(
        r["status"] for r in results
    )),
    "unique_acquisition_files": list(acquisition.values()),
    "comparisons": results,
    "scientific_status": "METADATA_SCREENING_ONLY"
}

print(json.dumps(report, indent=2, allow_nan=False))
