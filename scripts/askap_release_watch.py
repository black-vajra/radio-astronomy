#!/usr/bin/env python3
"""Acquire explicitly approved, released ASKAP component catalogues."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import keyring
import requests

from astropy.io.votable import parse_single_table
from astropy.table import Table
from astroquery.casda import Casda
from keyring.backend import KeyringBackend

VERSION = "0.1.0"
TAP = "https://casda.csiro.au/casda_vo_tools/tap/sync"
DATALINK = "https://data.csiro.au/casda_vo_proxy/vo/datalink/links"
MAX_BYTES = 32 * 1024 * 1024


def read_bounded(url, limit, **kwargs):
    if urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")

    data = bytearray()

    with requests.get(
        url, stream=True, timeout=(15, 60), **kwargs
    ) as response:
        response.raise_for_status()

        if urlsplit(response.url).scheme != "https":
            raise ValueError("Unsafe retrieval protocol")

        for chunk in response.iter_content(65536):
            data.extend(chunk)

            if len(data) > limit:
                raise ValueError("Response size cap exceeded")

    return bytes(data)


def metadata(product, target):
    dataset = product["dataset"]
    observation = product["observation"]

    if not re.fullmatch(r"catalogue-\d+", dataset):
        raise ValueError("Invalid dataset identity")

    if not re.fullmatch(r"ASKAP-\d+", observation):
        raise ValueError("Invalid observation identity")

    ra = float(target["ra_deg"])
    dec = float(target["dec_deg"])

    if not (0 <= ra < 360 and -90 <= dec <= 90):
        raise ValueError("Invalid target coordinates")

    query = f"""
    SELECT TOP 2
        obs_id, obs_publisher_did, filename,
        dataproduct_subtype, access_estsize,
        quality_level, obs_release_date, access_url
    FROM ivoa.obscore
    WHERE obs_publisher_did = '{dataset}'
    AND obs_id = '{observation}'
    AND dataproduct_subtype = 'catalogue.continuum.component'
    AND 1 = CONTAINS(POINT('ICRS',{ra},{dec}),s_region)
    """

    raw = read_bounded(
        TAP, 512 * 1024,
        params={
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "csv",
            "QUERY": query,
        }
    )

    reader = csv.DictReader(io.StringIO(raw.decode()))
    required = {
        "obs_id", "obs_publisher_did", "filename",
        "dataproduct_subtype", "access_estsize",
        "quality_level", "obs_release_date", "access_url"
    }

    if not required.issubset(reader.fieldnames or []):
        raise ValueError("Invalid metadata response schema")

    rows = list(reader)

    if len(rows) > 1:
        raise ValueError("Ambiguous dataset metadata")

    return raw, rows[0] if rows else None


def authenticate(credential):
    result = subprocess.run(
        [
            "systemd-creds", "decrypt",
            "--user", "--name=casda-opal",
            str(credential), "-"
        ],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=15,
        check=True,
    )

    secrets = json.loads(result.stdout)

    class MemoryKeyring(KeyringBackend):
        priority = 1

        def get_password(self, service, username):
            if (
                service == "astroquery:casda.csiro.au"
                and username == secrets["username"]
            ):
                return secrets["password"]
            return None

        def set_password(self, *args):
            raise RuntimeError("Persistent storage disabled")

        def delete_password(self, *args):
            raise RuntimeError("Persistent storage disabled")

    keyring.set_keyring(MemoryKeyring())

    casda = Casda()
    casda.login(
        username=secrets["username"],
        store_password=False
    )

    if not casda.authenticated():
        raise RuntimeError("CASDA authentication unsuccessful")

    return casda


def existing_catalogue(root, dataset, observation):
    for manifest in sorted(
        (root / dataset).glob("*/manifest.json"),
        reverse=True,
    ):
        if manifest.parent.name.startswith(".pending-"):
            continue

        data = json.loads(manifest.read_text())
        raw = (manifest.parent / "catalogue.xml").read_bytes()

        if (
            data["dataset"] != dataset
            or data["observation"] != observation
            or not data["provider_checksum_verified"]
            or hashlib.sha256(raw).hexdigest() != data["sha256"]
        ):
            raise ValueError("Existing catalogue integrity failure")

        return manifest.parent

    return None


def acquire(casda, row, root, generation):
    dataset = row["obs_publisher_did"]
    url = DATALINK + "?ID=" + dataset

    if row["access_url"] != url:
        raise ValueError("Unexpected DataLink endpoint")

    estimated_bytes = int(row["access_estsize"]) * 1024

    if not 0 < estimated_bytes <= MAX_BYTES:
        raise ValueError("Estimated catalogue size exceeds cap")

    urls = casda.stage_data(Table({"access_url": [url]}))

    if len(urls) != 2:
        raise ValueError("Unexpected retrieval link count")

    parent = root / dataset
    pending = parent / (".pending-" + generation)
    pending.mkdir(parents=True, exist_ok=False)

    payloads = []
    remaining = MAX_BYTES

    for i, link in enumerate(urls, 1):
        raw = read_bounded(link, remaining)
        remaining -= len(raw)
        path = pending / f"artifact-{i}"
        path.write_bytes(raw)
        payloads.append((path, raw))

    payloads.sort(key=lambda item: len(item[1]), reverse=True)

    catalogue, raw = payloads[0]
    checksum_path, checksum = payloads[1]

    md5 = hashlib.md5(raw).hexdigest()

    if checksum.decode().strip().lower() != md5:
        raise ValueError("Provider MD5 verification failed")

    sources = parse_single_table(str(catalogue)).to_table()

    required = {
        "col_component_id",
        "col_ra_deg_cont",
        "col_dec_deg_cont",
        "col_flux_peak",
        "col_rms_image"
    }

    if not required.issubset(sources.colnames):
        raise ValueError("Unexpected scientific catalogue schema")

    catalogue.rename(pending / "catalogue.xml")
    checksum_path.rename(pending / "provider-checksum.txt")

    manifest = {
        "schema": "radio-askap-catalogue/1",
        "dataset": dataset,
        "observation": row["obs_id"],
        "metadata": row,
        "quality_level": row["quality_level"],
        "released_utc": row["obs_release_date"],
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "provider_md5": md5,
        "provider_checksum_verified": True,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "records": len(sources),
    }

    (pending / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )

    destination = parent / generation
    pending.rename(destination)

    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--credential", type=Path, required=True)
    args = parser.parse_args()

    os.umask(0o077)

    config_raw = args.config.read_bytes()
    config = json.loads(config_raw)

    if config["schema"] != "radio-askap-release-watch/1":
        raise ValueError("Invalid watchlist schema")

    if not 1 <= len(config["products"]) <= 2:
        raise ValueError("Watchlist exceeds initial acquisition policy")

    generation = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    work = args.root / "askap-release-watch"
    pending = work / (".pending-" + generation)
    pending.mkdir(parents=True, exist_ok=False)

    results = []
    casda = None

    for product in config["products"]:
        dataset = product["dataset"]
        result = dict(product)

        try:
            raw, row = metadata(product, config["target"])

            (pending / (dataset + ".csv")).write_bytes(raw)

            result["metadata_sha256"] = hashlib.sha256(raw).hexdigest()

            if row is None:
                result["status"] = "METADATA_UNAVAILABLE"

            elif not row["obs_release_date"]:
                result["status"] = "PENDING_RELEASE"

            elif row["quality_level"] != "GOOD":
                result["status"] = "QUALITY_REVIEW_REQUIRED"

            else:
                released = datetime.fromisoformat(
                    row["obs_release_date"].replace("Z", "+00:00")
                )

                if released > datetime.now(timezone.utc):
                    raise ValueError("Release date is in the future")

                found = existing_catalogue(
                    args.root / "catalogues",
                    dataset,
                    product["observation"]
                )

                if found:
                    result["status"] = "ALREADY_VERIFIED"
                    result["evidence"] = str(found)

                else:
                    if casda is None:
                        casda = authenticate(args.credential)

                    path = acquire(
                        casda, row,
                        args.root / "catalogues",
                        generation
                    )

                    result["status"] = "ACQUIRED_VERIFIED"
                    result["evidence"] = str(path)

        except Exception as exc:
            result["status"] = "FAILED"
            result["error_type"] = type(exc).__name__

        results.append(result)
        print(dataset, result["status"], flush=True)

    manifest = {
        "schema": "radio-askap-release-review/1",
        "version": VERSION,
        "generation": generation,
        "target": config["target"],
        "config_sha256": hashlib.sha256(config_raw).hexdigest(),
        "results": results,
    }

    (pending / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )

    destination = work / generation
    pending.rename(destination)

    print("Evidence:", destination)

    if any(r["status"] == "FAILED" for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
