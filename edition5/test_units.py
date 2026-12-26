import unittest
from pathlib import Path

from model import decode, validate
from quantities import transform


class Units(unittest.TestCase):
    def setUp(self):
        self.doc = decode(Path(__file__).with_name("exchange.json").read_text())
        self.module = "org.example.units@1.0.0"
        self.types = self.doc["modules"][self.module]["types"]

    def convert(self, source, target, value):
        return transform(self.doc, self.module + "/" + source, self.module + "/" + target, value)

    def test_temperature(self):
        self.assertEqual(self.convert("temperature", "absolute", "22.1"), "295.25")
        self.assertEqual(self.convert("absolute", "temperature", "233.15"), "-40")

    def test_interval(self):
        self.types["temperature"]["kind"] = "temperature_interval"
        with self.assertRaisesRegex(ValueError, "E_DIMENSION"):
            self.convert("temperature", "absolute", "2")
        self.types["absolute"]["kind"] = "temperature_interval"
        self.assertEqual(self.convert("temperature", "absolute", "2"), "2")

    def test_rational_scale(self):
        self.types["road"] = dict(unit="km/h", min="0", max="180", step="1")
        self.types["speed"] = dict(unit="m/s", min="0", max="50", step="0.1")
        self.assertEqual(self.convert("road", "speed", "36"), "10")
        with self.assertRaisesRegex(ValueError, "E_VALUE"):
            self.convert("road", "speed", "1")

    def test_mismatch(self):
        with self.assertRaisesRegex(ValueError, "E_DIMENSION"):
            self.convert("temperature", "weight", "0")
        self.types["weight"]["kind"] = "voltage"
        with self.assertRaisesRegex(ValueError, "E_KIND_UNIT"):
            validate(self.doc)
