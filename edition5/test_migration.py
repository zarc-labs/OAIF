import unittest

from inventory import inventory, read
from migration import analyze, closure, report


class Migration(unittest.TestCase):
    def test_complete(self):
        rows = report()
        keys = {key for key, row in inventory()["successors"].items() if row["kind"] == "topic"}
        self.assertEqual(keys, rows["topics"].keys())
        self.assertGreaterEqual(len(keys), 205)
        self.assertFalse(any(row["admitted"] for row in rows["topics"].values()))
        self.assertTrue(rows["duplicate_body_candidates"])

    def test_orphan(self):
        path = "collection/dialect4/contracts/foundation_oa_01.json"
        doc = read(path)
        del doc["interactions"][next(k for k in doc["interactions"] if k.endswith("_event"))]
        with self.assertRaisesRegex(ValueError, "E_TOPIC_PAIR"):
            analyze(doc, path)

    def test_cycle(self):
        types = {"a": {"form": "choice", "alternatives": {"next": "a", "end": "uint64"}}}
        deps, gaps = closure(types, "a")
        self.assertEqual(deps, ["a", "uint64"])
        self.assertIn("tagged alternative", gaps)
