"""Multiple validated inventory selection tests."""

import unittest

import test_chime_history as history_tests

from chime_history import (
    select_inventories,
    select_baseline,
)

from test_chime_metadata import DEGRADED_SHA


class MultipleHistoryTests(unittest.TestCase):

    def setUp(self):

        self.fixture = history_tests.HistoryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def select(self, limit=None):

        return select_inventories(
            self.fixture.root,
            before=self.fixture.now,
            limit=limit
        )

    def test_01_empty_history(self):

        accepted, rejected = self.select()

        self.assertEqual(accepted, ())
        self.assertEqual(rejected, ())

    def test_02_chronological_order(self):

        older = self.fixture.report(
            "z-older", minutes=90
        )

        newer = self.fixture.report(
            "a-newer", minutes=30
        )

        accepted, _ = self.select()

        self.assertEqual(
            [item.report_path for item in accepted],
            [newer, older]
        )

    def test_03_skip_intervening_degradation(self):

        older = self.fixture.report(
            "older", minutes=90
        )

        self.fixture.report(
            "degraded",
            sha=DEGRADED_SHA,
            minutes=60
        )

        newer = self.fixture.report(
            "newer", minutes=30
        )

        accepted, rejected = self.select()

        self.assertEqual(
            [item.report_path for item in accepted],
            [newer, older]
        )

        self.assertEqual(len(rejected), 1)

    def test_04_selection_limit(self):

        self.fixture.report("oldest", minutes=90)

        middle = self.fixture.report(
            "middle", minutes=60
        )

        latest = self.fixture.report(
            "latest", minutes=30
        )

        accepted, _ = self.select(limit=2)

        self.assertEqual(
            [item.report_path for item in accepted],
            [latest, middle]
        )

    def test_05_invalid_limits(self):

        for limit in (0, -1, True, 1.5, "2"):

            with self.subTest(limit=limit):

                with self.assertRaises(ValueError):
                    self.select(limit=limit)

    def test_06_single_baseline_compatibility(self):

        self.fixture.report("older", minutes=60)
        self.fixture.report("newer", minutes=30)

        accepted, rejected = self.select(limit=1)

        baseline, old_rejected = select_baseline(
            self.fixture.root,
            before=self.fixture.now
        )

        self.assertEqual(baseline, accepted[0])
        self.assertEqual(rejected, old_rejected)

    def test_07_limit_exceeds_history(self):

        self.fixture.report("only-report")

        accepted, _ = self.select(limit=10)

        self.assertEqual(len(accepted), 1)

    def test_08_exclude_failed_executions(self):

        good = self.fixture.report(
            "complete", minutes=60
        )

        self.fixture.report(
            "failed",
            minutes=30,
            status="FAIL"
        )

        accepted, rejected = self.select()

        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0].report_path, good)
        self.assertEqual(len(rejected), 1)


if __name__ == "__main__":
    unittest.main()
