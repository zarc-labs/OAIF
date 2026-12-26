from pathlib import Path
import unittest

from inventory import inventory
from model import decode, number, validate


class Candidate(unittest.TestCase):
    def setUp(self):
        self.bundle = decode(Path(__file__).with_name("temperature.json").read_text())
        self.units, self.cabin = self.bundle["modules"].values()
        self.prop = self.cabin["properties"]["ambient"]

    def test_roundtrip(self):
        for value in ("-40", "85", "0", "21.3"):
            self.prop["default"] = value
            result = validate(self.bundle)
            self.assertEqual(validate(decode(result)), result)

    def test_invalid_values(self):
        for value in ("-40.1", "85.1", "21.31", 0, True, None):
            self.prop["default"] = value
            with self.assertRaises(ValueError):
                validate(self.bundle)

    def test_numbers(self):
        for value in ("-0", "1.0", "01", "1e2", "NaN", "+2"):
            with self.assertRaises(ValueError):
                number(value)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "E_DUPLICATE"):
            decode('{"a":{"b":1,"b":2}}')

    def test_cycle(self):
        self.units["imports"] = ["org.example.cabin@1.0.0"]
        with self.assertRaisesRegex(ValueError, "E_CYCLE"):
            validate(self.bundle)

    def test_missing_import(self):
        self.cabin["imports"] = []
        with self.assertRaisesRegex(ValueError, "E_REFERENCE"):
            validate(self.bundle)

    def test_inventory(self):
        counts = inventory()["counts"]
        for kind, floor in dict(requirement=106, interface_capability=35,
                                language_sdk=13, catalog=120, member=410,
                                review_finding=15, document=25).items():
            self.assertGreaterEqual(counts[kind], floor)


class InputChecks(unittest.TestCase):
    def test_malformed(self):
        for raw in ("NaN", "Infinity", "-Infinity", "1e1000", '"\\ud800"', '{"a":1,"a":2}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw)
