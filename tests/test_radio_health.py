import sys
import io
import fcntl
import tempfile
import unittest

from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts")
)

import radio_health as health


class HealthTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        (self.root / "state").mkdir()

        for name, value in (
            ("ROOT", self.root),
            ("DB", self.root / "database/radio.sqlite3")
        ):
            p = patch.object(health, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_lock_available(self):
        with patch.object(health, "main") as execution:
            health.run_locked()

        execution.assert_called_once_with()

    def test_lock_contention(self):
        output = io.StringIO()
        path = self.root / "state/acquisition.lock"

        with path.open("a") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)

            with (
                patch.object(health, "main") as execution,
                redirect_stdout(output)
            ):
                with self.assertRaises(SystemExit) as exc:
                    health.run_locked()

            self.assertEqual(exc.exception.code, 1)
            execution.assert_not_called()

        self.assertIn("Acquisition lock occupied",
                      output.getvalue())

    def test_lock_access_failure(self):
        output = io.StringIO()

        with (
            patch.object(health, "ROOT",
                         self.root / "missing"),
            patch.object(health, "main") as execution,
            redirect_stdout(output)
        ):
            with self.assertRaises(SystemExit) as exc:
                health.run_locked()

        self.assertEqual(exc.exception.code, 1)
        execution.assert_not_called()
        self.assertIn("Acquisition lock access",
                      output.getvalue())

    def test_execution_failure(self):
        output = io.StringIO()

        with (
            patch.object(
                health, "main",
                side_effect=RuntimeError("Integrity failure")
            ),
            redirect_stdout(output)
        ):
            with self.assertRaises(SystemExit) as exc:
                health.run_locked()

        self.assertEqual(exc.exception.code, 1)
        self.assertIn("Integrity failure", output.getvalue())

    def test_warning_exit_preserved(self):
        with patch.object(
            health, "main", side_effect=SystemExit(2)
        ):
            with self.assertRaises(SystemExit) as exc:
                health.run_locked()

        self.assertEqual(exc.exception.code, 2)

    def make_archive(self, version=1):
        import json
        import sqlite3
        from contextlib import closing

        for directory in ("database", "config", "raw", "reports"):
            (self.root / directory).mkdir()

        schemas = Path(__file__).resolve().parents[1] / "database"

        with closing(sqlite3.connect(health.DB)) as conn:
            for v in range(1, version + 1):
                conn.executescript(
                    (schemas / f"schema-v{v}.sql").read_text()
                )
            conn.commit()

        config = {
            "storage": {
                "warning_bytes": 15 * 1024**3,
                "maximum_bytes": 20 * 1024**3,
                "minimum_free_bytes": 0
            },
            "acquisition": {
                "enabled": False
            }
        }

        (self.root / "config/project.json").write_text(
            json.dumps(config)
        )

    def execute_health(self):
        import json

        before = health.digest(health.DB)

        with redirect_stdout(io.StringIO()):
            health.run_locked()

        self.assertEqual(health.digest(health.DB), before)

        reports = list(
            (self.root / "reports").glob("radio-health-*.json")
        )

        self.assertEqual(len(reports), 1)

        return json.loads(reports[0].read_text())

    def test_schema1_health(self):
        self.make_archive(1)
        report = self.execute_health()

        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["report_version"], "1.1.0")
        self.assertEqual(report["database_integrity"], "PASS")
        self.assertTrue(report["canonical_database_unchanged"])
        self.assertFalse(report["remote_source_checked"])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["counts"]["observations"], 0)

    def test_schema2_health(self):
        self.make_archive(2)
        report = self.execute_health()

        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["schema_version"], 2)
        self.assertTrue(report["canonical_database_unchanged"])

        for table in (
            "radio_localizations",
            "localization_links",
            "optical_host_candidates",
            "persistent_radio_measurements",
            "cross_catalog_links"
        ):
            self.assertEqual(report["counts"][table], 0)

    def assert_health_failure(self, expected):
        output = io.StringIO()

        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as exc:
                health.run_locked()

        self.assertEqual(exc.exception.code, 1)
        self.assertIn(expected, output.getvalue())

        self.assertEqual(
            list((self.root / "reports").glob("radio-health-*.json")),
            []
        )

    def test_unsupported_schema(self):
        import sqlite3
        from contextlib import closing

        self.make_archive()

        with closing(sqlite3.connect(health.DB)) as conn:
            conn.execute("PRAGMA user_version = 99")
            conn.commit()

        self.assert_health_failure("Unsupported database schema")

    def test_missing_database(self):
        self.make_archive()
        health.DB.unlink()

        self.assert_health_failure("unable to open database file")
        self.assertFalse(health.DB.exists())

    def test_corrupt_database(self):
        self.make_archive()

        health.DB.write_bytes(b"invalid SQLite database")

        self.assert_health_failure("file is not a database")

    def test_database_fingerprint_mismatch(self):
        self.make_archive()

        before = health.DB.read_bytes()

        with patch.object(
            health, "digest",
            side_effect=["original-hash", "changed-hash"]
        ):
            self.assert_health_failure(
                "Canonical database changed during health check"
            )

        self.assertEqual(health.DB.read_bytes(), before)

    def populate_archive(self, expected=1):
        import sqlite3
        import hashlib
        from contextlib import closing

        self.make_archive()

        stamp = "2026-01-01T00:00:00+00:00"
        payload = b'{"synthetic_test": true}'
        sha = hashlib.sha256(payload).hexdigest()

        self.payload = self.root / "raw/test-payload.json"
        self.payload.write_bytes(payload)

        with closing(sqlite3.connect(health.DB)) as conn:
            conn.execute("PRAGMA foreign_keys = ON")

            conn.execute("""
                INSERT INTO sources VALUES (
                    'test-source', 'Synthetic provider',
                    'https://example.invalid', NULL,
                    'public', 'test', 'test'
                )
            """)

            conn.execute("""
                INSERT INTO catalog_releases VALUES (
                    'test-source', 'test-catalog',
                    'v1', ?, ?, '{}'
                )
            """, (stamp, expected))

            conn.execute("""
                INSERT INTO raw_payloads VALUES (?, ?, ?, ?)
            """, (
                sha, "raw/test-payload.json",
                len(payload), stamp
            ))

            conn.execute("""
                INSERT INTO fetch_runs (
                    run_id, source_id, request_url,
                    started_utc, completed_utc,
                    status, http_status, adapter_version
                ) VALUES (
                    'test-run', 'test-source',
                    'https://example.invalid/catalog',
                    ?, ?, 'success', 200, 'test'
                )
            """, (stamp, stamp))

            conn.execute("""
                INSERT INTO source_records VALUES (
                    1, 'test-source', 'test-catalog',
                    'synthetic-event', 0, ?
                )
            """, (stamp,))

            conn.execute("""
                INSERT INTO observations (
                    observation_id, record_id,
                    catalog_version, row_sha256,
                    mjd_400, native_json,
                    first_retrieved_utc
                ) VALUES (
                    1, 1, 'v1', ?, 60000.0, '{}', ?
                )
            """, (sha, stamp))

            conn.commit()

    def test_populated_archive_health(self):
        self.populate_archive()
        report = self.execute_health()

        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["counts"]["observations"], 1)
        self.assertEqual(report["verified_raw_payloads"], 1)
        self.assertEqual(report["fetch_status"], {"success": 1})

        catalog = report["catalogs"][0]

        self.assertEqual(catalog["archived_rows"], 1)
        self.assertEqual(catalog["distinct_native_records"], 1)
        self.assertEqual(catalog["coverage_percent"], 100.0)
        self.assertEqual(catalog["earliest_mjd"], 60000.0)
        self.assertTrue(catalog["published_version_complete"])

    def test_partial_catalog_coverage(self):
        self.populate_archive(expected=2)
        report = self.execute_health()

        catalog = report["catalogs"][0]

        self.assertEqual(catalog["coverage_percent"], 50.0)
        self.assertFalse(catalog["published_version_complete"])

    def test_missing_raw_payload(self):
        self.populate_archive()
        self.payload.unlink()

        self.assert_health_failure(
            "Raw payload integrity failure"
        )

    def test_raw_payload_size_mismatch(self):
        self.populate_archive()
        self.payload.write_bytes(b"truncated")

        self.assert_health_failure(
            "Raw payload integrity failure"
        )

    def test_raw_payload_digest_mismatch(self):
        self.populate_archive()

        original = self.payload.read_bytes()
        altered = bytes([original[0] ^ 1]) + original[1:]

        self.assertEqual(len(original), len(altered))
        self.payload.write_bytes(altered)

        self.assert_health_failure(
            "Raw payload integrity failure"
        )

    def test_raw_payload_symlink(self):
        self.populate_archive()

        original = self.payload.read_bytes()
        target = self.root / "external-payload.json"
        target.write_bytes(original)

        self.payload.unlink()
        self.payload.symlink_to(target)

        self.assert_health_failure(
            "Raw payload integrity failure"
        )

        self.assertEqual(target.read_bytes(), original)

    def test_raw_payload_path_escape(self):
        import sqlite3
        from contextlib import closing

        self.populate_archive()

        target = self.root / "external-payload.json"
        target.write_bytes(self.payload.read_bytes())

        with closing(sqlite3.connect(health.DB)) as conn:
            conn.execute("""
                UPDATE raw_payloads
                SET relative_path = 'raw/../external-payload.json'
            """)
            conn.commit()

        self.assert_health_failure(
            "Raw payload integrity failure"
        )

    def test_zero_expected_rows(self):
        self.populate_archive(expected=0)
        self.assert_health_failure(
            "Invalid expected catalogue row count"
        )

    def test_negative_expected_rows(self):
        self.populate_archive(expected=-1)
        self.assert_health_failure(
            "Invalid expected catalogue row count"
        )

    def test_missing_expected_rows(self):
        self.populate_archive(expected=None)
        self.assert_health_failure(
            "Invalid expected catalogue row count"
        )

    def check_storage_warning(self, key, value, expected):
        import json

        self.make_archive()

        path = self.root / "config/project.json"
        config = json.loads(path.read_text())
        config["storage"][key] = value
        path.write_text(json.dumps(config))

        before = health.digest(health.DB)

        with redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                health.run_locked()

        self.assertEqual(exc.exception.code, 2)

        reports = list(
            (self.root / "reports").glob("radio-health-*.json")
        )

        self.assertEqual(len(reports), 1)
        report = json.loads(reports[0].read_text())

        self.assertEqual(report["status"], "WARNING")
        self.assertIn(expected, report["warnings"])
        self.assertTrue(report["canonical_database_unchanged"])
        self.assertEqual(health.digest(health.DB), before)

    def test_storage_warning_threshold(self):
        self.check_storage_warning(
            "warning_bytes", 1,
            "Project storage warning threshold"
        )

    def test_storage_ceiling(self):
        self.check_storage_warning(
            "maximum_bytes", 1,
            "Project storage ceiling reached"
        )

    def test_insufficient_free_space(self):
        self.check_storage_warning(
            "minimum_free_bytes", 2**63,
            "Insufficient filesystem free space"
        )

    def test_report_synchronization(self):
        self.make_archive()

        with patch.object(
            health.os, "fsync", wraps=health.os.fsync
        ) as sync:
            report = self.execute_health()

        self.assertEqual(sync.call_count, 2)
        self.assertEqual(report["status"], "PASS")

    def test_report_permissions(self):
        self.make_archive()
        self.execute_health()

        path = next(
            (self.root / "reports").glob("radio-health-*.json")
        )

        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_report_publication_failure(self):
        self.make_archive()
        before = health.digest(health.DB)

        with patch.object(
            health.os, "link",
            side_effect=OSError("Publication failure")
        ):
            self.assert_health_failure("Publication failure")

        self.assertEqual(
            list((self.root / "reports").iterdir()), []
        )

        self.assertEqual(health.digest(health.DB), before)
