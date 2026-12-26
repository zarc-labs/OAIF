import unittest
from pathlib import Path

from composition import compose
from inventory import inventory, targets
from model import decode

ROOT = Path(__file__).parent


class Composition(unittest.TestCase):
    def setUp(self):
        self.bundle = decode((ROOT / "exchange.json").read_text())
        self.view = decode((ROOT / "view.json").read_text())
        self.links = self.view["connections"]

    def test_lock(self):
        lock = compose(self.bundle, self.view)
        self.assertEqual(len(lock["modules"]), 3)
        self.links.reverse()
        self.assertEqual(compose(self.bundle, self.view, lock), lock)
        units = self.bundle["modules"]["org.example.units@1.0.0"]
        units["types"]["temperature"]["max"] = "90"
        with self.assertRaisesRegex(ValueError, "E_LOCK"):
            compose(self.bundle, self.view, lock)

    def test_missing(self):
        self.links.pop()
        with self.assertRaisesRegex(ValueError, "E_UNSATISFIED"):
            compose(self.bundle, self.view)

    def test_ambiguous(self):
        self.links.append(self.links[0])
        with self.assertRaisesRegex(ValueError, "E_MULTIPLE"):
            compose(self.bundle, self.view)

    def test_wrong_role(self):
        self.links[0]["provider"] = "dashboard/quality"
        with self.assertRaisesRegex(ValueError, "E_ENDPOINT"):
            compose(self.bundle, self.view)

    def test_wrong_member(self):
        self.links[0]["provider"] = "sensor/sample"
        with self.assertRaisesRegex(ValueError, "E_CONTRACT"):
            compose(self.bundle, self.view)

    def test_unknown_revision(self):
        self.view["instances"]["sensor"]["provides"]["ambient"] = "org.example.cabin@2.0.0/ambient"
        with self.assertRaisesRegex(ValueError, "E_MODULE"):
            compose(self.bundle, self.view)

    def test_register(self):
        result = inventory()
        rows = result["targets"]
        self.assertEqual(set(rows), {r["original"] for r in result["successors"].values()
                                    if r["kind"] == "catalog"})
        for key, row in rows.items():
            self.assertEqual(row["historical_evidence"]["id"], key)
            self.assertEqual(row["result"], "unassessed")
            self.assertFalse(row["supported_subset"])
        entry = next(iter(rows.values()))["historical_evidence"]
        with self.assertRaises(ValueError):
            targets([entry, entry])
