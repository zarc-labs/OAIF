# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Verify the public status site generator stays deterministic and honest."""

import json
from pathlib import Path
import tempfile
import unittest

from governance import build_status_site as site
from governance.build_review_bundle import git


class StatusSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = git(site.ROOT, "rev-parse", "HEAD").decode().strip()

    def test_deterministic_rebuild_and_artifact_derivation(self):
        facts = site.collect(site.ROOT, self.revision)
        with tempfile.TemporaryDirectory() as first_dir, \
                tempfile.TemporaryDirectory() as second_dir:
            site.build(site.ROOT, self.revision, first_dir)
            site.build(site.ROOT, self.revision, second_dir)
            self.assertEqual((Path(first_dir) / "index.html").read_bytes(),
                             (Path(second_dir) / "index.html").read_bytes())
            self.assertEqual((Path(first_dir) / "status.json").read_bytes(),
                             (Path(second_dir) / "status.json").read_bytes())
            page = (Path(first_dir) / "index.html").read_text(encoding="utf-8")
            embedded = json.loads((Path(first_dir) / "status.json").read_text())
            self.assertEqual(embedded["revision"], self.revision)
            self.assertEqual(page.count(self.revision) >= 2, True)
            # Registry entries come from the committed registry, all DRAFT.
            self.assertTrue(facts["registry_entries"])
            for entry in facts["registry_entries"]:
                self.assertEqual(entry["status"], "DRAFT")
                self.assertIn(entry["id"], page)
            self.assertFalse(facts["registry_normative_admission"])
            # Test-module inventory must be real, not an empty match.
            self.assertTrue(facts["tests"])
            for path in facts["tests"]:
                self.assertTrue(path.startswith("tests/test_") and path.endswith(".py"))
            # Honest declarations are present verbatim.
            self.assertIn("no normative specification or production release",
                          page)
            self.assertIn("NOT implemented or NOT operational", page)
            self.assertIn(facts["contract_sha256"], page)
            self.assertIn(facts["current_authority"], page)

    def test_issue_snapshot_embedding_and_validation(self):
        issues = [{"number": 2, "title": "second & <b>"}, {"number": 1, "title": "first"}]
        with tempfile.TemporaryDirectory() as directory:
            page_dir = Path(directory) / "site"
            site.build(site.ROOT, self.revision, page_dir, issues=issues)
            page = (page_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("#1", page)
            self.assertIn("second &amp; &lt;b&gt;", page)
            self.assertLess(page.index("#1"), page.index("#2"))
            snapshot = Path(directory) / "issues.json"
            snapshot.write_text(json.dumps(issues), encoding="utf-8")
            self.assertEqual(site.load_issue_snapshot(snapshot), issues)
            snapshot.write_text(json.dumps({"number": 1}), encoding="utf-8")
            with self.assertRaises(ValueError):
                site.load_issue_snapshot(snapshot)

    def test_without_issue_snapshot_site_points_to_live_tracker(self):
        with tempfile.TemporaryDirectory() as directory:
            site.build(site.ROOT, self.revision, directory)
            page = (Path(directory) / "index.html").read_text(encoding="utf-8")
            self.assertIn("github.com/zarc-labs/OAIF/issues", page)
            self.assertNotIn("snapshotted at publish time", page)

    def test_reject_non_commit_revision(self):
        with self.assertRaises(ValueError):
            site.collect(site.ROOT, "not-a-revision")


if __name__ == "__main__":
    unittest.main()