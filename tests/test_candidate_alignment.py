"""Validate draft requirements alignment and generated SRS consistency."""
import json
from pathlib import Path
import unittest

from requirements.render_candidate_srs import render

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "requirements/draft-increment-01"


class CandidateAlignmentTests(unittest.TestCase):
    def test_alignment_and_generation(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C075 (see conformance/verification_disposition.py).
        def read(name):
            return json.loads((BASE / name).read_text(encoding="utf-8"))
        data, align = read("candidates.json"), read("alignment.json")
        self.assertEqual(align["status"], "DRAFT_NOT_APPROVED")
        records = {r["id"]: r for r in data["records"]}
        needs = {n["id"]: n for n in align["needs"]}
        clauses = {c["id"] for c in align["clauses"]}
        rows = {r["requirement"]: r for r in align["rows"]}
        self.assertEqual(len(rows), len(align["rows"]))
        self.assertEqual(set(rows), set(records))
        for row in rows.values():
            self.assertTrue(row["needs"])
            self.assertLessEqual(set(row["needs"]), set(needs))
            self.assertIn(row["clause"], clauses)
            self.assertEqual(row["state"], "PROVISIONAL_REVIEW_REQUIRED")
        self.assertEqual({n for row in rows.values() for n in row["needs"]}, set(needs))
        def visit(node, active):
            self.assertIn(node, rows)
            self.assertNotIn(node, active)
            for p in rows[node]["proposed_design_prerequisites"]:
                if records[node]["target"] == "1.0.0":
                    self.assertIn(records[p]["target"], ("1.0.0", "pre-freeze"))
                visit(p, active | {node})
        for node in rows:
            visit(node, set())
        self.assertEqual((BASE / "OAIF-SRS-draft.md").read_bytes(),
                         render(data, align).encode("utf-8"))

    def test_profile_graph(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C075 (see conformance/verification_disposition.py).
        data = json.loads((BASE / "profile-families.json").read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "DRAFT_NOT_APPROVED")
        profiles = {p["id"]: p for p in data["profiles"]}
        self.assertEqual(len(profiles), len(data["profiles"]))
        self.assertEqual(profiles["candidate.core"]["proposed_semantic_dependencies"], [])
        self.assertEqual(profiles["candidate.core"]["kind"], "COMMON_SEMANTIC_RULES")
        def visit(node, active):
            self.assertIn(node, profiles)
            self.assertNotIn(node, active)
            for p in profiles[node]["proposed_semantic_dependencies"]:
                if profiles[node]["target"] == "1.0.0":
                    self.assertEqual(profiles[p]["target"], "1.0.0")
                visit(p, active | {node})
        for node in profiles:
            visit(node, set())
