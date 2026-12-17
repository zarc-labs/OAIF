# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Regression coverage for the cross-language observation exchange entry point.

conformance.exchange_observations is executed directly by the standalone review
workflow ("Demonstrate cross-language observation exchange" step) but had no
dedicated test. These tests pin the entry point result contract, the agreement
between the Python and JavaScript admission rules on the shared review vectors,
and the refusal paths on both sides. Review-only; no product dependencies.
"""
import io
from contextlib import redirect_stdout
import json
from pathlib import Path
import subprocess
import unittest
from unittest import mock

from conformance import exchange_observations
from conformance.observation import admit

ROOT = Path(__file__).resolve().parents[1]
VECTOR_FILE = ROOT / "test-vectors" / "draft-observation-v1.json"
VECTOR_DATA = json.loads(VECTOR_FILE.read_text(encoding="utf-8"))
VECTORS = VECTOR_DATA["vectors"]
RECORDS = [vector["record"] for vector in VECTORS]
SUCCESS_LINE = f"Cross-language observation exchange passed: {len(RECORDS)} records\n"


def expected_exchange():
    """The exchange shape the Python entry point must observe from JavaScript."""
    return [{"admitted": vector["expected"],
             "record": record if vector["expected"] else None}
            for record, vector in zip(RECORDS, VECTORS)]


class ExchangeObservationsTests(unittest.TestCase):
    def test_shared_vectors_are_present_and_nonvacuous(self):
        self.assertEqual(VECTOR_DATA["contract"], "draft.oaif.observation/1")
        self.assertEqual(VECTOR_DATA["status"], "REVIEW_ONLY")
        self.assertGreater(len(RECORDS), 0)
        self.assertEqual(len({vector["id"] for vector in VECTORS}), len(VECTORS))
        self.assertTrue(any(vector["expected"] for vector in VECTORS))
        self.assertTrue(any(not vector["expected"] for vector in VECTORS))

    def test_python_admission_matches_shared_vector_expectations(self):
        for record, vector in zip(RECORDS, VECTORS):
            with self.subTest(case=vector["id"]):
                self.assertEqual(admit(record), vector["expected"])

    def test_entry_point_passes_against_live_javascript_example(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(exchange_observations.main(), 0)
        self.assertEqual(buffer.getvalue(), SUCCESS_LINE)

    def test_javascript_example_refuses_non_array_request(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance" / "exchange_observations.mjs")],
            input=json.dumps({"not": "an array"}),
            capture_output=True, text=True, timeout=15)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.assertIn("expected record array", run.stderr)

    def test_javascript_example_admits_only_valid_records(self):
        # One shared valid record plus one record carrying an unknown field,
        # which the shared rules must refuse.
        admitted = next(record for record, vector in zip(RECORDS, VECTORS)
                        if vector["expected"])
        tampered = dict(admitted)
        tampered["unexpected_field"] = True
        request = json.dumps([admitted, tampered])
        run = subprocess.run(
            ["node", str(ROOT / "conformance" / "exchange_observations.mjs")],
            input=request, capture_output=True, text=True, timeout=15, check=True)
        received = json.loads(run.stdout)
        self.assertEqual(received, [
            {"admitted": True, "record": admitted},
            {"admitted": False, "record": None},
        ])

    def test_entry_point_refuses_mismatched_javascript_result(self):
        wrong = json.dumps([{"admitted": False, "record": None}] * len(RECORDS))
        with mock.patch.object(exchange_observations.subprocess, "run",
                               return_value=mock.Mock(stdout=wrong)):
            with self.assertRaises(ValueError):
                exchange_observations.main()

    def test_entry_point_refuses_local_admission_disagreement(self):
        # JavaScript output matches the shared expectations, but the local
        # admission rule disagrees; the entry point must still refuse.
        with mock.patch.object(exchange_observations.subprocess, "run",
                               return_value=mock.Mock(
                                   stdout=json.dumps(expected_exchange()))), \
             mock.patch.object(exchange_observations, "admit",
                               return_value=False):
            with self.assertRaises(ValueError):
                exchange_observations.main()


if __name__ == "__main__":
    unittest.main()