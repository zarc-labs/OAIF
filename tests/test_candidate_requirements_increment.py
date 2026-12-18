"""Structural checks for the first candidate requirements increment."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CandidateRequirementsTests(unittest.TestCase):
    def test_candidate_scope_and_trace(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C048 (see conformance/verification_disposition.py).
        def read(path):
            return json.loads((ROOT / path).read_text(encoding="utf-8"))
        data = read("requirements/draft-increment-01/candidates.json")
        self.assertEqual(data["status"], "DRAFT_NOT_APPROVED")
        rows = data["records"]
        ids = {r["id"] for r in rows}
        self.assertEqual(len(ids), len(rows))
        self.assertTrue(rows)
        decisions = (read("governance/foundational-decisions.json")["decisions"] +
                     read("governance/requirements-engineering-decisions.json")["decisions"])
        known = {d["id"] for d in decisions}
        self.assertEqual(len(known), 140)
        for row in rows:
            self.assertEqual(row["status"], "CANDIDATE")
            self.assertEqual(row["evidence"], "NOT_VERIFIED")
            self.assertTrue(row["decisions"])
            self.assertLessEqual(set(row["decisions"]), known)
            for key in ("statement", "acceptance", "method", "target", "applicability"):
                self.assertTrue(row[key].strip())
        self.assertEqual({t["decision"] for t in data["decision_trace"]}, known)
        self.assertEqual(len(data["decision_trace"]), len(known))
        for t in data["decision_trace"]:
            expected = [r["id"] for r in rows if t["decision"] in r["decisions"]]
            self.assertEqual(t["requirements"], expected)
            self.assertEqual(t["disposition"], "CANDIDATE_LINK_PARTIAL" if expected else "DERIVATION_PENDING")
