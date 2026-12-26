import unittest
from pathlib import Path

from evolution import compare, subset
from model import decode


class Evolution(unittest.TestCase):
    def test_lattices(self):
        broad = ("K", 0, 10, 2)
        self.assertTrue(subset(("K", 4, 4, 3), broad))
        self.assertFalse(subset(("K", 1, 9, 2), broad))
        self.assertFalse(subset(("K", 0, 6, 3), broad))
        self.assertFalse(subset(("Cel", 0, 10, 2), broad))

    def test_directions(self):
        raw = Path(__file__).with_name("temperature.json").read_text()
        old, new = decode(raw), decode(raw)
        key = "org.example.cabin@1.0.0"
        old["modules"][key]["properties"]["ambient"]["access"] = "read-write"
        new["modules"]["org.example.units@1.0.0"]["types"]["temperature"]["max"] = "90"
        result = compare(old, new, key, key)["ambient"]
        self.assertEqual(result["change"], "widened")
        self.assertFalse(result["new_values_fit_old_reader"])
        self.assertFalse(result["old_writes_fit_new_provider"])
        self.assertTrue(result["access_changed"])
        self.assertEqual(compare(new, old, key, key)["ambient"]["change"], "narrowed")


class FullReview(unittest.TestCase):
    def test_interaction_and_import(self):
        from evolution import assessment
        raw = Path(__file__).with_name("exchange.json").read_text()
        old, new = decode(raw), decode(raw)
        key = "org.example.exchange@1.0.0"
        self.assertEqual(assessment(old, new, key, key)["verdict"], "IDENTICAL")
        edge = new["modules"][key]["interactions"]["cabin"]["transitions"]["result"]
        edge["deadline_ms"] += 1
        new["modules"]["org.example.units@1.0.0"]["types"]["temperature"]["max"] = "86"
        result = assessment(old, new, key, key)
        self.assertEqual(result["verdict"], "REVISION_REUSED")
        self.assertEqual(len(result["changed_at_same_revision"]), 2)
        self.assertTrue(result["member_changes"][0]["path"].endswith("/deadline_ms"))
        self.assertTrue(result["dependency_changes"])

    def test_observation(self):
        from evolution import assessment
        from convert import convert
        from inventory import read
        doc = read("collection/dialect4/contracts/foundation_oa_01.json")
        old, new = convert([doc]), convert([doc])
        key = next(iter(old["modules"]))
        new["modules"][key]["observations"]["purpose"] += " updated"
        result = assessment(old, new, key, key)
        self.assertEqual(result["member_changes"][0]["path"], "/observations/purpose")
        self.assertEqual(result["verdict"], "REVISION_REUSED")
