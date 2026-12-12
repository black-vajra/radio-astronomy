"""Offline integration tests for CHIME monitor execution."""

import copy
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest

from contextlib import redirect_stdout, closing
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from test_chime_metadata import (
    FIXTURES,
    COMPLETE_SHA,
    DEGRADED_SHA,
)

import sys
from types import ModuleType

adapter_stub = ModuleType("chime_acquire")

adapter_stub.ROOT = Path("/nonexistent-test-root")
adapter_stub.DB = (
    adapter_stub.ROOT / "database/radio.sqlite3"
)

def unexpected_storage_check():
    raise RuntimeError("Unmocked storage check")

adapter_stub.storage_check = unexpected_storage_check

with patch.dict(
    sys.modules,
    {"chime_acquire": adapter_stub}
):
    import chime_monitor as monitor



class MockResponse:

    status = 200
    url = monitor.URL

    def __init__(self, payload):

        self.payload = payload

        self.headers = {
            "Content-Type": "application/json"
        }

    def read(self, limit):
        return self.payload[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class MonitorTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.raw = self.root / "raw/chime-inventory"
        self.reports = self.root / "reports"

        self.raw.mkdir(parents=True)
        self.reports.mkdir()

        (self.root / "state").mkdir()
        (self.root / "database").mkdir()

        self.db = (
            self.root / "database/radio.sqlite3"
        )

        with closing(sqlite3.connect(self.db)) as conn, conn:

            conn.execute("""
                CREATE TABLE catalog_releases (
                    source_id TEXT,
                    catalog_id TEXT,
                    version TEXT,
                    published_at TEXT,
                    expected_rows INTEGER
                )
            """)

            conn.execute("""
                INSERT INTO catalog_releases
                VALUES (
                    'chime-frb',
                    'catalog2',
                    '20251231',
                    '2026-01-14',
                    5045
                )
            """)

        self.original_db = self.db.read_bytes()

        self.complete = (
            FIXTURES / f"{COMPLETE_SHA}.json"
        ).read_bytes()

        self.degraded = (
            FIXTURES / f"{DEGRADED_SHA}.json"
        ).read_bytes()

        self.assertEqual(
            hashlib.sha256(self.complete).hexdigest(),
            COMPLETE_SHA
        )

        self.assertEqual(
            hashlib.sha256(self.degraded).hexdigest(),
            DEGRADED_SHA
        )

    def execute(self, payload=None, exception=None):

        existing = set(self.reports.iterdir())

        with (
            patch.object(monitor, "ROOT", self.root),
            patch.object(monitor, "DB", self.db),
            patch.object(
                monitor.adapter, "storage_check"
            ),
            patch.object(
                monitor, "urlopen"
            ) as network,
            redirect_stdout(io.StringIO())
        ):

            if exception is not None:
                network.side_effect = exception
            else:
                network.return_value = MockResponse(
                    payload
                )

            exit_code = 0

            try:
                monitor.main()

            except SystemExit as exc:
                exit_code = exc.code

            network.assert_called_once()

        created = set(
            self.reports.iterdir()
        ) - existing

        self.assertEqual(len(created), 1)

        report = json.loads(
            created.pop().read_text()
        )

        self.assertEqual(
            self.db.read_bytes(),
            self.original_db
        )

        self.assertTrue(
            report["canonical_database_unchanged"]
        )

        return exit_code, report

    def test_01_complete_first_inventory(self):

        code, report = self.execute(
            self.complete
        )

        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(
            report["transport_status"], "PASS"
        )
        self.assertEqual(
            report["metadata_status"], "COMPLETE"
        )
        self.assertEqual(
            report["revision_status"],
            "BASELINE_REQUIRED"
        )

    def test_02_complete_unchanged_inventory(self):

        self.execute(self.complete)

        code, report = self.execute(
            self.complete
        )

        self.assertEqual(code, 0)
        self.assertEqual(
            report["revision_status"], "UNCHANGED"
        )

        self.assertEqual(
            report["comparison_baseline"][
                "payload_sha256"
            ],
            COMPLETE_SHA
        )

    def test_03_degraded_inventory(self):

        code, report = self.execute(
            self.degraded
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            report["status"], "DEGRADED"
        )
        self.assertEqual(
            report["transport_status"], "PASS"
        )
        self.assertEqual(
            report["metadata_status"], "DEGRADED"
        )
        self.assertEqual(
            report["revision_status"], "UNKNOWN"
        )

        self.assertEqual(
            len(report["metadata_validation"]["warnings"]),
            5
        )

    def test_04_recovery_after_degradation(self):

        self.execute(self.complete)
        self.execute(self.degraded)

        code, report = self.execute(
            self.complete
        )

        self.assertEqual(code, 0)

        self.assertEqual(
            report["revision_status"], "UNCHANGED"
        )

        self.assertEqual(
            report["comparison_baseline"][
                "payload_sha256"
            ],
            COMPLETE_SHA
        )

        self.assertGreaterEqual(
            report["baseline_rejected_count"], 1
        )

    def test_05_changed_catalogue_revision(self):

        self.execute(self.complete)

        data = json.loads(self.complete)

        catalog = data["catalogs"][0]

        catalog["latest_version"] = "future-v2"

        catalog["versions"].append({
            "version": "future-v2",
            "published_at": None
        })

        code, report = self.execute(
            json.dumps(data).encode()
        )

        self.assertEqual(code, 0)

        self.assertEqual(
            report["revision_status"],
            "CHANGE_DETECTED"
        )

        self.assertIn(
            "catalog2",
            report["revision_comparison"]["changed"]
        )

    def test_06_malformed_json_preserved(self):

        payload = b'{"catalogs":'

        code, report = self.execute(payload)

        self.assertEqual(code, 1)

        self.assertEqual(
            report["transport_status"], "PASS"
        )

        self.assertEqual(
            report["metadata_status"], "INVALID"
        )

        self.assertEqual(
            (
                self.root / report["payload_path"]
            ).read_bytes(),
            payload
        )

    def test_07_duplicate_json_key(self):

        code, report = self.execute(
            b'{"catalogs": [], "catalogs": null}'
        )

        self.assertEqual(code, 1)

        self.assertEqual(
            report["metadata_status"], "INVALID"
        )

    def test_08_invalid_inventory_structure(self):

        code, report = self.execute(
            b'{"catalogs": 42}'
        )

        self.assertEqual(code, 1)

        self.assertEqual(
            report["metadata_status"], "INVALID"
        )

    def test_09_http_failure(self):

        error = HTTPError(
            monitor.URL,
            503,
            "Service unavailable",
            {"Retry-After": "60"},
            None
        )

        code, report = self.execute(
            exception=error
        )

        self.assertEqual(code, 1)
        self.assertEqual(report["http_status"], 503)

        self.assertEqual(
            report["transport_status"], "FAIL"
        )

        self.assertEqual(
            report["metadata_status"], "UNKNOWN"
        )

    def test_10_network_timeout(self):

        code, report = self.execute(
            exception=TimeoutError(
                "Simulated provider timeout"
            )
        )

        self.assertEqual(code, 1)

        self.assertEqual(
            report["transport_status"], "FAIL"
        )

    def test_11_response_size_limit(self):

        payload = b"x" * (monitor.LIMIT + 1)

        code, report = self.execute(payload)

        self.assertEqual(code, 1)

        self.assertEqual(
            report["transport_status"], "FAIL"
        )

        self.assertEqual(
            list(self.raw.iterdir()), []
        )

    def test_12_immutable_payload_reuse(self):

        self.execute(self.complete)

        path = self.raw / f"{COMPLETE_SHA}.json"

        initial = path.stat()

        self.execute(self.complete)

        final = path.stat()

        self.assertEqual(
            initial.st_ino, final.st_ino
        )

        self.assertEqual(
            initial.st_mtime_ns,
            final.st_mtime_ns
        )

        self.assertEqual(
            path.read_bytes(), self.complete
        )

        self.assertEqual(
            len(list(self.raw.iterdir())), 1
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
