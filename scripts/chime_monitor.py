#!/usr/bin/env python3

import json
import ssl
import os
import fcntl
import sqlite3
import hashlib
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from urllib.request import (
    Request, build_opener, HTTPSHandler, HTTPRedirectHandler
)
from urllib.error import HTTPError

import chime_acquire as adapter

from dataclasses import asdict

from chime_metadata import (
    decode_inventory,
    validate_inventory,
    compare_inventories,
    VERSION as METADATA_VERSION,
)

from chime_history import select_baseline

ROOT = adapter.ROOT
DB = adapter.DB

VERSION = "0.2.0"
URL = "https://chime-frb.ca/api/v1/catalogs"
LIMIT = 1048576

class RejectRedirect(HTTPRedirectHandler):

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(
            req.full_url, code,
            "HTTP redirect rejected", headers, fp
        )


def urlopen(request, context, timeout):
    opener = build_opener(
        HTTPSHandler(context=context),
        RejectRedirect()
    )
    return opener.open(request, timeout=timeout)


def utc():
    return datetime.now(timezone.utc).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def save(path, data, mode=0o600):

    fd, temporary = tempfile.mkstemp(
        prefix=".monitor-",
        dir=path.parent
    )

    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())

        os.link(temporary, path)

        dfd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)

    finally:
        os.unlink(temporary)

def main():

    try:
        adapter.storage_check()
    except Exception as exc:
        print("[FAIL] Storage prerequisite:", exc, flush=True)
        raise SystemExit(1) from exc

    started = utc()

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    try:
        before = digest(DB.read_bytes())
    except Exception as exc:
        print("[FAIL] Database prerequisite:", exc, flush=True)
        raise SystemExit(1) from exc

    report = {
        "monitor_version": VERSION,
        "started_utc": started,
        "request_url": URL,
        "database_sha256": before,
        "status": "FAIL",
        "http_status": None,
        "transport_status": "FAIL",
        "metadata_status": "UNKNOWN",
        "revision_status": "UNKNOWN",
        "metadata_validator_version": METADATA_VERSION,
    }

    print("RAD-P10-001 — CHIME CATALOG MONITOR")
    print("Started:", started)
    print("Endpoint:", URL)

    try:

        request = Request(
            URL,
            headers={
                "User-Agent":
                    "RadioAstronomyDataAnalysis/0.1",
                "Accept": "application/json",
                "Accept-Encoding": "identity"
            }
        )

        with urlopen(
            request,
            context=ssl.create_default_context(),
            timeout=30
        ) as response:

            report["http_status"] = response.status
            report["final_url"] = response.url
            report["headers"] = dict(
                response.headers.items()
            )

            if response.status != 200:
                raise RuntimeError("Unexpected HTTP status")

            if response.url != URL:
                raise RuntimeError("Unexpected redirect")

            payload = response.read(LIMIT + 1)

        report["retrieved_utc"] = utc()

        if len(payload) > LIMIT:
            raise RuntimeError("Response exceeds limit")

        report["transport_status"] = "PASS"

        sha = digest(payload)

        path = (
            ROOT / "raw/chime-inventory"
            / f"{sha}.json"
        )

        if path.is_symlink():
            raise RuntimeError("Unexpected inventory payload symlink")

        if path.exists():

            if digest(path.read_bytes()) != sha:
                raise RuntimeError(
                    "Existing inventory checksum mismatch"
                )

            print("[REUSED] Existing inventory payload")

        else:
            save(path, payload, 0o400)
            print("[SAVED] New inventory payload")

        report["payload_sha256"] = sha
        report["payload_bytes"] = len(payload)
        report["payload_path"] = str(
            path.relative_to(ROOT)
        )

        try:
            data = decode_inventory(payload)

        except (ValueError, UnicodeError) as exc:
            report["metadata_status"] = "INVALID"
            raise RuntimeError(
                f"Invalid provider JSON: {exc}"
            ) from exc

        validation = validate_inventory(data)

        report["metadata_status"] = validation.status
        report["metadata_validation"] = asdict(validation)

        if validation.complete:

            baseline, rejected = select_baseline(
                ROOT,
                before=datetime.fromisoformat(started)
            )

            report["baseline_rejected_count"] = len(rejected)
            report["baseline_rejections"] = list(rejected[:20])

            if baseline is not None:

                report["comparison_baseline"] = {
                    "report_path": str(
                        baseline.report_path.relative_to(ROOT)
                    ),
                    "payload_sha256": baseline.payload_sha256,
                    "completed_utc": baseline.completed_utc,
                }

            revision = compare_inventories(
                data,
                baseline.inventory if baseline else None
            )

            report["revision_status"] = revision.status
            report["revision_comparison"] = asdict(revision)

        else:
            report["revision_status"] = "UNKNOWN"

        print("\n=== REMOTE CATALOG INVENTORY ===")
        print("Root type:", type(data).__name__)

        if isinstance(data, dict):
            print("Root keys:", list(data))

        print(json.dumps(data, indent=2, allow_nan=False))

        report["inventory"] = data

        conn = sqlite3.connect(
            DB.as_uri() + "?mode=ro",
            uri=True
        )

        try:
            archived = conn.execute("""
                SELECT source_id, catalog_id,
                       version, published_at,
                       expected_rows
                FROM catalog_releases
                ORDER BY source_id, catalog_id, version
            """).fetchall()

        finally:
            conn.close()

        report["local_catalogs"] = [
            {
                "source_id": row[0],
                "catalog_id": row[1],
                "version": row[2],
                "published_at": row[3],
                "expected_rows": row[4]
            }
            for row in archived
        ]

        print("\n=== LOCAL CATALOG INVENTORY ===")

        for row in report["local_catalogs"]:
            print(json.dumps(row))

        report["status"] = {
            "COMPLETE": "PASS",
            "DEGRADED": "DEGRADED",
            "INVALID": "FAIL",
        }[report["metadata_status"]]

    except Exception as exc:

        if isinstance(exc, HTTPError):
            report["http_status"] = exc.code
            report["retry_after"] = (
                exc.headers.get("Retry-After")
                if exc.headers is not None else None
            )
            exc.close()

        report["error"] = str(exc)

        print("[FAIL]", exc)

    report["completed_utc"] = utc()

    try:
        report["canonical_database_unchanged"] = (
            digest(DB.read_bytes()) == before
        )
    except Exception as exc:
        report["canonical_database_unchanged"] = None
        report["database_verification_error"] = str(exc)
        print("[FAIL] Final database verification:", exc)

    if report["canonical_database_unchanged"] is not True:
        report["status"] = "FAIL"

    path = (
        ROOT / "reports"
        / f"chime-monitor-{stamp}.json"
    )

    save(
        path,
        (
            json.dumps(
                report,
                indent=2,
                allow_nan=False
            ) + "\n"
        ).encode()
    )

    print("\n=== MONITOR RESULT ===")
    print("Status:", report["status"])
    print("HTTP status:", report["http_status"])
    print("Transport status:", report["transport_status"])
    print("Metadata status:", report["metadata_status"])
    print("Revision status:", report["revision_status"])

    validation = report.get("metadata_validation", {})

    for warning in validation.get("warnings", []):
        print("[WARNING]", warning)

    for error in validation.get("errors", []):
        print("[ERROR]", error)

    comparison = report.get("revision_comparison", {})

    for detail in comparison.get("details", []):
        print("[REVISION]", detail)
    print("Payload bytes:", report.get("payload_bytes"))
    print("Payload SHA-256:", report.get("payload_sha256"))
    print("Report:", path)
    print("Database unchanged:",
          report["canonical_database_unchanged"])

    print("Automatic catalog acquisition: disabled")

    if report["status"] == "DEGRADED":
        print("[DEGRADED] Provider metadata incomplete")
        raise SystemExit(2)

    if report["status"] != "PASS":
        raise SystemExit(1)

    print("[PASS] RAD-P10-001")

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

        main()


if __name__ == "__main__":
    run_locked()
