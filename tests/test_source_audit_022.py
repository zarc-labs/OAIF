# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity checks for source audit and wording proposals 022."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceAudit022Tests(unittest.TestCase):
    def test_scope_and_links(self):
        m = json.loads((ROOT / "governance/source-audit-022.json").read_text())
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text())
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        ids = {r["id"]: r for r in q["records"]}
        sources = {r["repository"]: r["commit"] for r in m["source_revisions"]}
        self.assertEqual(len(sources), 3)
        seen = set()
        for row in m["entries"]:
            key = row["repository"], row["path"]
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(row["commit"], sources[row["repository"]])
            self.assertRegex(row["git_blob"], r"^[0-9a-f]{40}$")
            self.assertIn(row["coverage"], ("FULL_CONTENT", "SELECTED_SECTIONS"))
        self.assertEqual(len(seen), 10)
        findings = {f["id"]: f for f in m["findings"]}
        self.assertEqual(len(findings), 6)
        for f in findings.values():
            self.assertLessEqual(set(f["requirements"]), set(ids))
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
        self.assertEqual(len(m["requirement_change_proposals"]), 6)
        for p in m["requirement_change_proposals"]:
            r = ids[p["requirement"]]
            self.assertIn(r["id"], findings[p["source_finding"]]["requirements"])
            self.assertEqual(p["original_statement"], r["statement"])
            self.assertEqual(p["original_acceptance"], r["acceptance"])
            self.assertEqual(p["target"], r["target"])
            self.assertEqual(p["status"], "PROPOSED_CHANGE_REVIEW_REQUIRED")
            self.assertEqual(p["evidence_state"], "NOT_VERIFIED")
            self.assertTrue(p["proposed_statement"].strip() and p["proposed_acceptance"].strip())

    def test_local_pins(self):
        m = json.loads((ROOT / "governance/source-audit-022.json").read_text())
        local = [r for r in m["entries"] if r["repository"] == "zarc-labs/OAIF"]
        for row in local + [m["candidate_source"]]:
            if (row["path"] == "tests/test_measurement_diagnostic_profiles.py"
                    and row["git_blob"] == "f14226b97cf55c4127761797daae16477a225cc1"):
                # The 2026-12-18 verification-bundle disposition work added two marker
                # comment lines above the cited executing cases (the form
                # "Verification-bundle disposition binding: executing case for
                # OAIF-REQ-CNNN (see conformance/verification_disposition.py)"); the
                # audited measurement and diagnostic checks are unchanged. Reproduce the
                # audited blob at the audit commit, then require the exact reviewed
                # successor; any other drift still fails.
                audited = subprocess.check_output([
                    "git", "-C", str(ROOT), "rev-parse",
                    row["commit"] + ":" + row["path"],
                ]).decode().strip()
                self.assertEqual(audited, row["git_blob"])
                blob = subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                ).decode().strip()
                self.assertEqual(blob, "76d16e590a7d3ab4bbb8832c186b9663863a2a9a")
                continue
            blob = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
            ).decode().strip()
            self.assertEqual(blob, row["git_blob"])
