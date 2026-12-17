# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Compare alternate SRS candidate preview against exact source proposals."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SRSCandidatePreview026Tests(unittest.TestCase):
    def test_exact_change_set(self):
        m = read(P + "srs-candidate-preview-026.json")
        q = read(P + "candidates.json")
        a = {r["requirement"]: r for r in read(P + "alignment.json")["rows"]}
        props = (read(P + "source-backed-refinement-023.json")["proposals"]
                 + read("research/increment-025/mapping-review.json")["new_proposals"])
        changes = {r["requirement"]: r for r in props}
        self.assertEqual(len(changes), 18)
        self.assertEqual(m["status"], "REVIEW_ONLY_NOT_FROZEN")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual([r["id"] for r in m["records"]], [r["id"] for r in q["records"]])
        for r, original in zip(m["records"], q["records"]):
            for field in ("id", "title", "target", "domain", "applicability", "decisions", "method"):
                self.assertEqual(r[field], original[field])
            for field in ("needs", "clause", "proposed_design_prerequisites"):
                self.assertEqual(r[field], a[r["id"]][field])
            self.assertEqual(r["approval"], "NOT_APPROVED")
            self.assertEqual(r["evidence_state"], "NOT_VERIFIED")
            self.assertEqual(r["verification_state"], "PLANNED_NOT_VERIFIED")
            if r["id"] in changes:
                x = changes[r["id"]]
                self.assertEqual(r["statement"], x["proposed_statement"])
                self.assertEqual(r["acceptance"], x["proposed_acceptance"])
                self.assertEqual(r["change"]["original_statement"], original["statement"])
                self.assertEqual(r["change"]["original_acceptance"], original["acceptance"])
                self.assertEqual(r["case_link_status"], "REASSESS_AGAINST_REVISED_WORDING")
                self.assertTrue(r["change"]["review_note"].strip())
            else:
                self.assertIsNone(r["change"])
                self.assertEqual(r["statement"], original["statement"])
                self.assertEqual(r["acceptance"], original["acceptance"])

    def test_impact_and_pins(self):
        m = read(P + "srs-candidate-preview-026.json")
        rows = m["records"]
        reverse = {r["id"]: set() for r in rows}
        for r in rows:
            for dep in r["proposed_design_prerequisites"]:
                reverse[dep].add(r["id"])
        changed = {r["id"] for r in rows if r["change"]}
        others = set()
        for r in rows:
            if not r["change"]:
                continue
            seen = {r["id"]}
            pending = list(reverse[r["id"]])
            while pending:
                node = pending.pop()
                if node not in seen:
                    seen.add(node)
                    pending.extend(reverse[node])
            seen.remove(r["id"])
            self.assertEqual(set(r["change"]["direct_design_dependents"]), reverse[r["id"]])
            self.assertEqual(set(r["change"]["transitive_design_dependents"]), seen)
            others.update(seen - changed)
        self.assertEqual(set(m["summary"]["other_transitively_affected"]), others)
        for pin in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"])
