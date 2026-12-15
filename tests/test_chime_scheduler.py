import unittest
from datetime import timedelta
from unittest.mock import patch

import test_chime_history as history
import radio_scheduler as scheduler


class SchedulerHistoryTests(unittest.TestCase):

    def setUp(self):
        self.h = history.HistoryTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

        root = patch.object(scheduler, "ROOT", self.h.root)
        root.start()
        self.addCleanup(root.stop)

        self.task = scheduler.TASKS["chime_inventory"]

    def test_empty_history(self):
        self.assertEqual(
            scheduler.history(self.task), (None, None)
        )

    def test_complete_inventory(self):
        self.h.report("complete", minutes=30)
        expected = self.h.now - timedelta(minutes=30)

        self.assertEqual(
            scheduler.history(self.task),
            (expected, expected)
        )

    def test_degraded_legacy_pass(self):
        self.h.report("complete", minutes=90)
        self.h.report("degraded", minutes=30,
                      sha=history.DEGRADED_SHA)

        self.assertEqual(
            scheduler.history(self.task),
            (self.h.now - timedelta(minutes=30),
             self.h.now - timedelta(minutes=90))
        )

    def test_transport_failure(self):
        self.h.report("complete", minutes=90)
        self.h.report("failed", minutes=30,
                      status="FAIL", http_status=503)

        self.assertEqual(
            scheduler.history(self.task),
            (self.h.now - timedelta(minutes=30),
             self.h.now - timedelta(minutes=90))
        )

    def test_provenance_conflict(self):
        self.h.report("complete", minutes=90)
        self.h.report("conflict", minutes=30,
                      inventory={"catalogs": []})

        self.assertEqual(
            scheduler.history(self.task),
            (self.h.now - timedelta(minutes=30),
             self.h.now - timedelta(minutes=90))
        )

    def test_degraded_without_baseline(self):
        self.h.report("degraded",
                      sha=history.DEGRADED_SHA)

        self.assertEqual(
            scheduler.history(self.task),
            (self.h.now - timedelta(minutes=30), None)
        )

    def test_malformed_report_recovery(self):
        self.h.report("complete", minutes=60)

        path = self.h.reports / "chime-monitor-broken.json"
        path.write_text("{broken")

        expected = self.h.now - timedelta(minutes=60)

        self.assertEqual(
            scheduler.history(self.task),
            (expected, expected)
        )
        self.assertEqual(path.read_text(), "{broken")

    def test_missing_timestamp_recovery(self):
        self.h.report("complete", minutes=60)
        self.h.report("invalid", completed_utc=None)

        expected = self.h.now - timedelta(minutes=60)

        self.assertEqual(
            scheduler.history(self.task),
            (expected, expected)
        )

    def test_local_health_compatibility(self):
        import json

        stamp = self.h.now - timedelta(minutes=30)

        path = self.h.reports / "radio-health-test.json"
        path.write_text(json.dumps({
            "status": "PASS",
            "generated_utc": stamp.isoformat()
        }))

        self.assertEqual(
            scheduler.history(scheduler.TASKS["local_health"]),
            (stamp, stamp)
        )

    def test_future_timestamp(self):
        self.h.report("future", minutes=-60)

        attempt, success = scheduler.history(self.task)

        status, _ = scheduler.evaluate(
            self.h.now, attempt, success, 86400, 3600
        )

        self.assertEqual(status, "CLOCK_REVIEW")

    def test_operational_policy_intervals(self):
        health = scheduler.TASKS["local_health"]
        chime = scheduler.TASKS["chime_inventory"]

        self.assertEqual(health["interval"], 3600)
        self.assertEqual(health["retry"], 3600)
        self.assertEqual(chime["interval"], 1800)
        self.assertEqual(chime["retry"], 1800)

        self.assertFalse(health["network"])
        self.assertTrue(chime["network"])

    def test_success_eligibility_boundaries(self):
        now = self.h.now

        for name, task in scheduler.TASKS.items():
            interval = task["interval"]

            for offset, expected in (
                (interval - 1, "WAIT"),
                (interval, "DUE"),
                (interval + 1, "DUE")
            ):
                with self.subTest(task=name, offset=offset):
                    stamp = now - timedelta(seconds=offset)

                    status, due = scheduler.evaluate(
                        now, stamp, stamp,
                        interval, task["retry"]
                    )

                    self.assertEqual(status, expected)
                    self.assertEqual(
                        due, stamp + timedelta(seconds=interval)
                    )

    def test_retry_eligibility_boundaries(self):
        now = self.h.now

        for name, task in scheduler.TASKS.items():
            retry = task["retry"]

            for offset, expected in (
                (retry - 1, "RETRY_WAIT"),
                (retry, "DUE"),
                (retry + 1, "DUE")
            ):
                with self.subTest(task=name, offset=offset):
                    attempt = now - timedelta(seconds=offset)

                    status, _ = scheduler.evaluate(
                        now, attempt,
                        now - timedelta(days=2),
                        task["interval"], retry
                    )

                    self.assertEqual(status, expected)
