# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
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
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C011 (see conformance/verification_disposition.py).
        for value in (True, False, None, "1", 1.0):
            with self.subTest(value=value):
                self.assertEqual(scale(value, 1, 1), ("INVALID", None))
                self.assertEqual(scale(1, value, 1), ("INVALID", None))
                self.assertEqual(scale(1, 1, value), ("INVALID", None))

    def test_all_positions_reject_signed_32_bit_range_overflow(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C011 (see conformance/verification_disposition.py).
        for value in (-(2**31)-1, 2**31):
            for index in range(3):
                args = [1, 1, 1]
                args[index] = value
                with self.subTest(value=value, index=index):
                    self.assertEqual(scale(*args), ("INVALID", None))
            self.assertEqual(q16(value, 1), ("INVALID", None))
            self.assertEqual(q16(1, value), ("INVALID", None))

    def test_q16_matches_exact_rational_rounding_at_boundaries(self):
        from fractions import Fraction
        from math import floor
        lo, hi = -(2**31), 2**31-1
        values = (lo, lo+1, -65536, -3, -2, -1, 0, 1, 2, 3, 65536, hi-1, hi)
        for value in values:
            for numerator in values:
                exact = Fraction(value*numerator, 65536)
                rounded = floor(abs(exact) + Fraction(1, 2))
                rounded = -rounded if exact < 0 else rounded
                expected = ("OK", rounded) if lo <= rounded <= hi else ("OVERFLOW", None)
                with self.subTest(value=value, numerator=numerator):
                    self.assertEqual(q16(value, numerator), expected)
