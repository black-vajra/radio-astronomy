"""Offline regression tests for CHIME inventory validation."""

import copy
import hashlib
import json
import os
import sys
import unittest

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from chime_metadata import validate_inventory


FIXTURES = Path(os.environ.get(
    "CHIME_FIXTURE_DIR",
    "/srv/research/data/radio-astronomy/inputs/"
    "chime-20261212T155437Z/raw/chime-inventory"
))

COMPLETE_SHA = (
    "9573af0f9ba89552d38b6746c9fcbe9b3"
    "dc43e666f3bfb171df74f5d7a45d64e"
)

DEGRADED_SHA = (
    "b034dc6422b0592cc98a63ba25ebb7860"
    "a32a1085955c22eec085f13cf405ca2"
)


def load_fixture(sha):

    payload = (FIXTURES / f"{sha}.json").read_bytes()

    if hashlib.sha256(payload).hexdigest() != sha:
        raise RuntimeError("Fixture checksum mismatch")

    return json.loads(payload)


class MetadataTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.complete = load_fixture(COMPLETE_SHA)
        cls.degraded = load_fixture(DEGRADED_SHA)

    def setUp(self):

        self.data = copy.deepcopy(self.complete)
        self.catalog = self.data["catalogs"][0]

    def check(self, expected, data=None):

        result = validate_inventory(
            self.data if data is None else data
        )

        self.assertEqual(
            result.status,
            expected,
            msg=str(result)
        )

        self.assertEqual(
            result.complete,
            expected == "COMPLETE"
        )

        return result

    def test_01_complete_fixture(self):
        self.check("COMPLETE")

    def test_02_degraded_fixture(self):

        result = self.check(
            "DEGRADED", self.degraded
        )

        self.assertEqual(len(result.warnings), 5)
        self.assertEqual(len(result.published_ids), 0)

    def test_03_invalid_root(self):
        self.check("INVALID", [])

    def test_04_missing_catalog_array(self):
        self.check("INVALID", {})

    def test_05_invalid_catalog_array(self):
        self.check("INVALID", {"catalogs": {}})

    def test_06_empty_catalog_array(self):
        self.check("DEGRADED", {"catalogs": []})

    def test_07_missing_expected_catalog(self):

        self.data["catalogs"].pop()
        self.check("DEGRADED")

    def test_08_duplicate_catalog_id(self):

        self.data["catalogs"].append(
            copy.deepcopy(self.catalog)
        )

        self.check("INVALID")

    def test_09_invalid_catalog_entry(self):

        self.data["catalogs"].append(42)
        self.check("INVALID")

    def test_10_empty_catalog_id(self):

        self.catalog["id"] = ""
        self.check("INVALID")

    def test_11_missing_required_field(self):

        del self.catalog["published"]
        self.check("INVALID")

    def test_12_invalid_publication_type(self):

        self.catalog["published"] = 1
        self.check("INVALID")

    def test_13_inconsistent_unpublished(self):

        self.catalog["published"] = False
        self.check("INVALID")

    def test_14_missing_latest_version(self):

        self.catalog["latest_version"] = None
        self.check("DEGRADED")

    def test_15_empty_version_history(self):

        self.catalog["versions"] = []
        self.check("DEGRADED")

    def test_16_inconsistent_latest_version(self):

        self.catalog["latest_version"] = "unknown"
        self.check("INVALID")

    def test_17_duplicate_version(self):

        versions = self.catalog["versions"]
        versions.append(copy.deepcopy(versions[0]))

        self.check("INVALID")

    def test_18_invalid_publication_date(self):

        self.catalog["versions"][0][
            "published_at"
        ] = "2026-02-30"

        self.check("INVALID")

    def test_19_null_publication_date(self):

        self.catalog["versions"][0][
            "published_at"
        ] = None

        self.check("COMPLETE")

    def test_20_missing_counts(self):

        self.catalog["counts"] = None
        self.check("DEGRADED")

    def test_21_missing_count_field(self):

        del self.catalog["counts"]["rows"]
        self.check("DEGRADED")

    def test_22_negative_count(self):

        self.catalog["counts"]["rows"] = -1
        self.check("INVALID")

    def test_23_fractional_count(self):

        self.catalog["counts"]["rows"] = 12.5
        self.check("INVALID")

    def test_24_boolean_count(self):

        self.catalog["counts"]["rows"] = True
        self.check("INVALID")

    def test_25_missing_api_link(self):

        del self.catalog["links"]["bursts"]
        self.check("DEGRADED")

    def test_26_insecure_api_link(self):

        self.catalog["links"]["self"] = (
            self.catalog["links"]["self"]
            .replace("https:", "http:")
        )

        self.check("INVALID")

    def test_27_wrong_api_hostname(self):

        self.catalog["links"]["self"] = (
            self.catalog["links"]["self"]
            .replace("chime-frb.ca", "example.org")
        )

        self.check("INVALID")

    def test_28_wrong_catalog_endpoint(self):

        self.catalog["links"]["bursts"] = (
            "https://chime-frb.ca/api/v1/"
            "catalogs/unknown/bursts"
        )

        self.check("INVALID")

    def test_29_legitimate_new_revision(self):

        self.catalog["latest_version"] = "future-v2"

        self.catalog["versions"].append({
            "version": "future-v2",
            "published_at": None
        })

        self.catalog["counts"]["rows"] += 10

        self.check("COMPLETE")

    def test_30_new_unpublished_catalog(self):

        self.data["catalogs"].append({
            "id": "future-catalog",
            "published": False,
            "latest_version": None,
            "versions": [],
            "counts": None,
            "links": {}
        })

        self.check("COMPLETE")

    def test_31_null_optional_metadata(self):

        self.catalog["doi"] = None
        self.catalog["archive"] = None

        self.check("COMPLETE")

    def test_32_catalog_order_independent(self):

        self.data["catalogs"].reverse()
        self.check("COMPLETE")

    def test_33_input_not_modified(self):

        original = copy.deepcopy(self.data)

        self.check("COMPLETE")

        self.assertEqual(self.data, original)

    def test_34_invalid_version_structure(self):

        self.catalog["versions"] = {}
        self.check("INVALID")

    def test_35_invalid_count_structure(self):

        self.catalog["counts"] = []
        self.check("INVALID")

    def test_36_invalid_links_structure(self):

        self.catalog["links"] = []
        self.check("INVALID")


if __name__ == "__main__":
    unittest.main(verbosity=2)
