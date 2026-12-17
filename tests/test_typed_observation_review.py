# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Shared synthetic typed observation review vectors."""
import copy
import json
from pathlib import Path
import subprocess
import unittest
from metamodel.typed_observation_review import admit

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/typed-observation-review-01"


class TypedObservationReviewTests(unittest.TestCase):
    def test_python_vectors(self):
        rows = json.loads((BASE / "vectors.json").read_text())["vectors"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["input"])
                self.assertEqual(admit(row["input"]), row["expected"])
                self.assertEqual(row["input"], before)

    def test_js_vectors(self):
        m = json.loads((BASE / "model.json").read_text())
        result = subprocess.run(
            ["node", str(ROOT / "metamodel/check_typed_observation_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(result.stdout), {"vectors": m["fixture_count"]})

    def test_scope_and_pins(self):
        m = json.loads((BASE / "model.json").read_text())
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["evidence_state"], "NOT_VERIFIED")
        catalog = json.loads((ROOT / "metamodel/quantity-review-01/catalog.json").read_text())
        quantities = {r["id"]: r for r in catalog["quantities"]}
        types = {r["id"]: r for r in catalog["types"]}
        for q, t, u in m["tuples"]:
            self.assertIn(u, quantities[q]["units"])
            self.assertEqual(types[t]["kind"], "integer")
        plan = json.loads((ROOT / "requirements/draft-increment-01/impact-verification-review-027.json").read_text())
        self.assertLessEqual(set(m["plans"]), {r["planned_case"]["id"] for r in plan["records"]})
        for pin in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"])
