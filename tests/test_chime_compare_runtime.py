import io
import json
import sqlite3
import unittest

from contextlib import closing, redirect_stdout
from unittest.mock import patch

import test_chime_history as history
import chime_compare as compare


class ComparisonRuntimeTests(unittest.TestCase):

    def setUp(self):
        self.h = history.HistoryTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

        self.db = self.h.root / "test.sqlite3"

        with closing(sqlite3.connect(self.db)) as conn:
            conn.executescript("""
                CREATE TABLE catalog_releases (
                    source_id TEXT,
                    catalog_id TEXT,
                    version TEXT,
                    expected_rows INTEGER
                );

                CREATE TABLE observations (
                    record_id TEXT,
                    catalog_version TEXT
                );

                CREATE TABLE source_records (
                    record_id TEXT,
                    source_id TEXT,
                    catalog_id TEXT
                );

                PRAGMA user_version = 1;
            """)

        self.original = self.db.read_bytes()

    def test_full_comparison(self):
        older = self.h.report("older", minutes=90)

        self.h.report(
            "degraded",
            sha=history.DEGRADED_SHA,
            minutes=60
        )

        newer = self.h.report("newer", minutes=30)

        with (
            patch.object(compare, "ROOT", self.h.root),
            patch.object(compare, "DB", self.db),
            redirect_stdout(io.StringIO())
        ):
            compare.main()

        reports = list(
            self.h.reports.glob("chime-compare-*.json")
        )

        self.assertEqual(len(reports), 1)

        result = json.loads(reports[0].read_text())

        self.assertEqual(
            result["inventory_report"], newer.name
        )
        self.assertEqual(
            result["previous_inventory_report"], older.name
        )
        self.assertEqual(result["changes"], [])
        self.assertEqual(
            result["summary"]["UNARCHIVED_CATALOG"], 5
        )
        self.assertFalse(result["automatic_acquisition"])
        self.assertEqual(self.db.read_bytes(), self.original)

    def test_populated_archive(self):
        self.h.report("complete")

        with closing(sqlite3.connect(self.db)) as conn, conn:

            conn.execute("""
                INSERT INTO catalog_releases
                VALUES ('chime-frb', 'catalog2', '20251231', 5045)
            """)

            conn.executemany(
                "INSERT INTO source_records VALUES (?, ?, ?)",
                ((str(i), "chime-frb", "catalog2")
                 for i in range(5045))
            )

            conn.executemany(
                "INSERT INTO observations VALUES (?, ?)",
                ((str(i), "20251231") for i in range(5045))
            )

        before = self.db.read_bytes()

        with (
            patch.object(compare, "ROOT", self.h.root),
            patch.object(compare, "DB", self.db),
            redirect_stdout(io.StringIO())
        ):
            compare.main()

        path = next(
            self.h.reports.glob("chime-compare-*.json")
        )

        result = json.loads(path.read_text())

        self.assertEqual(
            result["summary"]["ARCHIVED_COMPLETE"], 1
        )
        self.assertEqual(
            result["summary"]["UNARCHIVED_CATALOG"], 4
        )
        self.assertEqual(self.db.read_bytes(), before)

    def test_schema2_outrigger_coverage(self):
        self.h.report("complete")

        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.executescript("""
                CREATE TABLE radio_localizations (
                    source_id TEXT,
                    catalog_id TEXT,
                    catalog_version TEXT,
                    native_event_id TEXT
                );
                PRAGMA user_version = 2;
            """)

            conn.execute("""
                INSERT INTO catalog_releases
                VALUES ('chime-frb', 'outriggers1',
                        '2502.11217v2', 83)
            """)

            conn.executemany(
                "INSERT INTO radio_localizations VALUES (?, ?, ?, ?)",
                (("chime-frb", "outriggers1",
                  "2502.11217v2", str(i))
                 for i in range(83))
            )

        before = self.db.read_bytes()

        with (
            patch.object(compare, "ROOT", self.h.root),
            patch.object(compare, "DB", self.db),
            redirect_stdout(io.StringIO())
        ):
            compare.main()

        path = next(
            self.h.reports.glob("chime-compare-*.json")
        )

        result = json.loads(path.read_text())

        item = next(
            c for c in result["catalogs"]
            if c["catalog_id"] == "outriggers1"
        )

        self.assertEqual(item["status"], "ARCHIVED_COMPLETE")
        self.assertEqual(item["local_rows"], 83)
        self.assertEqual(item["local_identities"], 83)
        self.assertEqual(self.db.read_bytes(), before)

    def test_unpublished_catalogue(self):
        import hashlib

        self.h.report("older", minutes=90)

        data = json.loads(
            (self.h.raw /
             f"{history.COMPLETE_SHA}.json").read_bytes()
        )

        data["catalogs"].append({
            "id": "futurecat",
            "name": "Synthetic Future Catalogue",
            "published": False,
            "latest_version": None,
            "versions": [],
            "counts": None,
            "links": {}
        })

        payload = json.dumps(data).encode()
        sha = hashlib.sha256(payload).hexdigest()

        (self.h.raw / f"{sha}.json").write_bytes(payload)
        self.h.report("newer", sha=sha, minutes=30)

        with (
            patch.object(compare, "ROOT", self.h.root),
            patch.object(compare, "DB", self.db),
            redirect_stdout(io.StringIO())
        ):
            compare.main()

        path = next(
            self.h.reports.glob("chime-compare-*.json")
        )

        result = json.loads(path.read_text())

        item = next(
            c for c in result["catalogs"]
            if c["catalog_id"] == "futurecat"
        )

        self.assertEqual(item["status"], "UNPUBLISHED_CATALOG")
        self.assertIsNone(item["remote_rows"])
        self.assertIsNone(item["local_rows"])
        self.assertEqual(len(result["changes"]), 1)
        self.assertEqual(
            result["changes"][0]["change"],
            "CATALOG_ADDED_TO_INVENTORY"
        )
        self.assertEqual(self.db.read_bytes(), self.original)
