# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""D02 versioning policy review model checks; review-only, no admission."""
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.d02_versioning_model import (
    admit_sequence, classify, compare, compatible, parse)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/d02-versioning-review-01"
OPS = {"compare": compare, "classify": classify, "compatible": compatible,
       "admit_sequence": admit_sequence}


class D02VersioningModelTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))

    def run_case(self, row):
        op = OPS[row["op"]]
        return op(row["input"]) if row["op"] == "admit_sequence" else op(*row["input"])

    def test_python_vectors(self):
        rows = self.fixture["cases"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                self.assertEqual(self.run_case(row), row["expected"])

    def test_node_vectors(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_d02_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), {"cases": self.model["case_count"]})

    def test_conformance_validator(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance/check_d02_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["scope"], "REVIEW_ONLY")

    def test_review_scope_and_pins(self):
        self.assertEqual(self.model["status"], "REVIEW_ONLY")
        self.assertIs(self.model["normative_admission"], False)
        self.assertEqual(self.model["evidence_state"], "NOT_VERIFIED")
        self.assertIs(self.fixture["normative_admission"], False)
        self.assertEqual(self.model["case_count"], len(self.fixture["cases"]))
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(idl["format"], "oaif.versioning-policy-review/1")
        self.assertIs(idl["normative_admission"], False)

    def test_python_negative_cases(self):
        self.assertEqual(parse("1.00.0"), None)
        self.assertEqual(parse("1.0.0-rc1"), None)
        self.assertEqual(parse(None), None)
        self.assertEqual(compare("1.0.0", None), "INVALID")
        self.assertEqual(classify(None, None), "INVALID")
        self.assertEqual(compatible("2.0.0", "1.9.9"), "INCOMPATIBLE")
        self.assertEqual(admit_sequence("1.0.0"), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["1.0.0"] * 65), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["9999999999.0.0", "10000000000.0.0"]),
                         {"status": "INVALID"})

    def test_classification_table(self):
        self.assertEqual(classify("0.0.0", "0.0.1"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("0.0.0", "0.1.0"), "COMPATIBLE_MINOR")
        self.assertEqual(classify("0.1.0", "1.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.4"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("1.2.3", "2.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.3"), "UNCHANGED")
        self.assertEqual(classify("1.2.3", "1.2.2"), "NON_MONOTONIC")


if __name__ == "__main__":
    unittest.main()