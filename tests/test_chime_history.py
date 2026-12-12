"""Offline historical baseline selection tests."""

import hashlib
import json
import tempfile
import unittest

from datetime import datetime, timezone, timedelta
from pathlib import Path

from test_chime_metadata import (
    FIXTURES,
    COMPLETE_SHA,
    DEGRADED_SHA,
)

from chime_history import select_baseline


class HistoryTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.raw = self.root / "raw/chime-inventory"
        self.reports = self.root / "reports"

        self.raw.mkdir(parents=True)
        self.reports.mkdir()

        self.now = datetime(
            2026, 12, 12, 18, 0,
            tzinfo=timezone.utc
        )

        for sha in (COMPLETE_SHA, DEGRADED_SHA):

            payload = (
                FIXTURES / f"{sha}.json"
            ).read_bytes()

            self.assertEqual(
                hashlib.sha256(payload).hexdigest(),
                sha
            )

            (self.raw / f"{sha}.json").write_bytes(
                payload
            )

    def report(self, name, sha=COMPLETE_SHA,
               minutes=30, **overrides):

        payload = self.raw / f"{sha}.json"

        data = {
            "status": "PASS",
            "http_status": 200,
            "completed_utc": (
                self.now - timedelta(minutes=minutes)
            ).isoformat(),
            "canonical_database_unchanged": True,
            "inventory": json.loads(payload.read_bytes()),
            "payload_sha256": sha,
            "payload_bytes": payload.stat().st_size,
            "payload_path":
                f"raw/chime-inventory/{sha}.json",
        }

        data.update(overrides)

        path = self.reports / (
            f"chime-monitor-{name}.json"
        )

        path.write_text(json.dumps(data))

        return path

    def select(self):

        return select_baseline(
            self.root,
            before=self.now
        )

    def test_01_no_history(self):

        baseline, rejected = self.select()

        self.assertIsNone(baseline)
        self.assertEqual(rejected, ())

    def test_02_complete_baseline(self):

        path = self.report("complete")

        baseline, rejected = self.select()

        self.assertIsNotNone(baseline)
        self.assertEqual(baseline.report_path, path)
        self.assertEqual(
            baseline.payload_sha256,
            COMPLETE_SHA
        )

    def test_03_degraded_legacy_pass(self):

        self.report(
            "degraded",
            sha=DEGRADED_SHA
        )

        baseline, rejected = self.select()

        self.assertIsNone(baseline)
        self.assertEqual(len(rejected), 1)

    def test_04_recover_older_complete(self):

        good = self.report("complete", minutes=60)

        self.report(
            "degraded",
            sha=DEGRADED_SHA,
            minutes=30
        )

        baseline, rejected = self.select()

        self.assertEqual(
            baseline.report_path, good
        )

        self.assertEqual(len(rejected), 1)

    def test_05_latest_complete_selected(self):

        self.report("older", minutes=90)
        latest = self.report("newer", minutes=30)

        baseline, _ = self.select()

        self.assertEqual(
            baseline.report_path, latest
        )

    def test_06_failed_execution(self):

        self.report("failure", status="FAIL")

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_07_http_failure(self):

        self.report("http-error", http_status=503)

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_08_database_stability_failure(self):

        self.report(
            "database-changed",
            canonical_database_unchanged=False
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_09_missing_payload(self):

        self.report("missing")

        (self.raw / f"{COMPLETE_SHA}.json").unlink()

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_10_corrupted_payload(self):

        self.report("corrupted")

        (self.raw / f"{COMPLETE_SHA}.json").write_bytes(
            b'{"catalogs":[]}'
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_11_wrong_payload_size(self):

        self.report(
            "wrong-size",
            payload_bytes=1
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_12_invalid_fingerprint(self):

        self.report(
            "invalid-sha",
            payload_sha256="not-a-fingerprint"
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_13_unexpected_payload_path(self):

        self.report(
            "wrong-path",
            payload_path="../unexpected.json"
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_14_future_timestamp(self):

        self.report("future", minutes=-30)

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_15_naive_timestamp(self):

        self.report(
            "naive",
            completed_utc="2026-12-12T17:00:00"
        )

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_16_malformed_report(self):

        path = (
            self.reports /
            "chime-monitor-malformed.json"
        )

        path.write_text('{"status":')

        baseline, rejected = self.select()

        self.assertIsNone(baseline)
        self.assertEqual(len(rejected), 1)

    def test_17_preserve_original_reports(self):

        self.report("complete", minutes=60)

        self.report(
            "degraded",
            sha=DEGRADED_SHA,
            minutes=30
        )

        before = {
            p.name: p.read_bytes()
            for p in self.reports.iterdir()
        }

        self.select()

        after = {
            p.name: p.read_bytes()
            for p in self.reports.iterdir()
        }

        self.assertEqual(before, after)

    def test_18_cutoff_timestamp(self):

        self.report("cutoff", minutes=0)

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_19_symbolic_link_payload(self):

        self.report("symlink")

        payload = self.raw / f"{COMPLETE_SHA}.json"

        alternate = self.root / "alternate.json"

        payload.rename(alternate)
        payload.symlink_to(alternate)

        baseline, _ = self.select()

        self.assertIsNone(baseline)

    def test_20_recover_after_malformed_report(self):

        good = self.report("complete")

        (
            self.reports /
            "chime-monitor-malformed.json"
        ).write_text("{invalid")

        baseline, rejected = self.select()

        self.assertEqual(
            baseline.report_path, good
        )

        self.assertEqual(len(rejected), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
