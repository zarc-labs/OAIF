# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check consistency of the owner-approved project-direction baseline."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FoundationalDecisionTests(unittest.TestCase):
    def test_complete_ordered_decisions_and_review_boundaries(self):
        record = json.loads((ROOT / "governance/foundational-decisions.json").read_text(encoding="utf-8"))
        self.assertEqual(record["schema"], "oaif.foundational-decisions/1")
        self.assertEqual(record["status"], "APPROVED_PROJECT_DIRECTION")
        rows = record["decisions"]
        self.assertEqual([r["id"] for r in rows], [f"OAIF-{i:03d}" for i in range(1, 121)])
        self.assertEqual([p["count"] for p in record["phases"]], [8, 8, 12, 16, 14, 14, 16, 16, 16])
        self.assertEqual([r["phase"] for r in rows], [p["number"] for p in record["phases"] for _ in range(p["count"])])
        exceptional = {1: "D", 2: "C", 4: "C", 6: "C", 9: "C", 12: "C", 14: "C", 20: "C", 24: "C"}
        self.assertEqual([r["choice"] for r in rows], [exceptional.get(i, "B") for i in range(1, 121)])
        self.assertTrue(all(r["statement"].strip() and r["status"] == "APPROVED_PROJECT_DIRECTION" for r in rows))
        scope = record["scope"]
        self.assertIs(scope["implementation_preparation_authorized"], True)
        for key in ("normative_admission", "production_qualified", "release_authorized"):
            self.assertIs(scope[key], False)
        self.assertEqual(scope["current_contract_authority"], "zarc-labs/ZARC")
