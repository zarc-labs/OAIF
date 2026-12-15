import json
from pathlib import Path
import unittest

from conformance.numeric import scale, q16

ROOT = Path(__file__).resolve().parents[1]


class NumericProfileTests(unittest.TestCase):
    def test_common_review_vectors(self):
        fixture = json.loads((ROOT / "test-vectors/draft-numeric-v1.json").read_text())
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        vectors = fixture["vectors"]
        self.assertEqual(len({v["id"] for v in vectors}), len(vectors))
        self.assertEqual({v["status"] for v in vectors}, {"OK", "INVALID", "OVERFLOW"})
        for vector in vectors:
            with self.subTest(case=vector["id"]):
                operation = {"scale": scale, "q16": q16}[vector["operation"]]
                self.assertEqual(operation(*vector["args"]), (vector["status"], vector["value"]))

    def test_invalid_noninteger_inputs(self):
        for value in (True, False, None, "1", 1.0):
            with self.subTest(value=value):
                self.assertEqual(scale(value, 1, 1), ("INVALID", None))
                self.assertEqual(scale(1, value, 1), ("INVALID", None))
                self.assertEqual(scale(1, 1, value), ("INVALID", None))
