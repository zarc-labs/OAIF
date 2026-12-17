# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Byte-parity check between the hand-copied counter fixture table and shared review vectors.

The C consumer fixture table in sdk/review-counter/consumer.c was hand-copied
from the shared representation review vectors (see sdk/review-counter/README.md:
"automated parity checking of that table against future vector changes is still
needed"). This additive test regenerates the expected fixture rows
deterministically from the in-repo canonical vector source and asserts exact
parity: sequence, availability, record size, byte content and row order.

Canonical sources consumed here (no network access):
- metamodel/representation-review-01/vectors.json  (shared vectors, incl. hex data)
- metamodel/representation-review-01/model.json    (semantic identity and bounds)
- sdk/review-counter/consumer.c                    (hand-copied fixture table)
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONSUMER = ROOT / "sdk/review-counter/consumer.c"
MODEL = ROOT / "metamodel/representation-review-01/model.json"
VECTORS = ROOT / "metamodel/representation-review-01/vectors.json"

REPRESENTATION = "example.fixed-big-endian"
PRESENT_TAG = 0x01
ABSENT_TAG = 0x00
SEQUENCE_BYTES = 8
VALUE_BYTES = 8

ROW = re.compile(
    r"\{UINT64_C\((\d+)\),\s*"
    r"(INT64_MIN|-INT64_C\(\d+\)|INT64_C\(-?\d+\)|-?\d+),\s*"
    r"(\d+),\s*(\d+),\s*\{([^}]*)\}\}",
)


def parse_value(expression):
    if expression == "INT64_MIN":
        return -(2 ** 63)
    if expression.startswith("-INT64_C("):
        return -int(expression[len("-INT64_C("):-1])
    if expression.startswith("INT64_C("):
        return int(expression[len("INT64_C("):-1])
    return int(expression)


def parse_fixture_table():
    source = CONSUMER.read_text(encoding="utf-8")
    start = source.index("static const fixture cases[] = {")
    end = source.index("};", start)
    rows = []
    for match in ROW.finditer(source[start:end]):
        sequence, value, available, size, byte_list = match.groups()
        rows.append({
            "sequence": int(sequence),
            "value": parse_value(value),
            "available": int(available) == 1,
            "size": int(size),
            "bytes": [int(token, 16) for token in byte_list.split(",")],
        })
    return rows


def expected_row(round_trip):
    """Deterministically encode the fixed-big-endian row for one shared vector."""
    value = round_trip["value"]
    binary = [case for case in round_trip["cases"]
              if case["context"]["representation"] == REPRESENTATION]
    if len(binary) != 1:
        raise AssertionError("vector " + round_trip["id"] + " lacks exactly one binary case")
    data = bytes.fromhex(binary[0]["data"])
    available = value["status"] == "available"
    sequence = int(value["sequence"])
    encoded = bytes([PRESENT_TAG if available else ABSENT_TAG])
    encoded += sequence.to_bytes(SEQUENCE_BYTES, "big")
    if available:
        encoded += int(value["value"]).to_bytes(VALUE_BYTES, "big", signed=True)
    if encoded != data:
        raise AssertionError("vector " + round_trip["id"] + " hex data disagrees with the model encoding")
    return {
        "id": round_trip["id"],
        "sequence": sequence,
        "value": int(value["value"]) if available else 0,
        "available": available,
        "size": len(encoded),
        "bytes": list(encoded),
    }


class CounterFixtureParityTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads(MODEL.read_text(encoding="utf-8"))
        self.vectors = json.loads(VECTORS.read_text(encoding="utf-8"))
        self.rows = parse_fixture_table()

    def test_hand_copied_table_matches_shared_vectors(self):
        semantic = self.model["semantic"]
        expected = []
        for round_trip in self.vectors["roundTrips"]:
            for case in round_trip["cases"]:
                context = case["context"]
                self.assertEqual(context["id"], semantic["id"])
                self.assertEqual(context["revision"], semantic["revision"])
            if any(case["context"]["representation"] == REPRESENTATION
                   for case in round_trip["cases"]):
                expected.append(expected_row(round_trip))
        self.assertEqual(len(expected), 8, "shared vectors must carry eight binary fixtures")
        self.assertEqual(len(self.rows), len(expected), "fixture table row count drift")
        for row, want in zip(self.rows, expected):
            with self.subTest(vector=want["id"]):
                self.assertEqual(row["sequence"], want["sequence"])
                self.assertEqual(row["available"], want["available"])
                self.assertEqual(row["size"], want["size"])
                self.assertEqual(len(row["bytes"]), want["size"])
                self.assertEqual(row["bytes"], want["bytes"])

    def test_fixture_values_within_model_integer_bounds(self):
        bounds = self.model["semantic"]["integer_bounds"]
        u64_low, u64_high = (int(x) for x in bounds["u64"])
        i64_low, i64_high = (int(x) for x in bounds["i64"])
        for row in self.rows:
            with self.subTest(sequence=row["sequence"]):
                self.assertGreaterEqual(row["sequence"], u64_low)
                self.assertLessEqual(row["sequence"], u64_high)
                if row["available"]:
                    self.assertGreaterEqual(row["value"], i64_low)
                    self.assertLessEqual(row["value"], i64_high)


if __name__ == "__main__":
    unittest.main()