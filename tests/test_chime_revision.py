"""Offline catalogue revision comparison tests."""

import copy
import unittest

from test_chime_metadata import (
    load_fixture,
    COMPLETE_SHA,
    DEGRADED_SHA,
)

from chime_metadata import compare_inventories


class RevisionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.baseline = load_fixture(COMPLETE_SHA)
        cls.degraded = load_fixture(DEGRADED_SHA)

    def setUp(self):

        self.current = copy.deepcopy(self.baseline)
        self.catalog = self.current["catalogs"][0]

    def compare(self):

        return compare_inventories(
            self.current,
            self.baseline
        )

    def test_identical(self):

        self.assertEqual(
            self.compare().status,
            "UNCHANGED"
        )

    def test_reordered_catalogs(self):

        self.current["catalogs"].reverse()

        self.assertEqual(
            self.compare().status,
            "UNCHANGED"
        )

    def test_no_baseline(self):

        self.assertEqual(
            compare_inventories(
                self.current
            ).status,
            "BASELINE_REQUIRED"
        )

    def test_degraded_current(self):

        self.assertEqual(
            compare_inventories(
                self.degraded,
                self.baseline
            ).status,
            "UNKNOWN"
        )

    def test_degraded_baseline(self):

        self.assertEqual(
            compare_inventories(
                self.current,
                self.degraded
            ).status,
            "UNKNOWN"
        )

    def test_new_version(self):

        self.catalog["latest_version"] = "future-v2"

        self.catalog["versions"].append({
            "version": "future-v2",
            "published_at": None
        })

        result = self.compare()

        self.assertEqual(
            result.status, "CHANGE_DETECTED"
        )

        self.assertEqual(
            result.changed, ("catalog2",)
        )

    def test_changed_count(self):

        self.catalog["counts"]["rows"] += 10

        result = self.compare()

        self.assertEqual(
            result.status, "CHANGE_DETECTED"
        )

        self.assertIn(
            "catalog2: counts changed",
            result.details
        )

    def test_cosmetic_change(self):

        self.catalog["summary"] = "Revised description"

        self.assertEqual(
            self.compare().status,
            "UNCHANGED"
        )

    def test_new_unpublished_catalog(self):

        self.current["catalogs"].append({
            "id": "future-catalog",
            "published": False,
            "latest_version": None,
            "versions": [],
            "counts": None,
            "links": {},
        })

        result = self.compare()

        self.assertEqual(
            result.status, "CHANGE_DETECTED"
        )

        self.assertEqual(
            result.added, ("future-catalog",)
        )

    def test_expected_catalog_missing(self):

        self.current["catalogs"].pop()

        self.assertEqual(
            self.compare().status,
            "UNKNOWN"
        )

    def test_publication_reference_change(self):

        self.catalog["publication"] = (
            "https://example.org/revised-publication"
        )

        self.assertEqual(
            self.compare().status,
            "CHANGE_DETECTED"
        )

    def test_input_preservation(self):

        original_current = copy.deepcopy(self.current)
        original_baseline = copy.deepcopy(self.baseline)

        self.compare()

        self.assertEqual(
            self.current, original_current
        )

        self.assertEqual(
            self.baseline, original_baseline
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
