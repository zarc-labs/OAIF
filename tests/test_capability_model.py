# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""D02 capability and quality review model checks; review-only, no admission."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.d02_capability_model import replay

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/d02-capability-review-01"


class D02CapabilityModelTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))

    def test_python_vectors(self):
        rows = self.fixture["vectors"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["input"])
                actual = replay(row["input"])
                self.assertEqual(actual, row["expected"])
                self.assertEqual(row["input"], before)

    def test_node_vectors(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_d02_capability_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout),
                         {"vectors": self.model["fixture_count"],
                          "steps": self.model["event_count"]})

    def test_conformance_validator(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance/check_d02_capability_review.mjs")],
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
        rows = self.fixture["vectors"]
        self.assertEqual(self.model["fixture_count"], len(rows))
        self.assertEqual(self.model["event_count"],
                         sum(len(r["expected"].get("steps", [])) for r in rows))
        idl = json.loads((ROOT / "idl/draft-capability-model-v1.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(idl["format"], "oaif.capability-model-review/1")
        self.assertIs(idl["normative_admission"], False)
        self.assertEqual(idl["quality_ladder"],
                         ["UNREVIEWED", "SELF_DECLARED", "QUALIFIED"])

    def test_python_negative_cases(self):
        self.assertEqual(replay({"events": "nope"}), {"status": "INVALID"})
        self.assertEqual(replay({"events": [], "extra": 1}), {"status": "INVALID"})
        self.assertEqual(
            replay({"events": [{"kind": "declare", "capability": "c",
                                "mode": "destroy"}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        self.assertEqual(
            replay({"events": [{"kind": "annotate", "capability": "c",
                                "quality": "CERTIFIED"}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        self.assertEqual(
            replay({"events": [{"kind": "declare", "capability": "z" * 65,
                                "mode": "read"}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        many = {"events": [{"kind": "retire", "capability": "c"}] * 129}
        self.assertEqual(replay(many), {"status": "INVALID"})

    def test_quality_ladder_ordering(self):
        query = {"events": [
            {"kind": "declare", "capability": "cap-q", "mode": "read"},
            {"kind": "annotate", "capability": "cap-q", "quality": "QUALIFIED"},
            {"kind": "annotate", "capability": "cap-q", "quality": "SELF_DECLARED"},
            {"kind": "annotate", "capability": "cap-q", "quality": "UNREVIEWED"},
            {"kind": "retire", "capability": "cap-q"},
            {"kind": "declare", "capability": "cap-q", "mode": "read"},
        ]}
        actual = replay(query)
        self.assertEqual([s["status"] for s in actual["steps"]],
                         ["OK", "OK", "DOWNGRADE_REFUSED", "DOWNGRADE_REFUSED",
                          "OK", "DUPLICATE"])


if __name__ == "__main__":
    unittest.main()