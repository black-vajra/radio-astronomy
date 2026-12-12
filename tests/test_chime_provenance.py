import json
import unittest
import test_chime_history as history


class ProvenanceTests(unittest.TestCase):

    def setUp(self):
        self.h = history.HistoryTests()
        self.addCleanup(self.h.doCleanups)
        self.h.setUp()

    def test_missing_inventory(self):
        path = self.h.report("missing")
        data = json.loads(path.read_text())
        del data["inventory"]
        path.write_text(json.dumps(data))

        baseline, rejected = self.h.select()
        self.assertIsNone(baseline)
        self.assertEqual(len(rejected), 1)
        self.assertIn("Embedded inventory missing",
                      rejected[0][1])

    def test_conflicting_inventory(self):
        self.h.report("conflict", inventory={"catalogs": []})
        baseline, rejected = self.h.select()
        self.assertIsNone(baseline)
        self.assertEqual(len(rejected), 1)
        self.assertIn("Report differs from original inventory",
                      rejected[0][1])

    def test_recovery(self):
        good = self.h.report("good", minutes=60)
        self.h.report("bad", minutes=30,
                      inventory={"catalogs": []})
        baseline, rejected = self.h.select()
        self.assertEqual(baseline.report_path, good)
        self.assertEqual(len(rejected), 1)

    def test_matching_inventory(self):
        good = self.h.report("matching")
        baseline, rejected = self.h.select()
        self.assertEqual(baseline.report_path, good)
        self.assertEqual(rejected, ())
