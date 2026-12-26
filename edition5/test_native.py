import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from model import decode
from native import describe, generate


class Native(unittest.TestCase):
    def setUp(self):
        self.bundle = decode(Path(__file__).with_name("exchange.json").read_text())
        self.types = self.bundle["modules"]["org.example.units@1.0.0"]["types"]

    def test_exact(self):
        rows = describe(self.bundle)["quantities"]
        temp = next(r for r in rows.values() if r["unit"] == "Cel")
        self.assertEqual((temp["low"], temp["high"], temp["scale"]), (-400, 850, 10))
        self.assertIn((-401, False), temp["cases"])

    def test_offset(self):
        self.types["offset"] = dict(unit="V", min="-0.3", max="0.9", step="0.2")
        row = next(r for r in describe(self.bundle)["quantities"].values() if r["unit"] == "V")
        self.assertIn((-2, False), row["cases"])
        self.assertIn((-1, True), row["cases"])

    def test_overflow(self):
        for low, high, step in [("-9000000000000000000", "9000000000000000000", "1"),
                                ("0", "1", "0.0000000000000000001")]:
            self.types["large"] = dict(unit="1", min=low, max=high, step=step)
            with self.assertRaisesRegex(ValueError, "E_FIXED_RANGE"):
                describe(self.bundle)

    def test_deterministic(self):
        with TemporaryDirectory() as tmp:
            generate(self.bundle, tmp)
            files = {f.name: f.read_bytes() for f in Path(tmp).iterdir()}
            self.bundle["modules"] = dict(reversed(self.bundle["modules"].items()))
            generate(self.bundle, tmp)
            self.assertEqual(files, {f.name: f.read_bytes() for f in Path(tmp).iterdir()})
