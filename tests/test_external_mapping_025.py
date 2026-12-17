# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity of external mapping review, not external conformance."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ExternalMapping025Tests(unittest.TestCase):
    def test_matrix_and_details(self):
        m = read("research/increment-025/mapping-review.json")
        a = read("research/increment-024/alternatives.json")
        q = {r["id"] for r in read(P + "candidates.json")["records"]}
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        known = {r["id"]: r for r in a["sources"]}
        self.assertEqual(len(m["matrix"]), len(known))
        self.assertEqual({r["alternative"] for r in m["matrix"]}, set(known))
        for row in m["matrix"]:
            self.assertEqual(row["requirements"], known[row["alternative"]]["requirements"])
            self.assertEqual(row["rights"], "NOT_CLEARED")
            self.assertEqual(row["equivalence"], "NOT_ESTABLISHED")
            self.assertEqual(row["missing_interface"], "NOT_ESTABLISHED")
        self.assertEqual(len(m["details"]), 6)
        self.assertEqual(len({r["id"] for r in m["details"]}), 6)
        for row in m["details"]:
            self.assertIn(row["alternative"], known)
            self.assertLessEqual(set(row["requirements"]), q)
            self.assertEqual(row["planned_verification"]["state"], "PLANNED_NOT_EXECUTED")
            self.assertEqual(row["equivalence"], "NOT_ESTABLISHED")
            self.assertEqual(row["rights"], "NOT_CLEARED")
        for r in m["rights_observations"]:
            self.assertEqual(r["status"], "NOT_CLEARED")

    def test_proposals_and_pins(self):
        m = read("research/increment-025/mapping-review.json")
        q = {r["id"]: r for r in read(P + "candidates.json")["records"]}
        prior = read(P + "source-backed-refinement-023.json")["proposals"]
        details = {r["id"]: r for r in m["details"]}
        self.assertEqual(m["prior_proposal_count"], len(prior))
        self.assertEqual(m["combined_proposal_count"], len(prior) + len(m["new_proposals"]))
        self.assertEqual(len(m["new_proposals"]), 3)
        seen = {r["requirement"] for r in prior}
        for row in m["new_proposals"]:
            r = q[row["requirement"]]
            self.assertNotIn(r["id"], seen)
            seen.add(r["id"])
            self.assertEqual(row["original_statement"], r["statement"])
            self.assertEqual(row["original_acceptance"], r["acceptance"])
            self.assertEqual(row["target"], r["target"])
            self.assertEqual(row["status"], "PROPOSED_CHANGE_REVIEW_REQUIRED")
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            for ref in row["mapping_sources"]:
                self.assertIn(r["id"], details[ref]["requirements"])
        for pin in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"])
