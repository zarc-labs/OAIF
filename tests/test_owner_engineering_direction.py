# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check owner engineering direction against exact historical proposals."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

class OwnerEngineeringDirectionTests(unittest.TestCase):
    def test_owner_direction_preserves_review_boundaries(self):
        record = read("governance/owner-engineering-direction-2026-12-15.json")
        for key in ("normative_admission", "production_qualified", "publication_authorized_for_specific_revision"):
            self.assertIs(record[key], False)
        self.assertEqual(record["current_contract_authority"], "zarc-labs/ZARC")
        self.assertEqual(record["integration"]["independent_review"], "NOT_RECORDED")
        self.assertIs(record["integration"]["production_gate_exception"], False)
        for anchor in record["inputs"]:
            blob = subprocess.check_output(["git", "rev-parse", record["source_commit"] + ":" + anchor["path"]], cwd=ROOT, text=True).strip()
            self.assertEqual(blob, anchor["git_blob"])
        base = "requirements/draft-increment-01/"
        preview = read(base + "srs-candidate-preview-026.json")
        refinement = read(base + "source-backed-refinement-023.json")
        impact = read(base + "impact-verification-review-027.json")
        self.assertEqual(record["release_scope"]["allocation"], preview["summary"]["target_counts"])
        self.assertEqual(record["impacted_requirements"], [r["requirement"] for r in impact["records"]])
        self.assertEqual(len(record["conflict_directions"]), 20)
        for row, original in zip(record["conflict_directions"], refinement["conflicts"], strict=True):
            self.assertEqual((row["id"], row["requirements"], row["engineering_direction"]),
                             (original["conflict"], original["requirements"], original["proposed_direction"]))
            self.assertEqual(row["independent_disposition"], "OPEN_REVIEW_REQUIRED")
        changed = [r for r in preview["records"] if r["change"] is not None]
        self.assertEqual(len(record["wording_directions"]), 18)
        for row, original in zip(record["wording_directions"], changed, strict=True):
            self.assertEqual((row["requirement"], row["proposal_id"], row["target"]),
                             (original["id"], original["change"]["proposal_id"], original["target"]))
            self.assertEqual(row["verification"], "NOT_VERIFIED")

    def test_caller_record_is_scoped(self):
        review = read("governance/synthetic-delivery-caller-review.json")
        self.assertIs(review["normative_admission"], False)
        self.assertEqual(review["authority"], "zarc-labs/ZARC")
        self.assertEqual(review["current_revision_execution"], "NOT_RUN")
        self.assertEqual(review["cutover"], "NOT_AUTHORIZED")
        self.assertEqual(review["historical_evidence"]["semantic_verification"], "NOT RUN")
        self.assertEqual(review["historical_evidence"]["acceptance"], "NOT RUN")
        identities = set()
        for row in review["source_anchors"]:
            self.assertIn(row["repository"], review["source_revisions"])
            self.assertRegex(row["git_blob"], r"^[0-9a-f]{40}$")
            key = row["repository"], row["path"]
            self.assertNotIn(key, identities)
            identities.add(key)
            self.assertEqual(row["lines"], sorted(set(row["lines"])))
            self.assertTrue(all(type(n) is int and n > 0 for n in row["lines"]))
        self.assertIn(("zarc-labs/ZARC-Studio", "cli/delivery-preview.mjs"), identities)
        self.assertIn(("zarc-labs/ZARC", "src/engineering/local_exchange/engineering_studio.py"), identities)
