# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity of source audit slice 019, not semantic qualification."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceAudit019Tests(unittest.TestCase):
    def test_scope_and_links(self):
        m = json.loads((ROOT / "governance/source-audit-019.json").read_text())
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text())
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
        self.assertEqual(len(seen), 21)
        for f in m["findings"]:
            self.assertLessEqual(set(f["requirements"]), ids)
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(f["next"].strip())

    def test_local_pins(self):
        m = json.loads((ROOT / "governance/source-audit-019.json").read_text())
        for row in m["entries"]:
            if row["repository"] == "zarc-labs/OAIF":
                if (row["path"] == "conformance/check_numeric_native.py"
                        and row["git_blob"] == "27237059e21b46d86d73160a2ab9ae112acbc625"):
                    # The portability fix wave added explicit UTF-8 fixture
                    # reads after this audit was frozen. Reproduce the audited
                    # blob at the audit commit, then require the exact reviewed
                    # successor; any other drift still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "a0ab89302cd13f86e6e200115d272503736ff2ac")
                    continue
                if (row["path"] == "specifications/draft-common-vocabulary.md"
                        and row["git_blob"] == "d2f28d04cec903f2a7480d01fc19f70b1a843bd0"):
                    # The RFC 2119/817 keywords wave (owner-directed) added
                    # the normative-keywords section, the sole-normative-
                    # language policy and the uniform specification header
                    # block to the vocabulary draft after this audit was
                    # frozen. Reproduce the audited blob at the audit commit,
                    # then require the exact reviewed successor; any other
                    # drift still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "2cda2053c8446ecfb866bc784b99ec879086b319")
                    continue
                blob = subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                ).decode().strip()
                self.assertEqual(blob, row["git_blob"])
