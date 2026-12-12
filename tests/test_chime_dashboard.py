import json
import unittest
from unittest.mock import patch

import test_chime_history as history
import radio_watch as watch


class DashboardTests(unittest.TestCase):

    def setUp(self):
        self.h = history.HistoryTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

        root = patch.object(watch, "ROOT", self.h.root)
        root.start()
        self.addCleanup(root.stop)

    def status(self, name, **kwargs):
        path = self.h.report(name, **kwargs)
        return watch.remote_status(
            json.loads(path.read_text())
        )

    def test_no_history(self):
        self.assertEqual(
            watch.remote_status({}),
            ("UNKNOWN", "UNKNOWN", "UNKNOWN")
        )

    def test_complete_inventory(self):
        self.assertEqual(
            self.status("complete"),
            ("PASS", "COMPLETE", "PASS")
        )

    def test_degraded_inventory(self):
        self.assertEqual(
            self.status("degraded", sha=history.DEGRADED_SHA),
            ("PASS", "DEGRADED", "PASS")
        )

    def test_transport_failure(self):
        self.assertEqual(
            self.status("failed", status="FAIL", http_status=503),
            ("FAIL", "UNKNOWN", "UNKNOWN")
        )

    def test_embedded_inventory_conflict(self):
        self.assertEqual(
            self.status("conflict", inventory={"catalogs": []}),
            ("PASS", "UNKNOWN", "FAIL")
        )

    def test_payload_path_conflict(self):
        self.assertEqual(
            self.status("bad-path", payload_path="wrong.json"),
            ("PASS", "UNKNOWN", "FAIL")
        )

    def test_corrupted_payload(self):
        path = self.h.report("complete")
        report = json.loads(path.read_text())

        payload = self.h.root / report["payload_path"]
        payload.write_bytes(b"corrupted evidence")

        self.assertEqual(
            watch.remote_status(report),
            ("PASS", "UNKNOWN", "FAIL")
        )

    def test_missing_payload(self):
        path = self.h.report("complete")
        report = json.loads(path.read_text())

        (self.h.root / report["payload_path"]).unlink()

        self.assertEqual(
            watch.remote_status(report),
            ("PASS", "UNKNOWN", "FAIL")
        )

    def test_malformed_provider_json(self):
        import hashlib

        payload = b'{"catalogs":'
        sha = hashlib.sha256(payload).hexdigest()

        (self.h.raw / f"{sha}.json").write_bytes(payload)

        report = {
            "http_status": 200,
            "transport_status": "PASS",
            "payload_sha256": sha,
            "payload_bytes": len(payload),
            "payload_path": f"raw/chime-inventory/{sha}.json"
        }

        self.assertEqual(
            watch.remote_status(report),
            ("PASS", "INVALID", "PASS")
        )

    def test_payload_size_conflict(self):
        self.assertEqual(
            self.status("bad-size", payload_bytes=1),
            ("PASS", "UNKNOWN", "FAIL")
        )

    def test_full_dashboard_render(self):
        import io
        import sqlite3
        from contextlib import closing, redirect_stdout

        db = self.h.root / "test.sqlite3"

        with closing(sqlite3.connect(db)) as conn:
            conn.executescript("""
                CREATE TABLE observations (
                    record_id TEXT,
                    catalog_version TEXT,
                    repeater_name TEXT
                );
                CREATE TABLE source_records (
                    record_id TEXT,
                    native_event_id TEXT,
                    source_id TEXT,
                    catalog_id TEXT
                );
                CREATE TABLE raw_payloads (id TEXT);
                CREATE TABLE fetch_runs (id TEXT);
                CREATE TABLE observation_links (id TEXT);
                CREATE TABLE catalog_releases (id TEXT);
                PRAGMA user_version = 1;
            """)

        config = self.h.root / "config"
        config.mkdir()

        (config / "project.json").write_text(json.dumps({
            "acquisition": {"enabled": False}
        }))

        self.h.report("older", minutes=90)
        self.h.report("newer", minutes=30,
                      sha=history.DEGRADED_SHA)

        comparison = self.h.reports / "chime-compare-test.json"
        comparison.write_text(json.dumps({
            "catalogs": [{
                "catalog_id": "futurecat",
                "local_rows": None,
                "remote_rows": None,
                "status": "UNPUBLISHED_CATALOG"
            }]
        }))

        before = db.read_bytes()
        output = io.StringIO()

        with (
            patch.object(watch, "DB", db),
            patch.object(watch, "BACKUPS", self.h.root / "backups"),
            redirect_stdout(output)
        ):
            watch.render(1)

        text = output.getvalue()

        self.assertIn("Transport status: PASS", text)
        self.assertIn("Metadata status: DEGRADED", text)
        self.assertIn("Payload integrity: PASS", text)
        self.assertIn("UNPUBLISHED_CATALOG", text)
        self.assertIn("N/A", text)
        self.assertIn("Dashboard remote polling: DISABLED", text)
        self.assertIn("Network requests this cycle: 0", text)
        self.assertIn(
            "Last validated complete inventory: "
            "2026-12-12T16:30:00+00:00", text
        )
        self.assertEqual(db.read_bytes(), before)

    def test_schema2_dashboard_render(self):
        import io
        import sqlite3
        from contextlib import closing, redirect_stdout

        db = self.h.root / "schema2.sqlite3"

        with closing(sqlite3.connect(db)) as conn:
            conn.executescript("""
                CREATE TABLE observations (
                    record_id TEXT,
                    catalog_version TEXT,
                    repeater_name TEXT
                );
                CREATE TABLE source_records (
                    record_id TEXT,
                    native_event_id TEXT,
                    source_id TEXT,
                    catalog_id TEXT
                );
                CREATE TABLE radio_localizations (
                    native_event_id TEXT,
                    source_id TEXT,
                    catalog_id TEXT
                );
                INSERT INTO source_records
                VALUES ('1', 'FRB-A', 'chime-frb', 'catalog2');

                INSERT INTO radio_localizations VALUES
                    ('FRB-A', 'chime-frb', 'outriggers1'),
                    ('FRB-B', 'chime-frb', 'outriggers1');

                PRAGMA user_version = 2;
            """)

            for table in (
                "raw_payloads",
                "fetch_runs",
                "observation_links",
                "catalog_releases",
                "optical_host_candidates",
                "persistent_radio_measurements",
                "localization_links",
                "cross_catalog_links"
            ):
                conn.execute(f"CREATE TABLE {table} (id TEXT)")

            conn.commit()

        config = self.h.root / "config"
        config.mkdir()
        (config / "project.json").write_text(json.dumps({
            "acquisition": {"enabled": False}
        }))

        self.h.report("complete")
        before = db.read_bytes()
        output = io.StringIO()

        with (
            patch.object(watch, "DB", db),
            patch.object(watch, "BACKUPS", self.h.root / "backups"),
            redirect_stdout(output)
        ):
            watch.render(1)

        rows = output.getvalue().splitlines()

        for label, expected in (
            ("radio_localizations", 2),
            ("combined_chime_event_ids", 2),
            ("CHIME Catalog 2 events", 1)
        ):
            line = next(r for r in rows if r.startswith(label))
            self.assertEqual(int(line.split()[-1]), expected)

        self.assertEqual(db.read_bytes(), before)
