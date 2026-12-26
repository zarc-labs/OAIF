import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from author import read
from convert import collection
from grammar import grammar
from model import validate

ROOT = Path(__file__).parent


class Structure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = grammar()
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema)

    def test_examples(self):
        for name in ("exchange.json", "temperature.json", "stream.json"):
            bundle = read(ROOT / name)
            validate(bundle)
            self.validator.validate(bundle)

    def test_indexed_collection(self):
        self.validator.validate(collection())

    def test_bad_contracts(self):
        for key, value in (("unit", "unknown"), ("max", "3e9"), ("step", "-0"),
                           ("min", "1.0"), ("unexpected", True)):
            bundle = read(ROOT / "temperature.json")
            bundle["modules"]["org.example.units@1.0.0"]["types"]["temperature"][key] = value
            self.assertFalse(self.validator.is_valid(bundle))
            with self.assertRaises(ValueError):
                validate(bundle)

    def test_semantic_phase(self):
        bundle = read(ROOT / "temperature.json")
        bundle["modules"]["org.example.cabin@1.0.0"]["imports"] = []
        self.validator.validate(bundle)
        with self.assertRaisesRegex(ValueError, "E_REFERENCE"):
            validate(bundle)

    def test_unknown_profile(self):
        bundle = read(ROOT / "stream.json")
        stream = next(iter(bundle["modules"].values()))["streams"]["speed"]
        stream["profiles"].append("other@5")
        self.assertFalse(self.validator.is_valid(bundle))
        with self.assertRaisesRegex(ValueError, "E_PROFILE"):
            validate(bundle)
