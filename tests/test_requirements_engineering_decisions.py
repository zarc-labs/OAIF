# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check consistency of the requirements-engineering direction."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RequirementsEngineeringDecisionTests(unittest.TestCase):
    def test_decision_extension_and_authority(self):
        path = ROOT / "governance/requirements-engineering-decisions.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(record["schema"], "oaif.requirements-engineering-decisions/1")
        self.assertEqual(record["status"], "APPROVED_PROJECT_DIRECTION")
        foundational = json.loads((ROOT / record["extends"]).read_text(encoding="utf-8"))
        rows = foundational["decisions"] + record["decisions"]
        self.assertEqual([r["id"] for r in rows], [f"OAIF-{i:03d}" for i in range(1, 141)])
        self.assertEqual([r["choice"] for r in record["decisions"]], ["B"] + ["D"] * 19)
        self.assertTrue(all(r["statement"].strip() for r in rows))
        scope = record["scope"]
        self.assertIs(scope["requirements_preparation_authorized"], True)
        for key in ("requirements_baseline_approved", "normative_admission", "release_authorized"):
            self.assertIs(scope[key], False)
        self.assertEqual(scope["current_contract_authority"], "zarc-labs/ZARC")
