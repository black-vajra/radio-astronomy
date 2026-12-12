import json
import unittest
from unittest.mock import patch

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import chime_compare as compare
import test_chime_history as history


class ComparisonTests(unittest.TestCase):

    def setUp(self):
        self.h = history.HistoryTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

        root = patch.object(compare, "ROOT", self.h.root)
        root.start()
        self.addCleanup(root.stop)

    def test_complete_inventory(self):
        path = self.h.report("complete")
        report = json.loads(path.read_text())

        result = compare.inventory(report)

        self.assertEqual(len(result), 5)
        self.assertEqual(
            result["catalog2"]["counts"]["rows"], 5045
        )

    def test_conflicting_inventory(self):
        path = self.h.report(
            "conflict", inventory={"catalogs": []}
        )

        with self.assertRaises(RuntimeError):
            compare.inventory(json.loads(path.read_text()))

    def test_invalid_fingerprint(self):
        path = self.h.report("bad")
        report = json.loads(path.read_text())
        report["payload_sha256"] = "0" * 64

        with self.assertRaises(RuntimeError):
            compare.inventory(report)
