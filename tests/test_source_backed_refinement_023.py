# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity of consolidated source-backed review; no acceptance tests."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SourceBackedRefinementTests(unittest.TestCase):
    def test_findings_and_work_groups(self):
        m = read(P + "source-backed-refinement-023.json")
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        expected = {}
        for n in range(19, 23):
            path = f"governance/source-audit-{n:03}.json"
            for f in read(path)["findings"]:
                expected[f["id"]] = (path, f)
        self.assertEqual(len(m["findings"]), len(expected))
        self.assertEqual({f["id"] for f in m["findings"]}, set(expected))
        for f in m["findings"]:
            path, original = expected[f["id"]]
            self.assertEqual(f["source_path"], path)
            for k, v in original.items():
                self.assertEqual(f[k], v)
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
        grouped = [f for w in m["work_groups"] for f in w["findings"]]
        self.assertEqual(len(grouped), len(set(grouped)))
        self.assertEqual(set(grouped), set(expected))

    def test_proposals_and_conflicts(self):
        m = read(P + "source-backed-refinement-023.json")
        q = {r["id"]: r for r in read(P + "candidates.json")["records"]}
        findings = {f["id"]: f for f in m["findings"]}
        prior = {r["requirement"]: r for r in read("governance/source-audit-022.json")["requirement_change_proposals"]}
        self.assertEqual(len(m["proposals"]), 15)
        self.assertEqual(len({r["requirement"] for r in m["proposals"]}), 15)
        for row in m["proposals"]:
            r = q[row["requirement"]]
            self.assertEqual(row["original_statement"], r["statement"])
            self.assertEqual(row["original_acceptance"], r["acceptance"])
            self.assertEqual(row["target"], r["target"])
            self.assertEqual(row["status"], "PROPOSED_CHANGE_REVIEW_REQUIRED")
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            self.assertTrue(row["source_findings"])
            for f in row["source_findings"]:
                self.assertIn(r["id"], findings[f]["requirements"])
            if r["id"] in prior:
                for k, v in prior[r["id"]].items():
                    self.assertEqual(row[k], v)
        originals = {c["id"]: c for c in read(P + "controlled-srs-review-018.json")["conflicts"]}
        self.assertEqual(len(m["conflicts"]), len(originals))
        self.assertEqual({c["conflict"] for c in m["conflicts"]}, set(originals))
        for c in m["conflicts"]:
            self.assertEqual(c["requirements"], originals[c["conflict"]]["requirements"])
            self.assertLessEqual(set(c["source_findings"]), set(findings))
            self.assertEqual(c["status"], "OPEN_REVIEW_REQUIRED")
            self.assertEqual(c["decision"], "NOT_ACCEPTED")

    def test_pins(self):
        m = read(P + "source-backed-refinement-023.json")
        for r in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + r["path"]]
            ).decode().strip()
            self.assertEqual(actual, r["git_blob"])
        pins = {r["path"]: r["git_blob"] for r in m["sources"]}
        for f in m["findings"]:
            self.assertEqual(f["source_blob"], pins[f["source_path"]])
