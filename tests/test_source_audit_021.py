# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity checks for source audit slice 021."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceAudit021Tests(unittest.TestCase):
    def test_scope_and_links(self):
        m = json.loads((ROOT / "governance/source-audit-021.json").read_text())
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text())
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        ids = {r["id"] for r in q["records"]}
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
            self.assertTrue(row["observation"].strip())
        self.assertEqual(len(seen), 16)
        self.assertEqual(len(m["findings"]), 7)
        for f in m["findings"]:
            self.assertLessEqual(set(f["requirements"]), ids)
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(f["next"].strip())

    def test_schema_comparison_scope(self):
        m = json.loads((ROOT / "governance/source-audit-021.json").read_text())
        pairs = m["schema_comparison"]["pairs"]
        self.assertEqual(len(pairs), len({r["name"] for r in pairs}))
        for r in pairs:
            for field in ("zarc_blob", "studio_blob"):
                if r[field] is not None:
                    self.assertRegex(r[field], r"^[0-9a-f]{40}$")
            same = r["zarc_blob"] is not None and r["zarc_blob"] == r["studio_blob"]
            self.assertEqual(r["disposition"], "EXACT_BLOB_MATCH" if same else "REVIEW_REQUIRED")

    def test_local_pins(self):
        m = json.loads((ROOT / "governance/source-audit-021.json").read_text())
        for row in m["entries"]:
            if row["repository"] == "zarc-labs/OAIF":
                if (row["path"] == "metamodel/communication_review.mjs"
                        and row["git_blob"] == "c74653f6e6fc257c96d5a66f137280fcb4719e69"):
                    # The 2026-12-18 version-domain unification replaced the inline
                    # 65535 / 5-digit literals in the version grammar with the named
                    # MAX_COMPONENT and MAX_COMPONENT_DIGITS constants, documented
                    # against idl/version-domain-v1.json (OAIF-CL-VDM-001/002/004). The
                    # accepted bounds are the same values the audit read, so the audited
                    # observation stands. Reproduce the audited blob at the audit commit,
                    # then require the exact reviewed successor; any other drift fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "d03c21b2b761fc946c0743bdafaeee55712f0be9")
                    continue
                blob = subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                ).decode().strip()
                self.assertEqual(blob, row["git_blob"])
