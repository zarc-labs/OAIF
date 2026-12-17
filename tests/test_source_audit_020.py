# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity checks for source audit slice 020."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceAudit020Tests(unittest.TestCase):
    def test_scope_and_links(self):
        m = json.loads((ROOT / "governance/source-audit-020.json").read_text())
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
        self.assertEqual(len(seen), 17)
        self.assertEqual(sum(r["coverage"] == "SELECTED_SECTIONS" for r in m["entries"]), 2)
        self.assertEqual(len(m["findings"]), 7)
        for f in m["findings"]:
            self.assertLessEqual(set(f["requirements"]), ids)
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(f["next"].strip())

    def test_local_pins(self):
        m = json.loads((ROOT / "governance/source-audit-020.json").read_text())
        for row in m["entries"]:
            if row["repository"] == "zarc-labs/OAIF":
                blob = subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                ).decode().strip()
                self.assertEqual(blob, row["git_blob"])
