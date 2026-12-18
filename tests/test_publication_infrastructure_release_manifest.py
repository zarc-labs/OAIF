# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""publication-infrastructure review tests for the deterministic draft release manifest builder."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

from governance.build_review_bundle import ROOT, git
from governance.release_manifest import (
    SCHEMA, build_manifest, content_digest, tracked_blob_entries, verify_manifest,
)


def head_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   text=True).strip()


class ReleaseManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()

    def test_build_is_deterministic(self):
        first = build_manifest(ROOT, self.revision)
        second = build_manifest(ROOT, self.revision)
        self.assertEqual(first, second)
        self.assertTrue(first.endswith(b"\n"))
        self.assertNotIn(b"\r", first)

    def test_round_trip_verify_passes(self):
        raw = build_manifest(ROOT, self.revision)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "manifest.json"
            path.write_bytes(raw)
            report = verify_manifest(ROOT, self.revision, path.read_bytes())
        self.assertTrue(report["verified"])
        self.assertEqual(report["source_commit"], self.revision)
        self.assertEqual(report["content_digest"],
                         content_digest(tracked_blob_entries(ROOT, self.revision)))

    def test_tampered_manifest_is_rejected(self):
        raw = build_manifest(ROOT, self.revision)
        parsed = json.loads(raw.decode("utf-8"))
        parsed["files"][0]["sha256"] = "0" * 64
        tampered = (json.dumps(parsed, indent=2, sort_keys=True) + "\n").encode("utf-8")
        with self.assertRaises(ValueError):
            verify_manifest(ROOT, self.revision, tampered)

    def test_wrong_revision_is_rejected(self):
        raw = build_manifest(ROOT, self.revision)
        other = subprocess.check_output(
            ["git", "rev-parse", "HEAD~1"], cwd=ROOT, text=True).strip()
        with self.assertRaises(ValueError):
            verify_manifest(ROOT, other, raw)

    def test_invalid_commit_is_rejected(self):
        for bad in ("HEAD", "0" * 39, "", "8b700b63491f097409cd7e05661aab4b0918aabeXYZ"):
            with self.assertRaises(ValueError):
                build_manifest(ROOT, bad)

    def test_boundary_fields_stay_non_normative(self):
        parsed = json.loads(build_manifest(ROOT, self.revision).decode("utf-8"))
        self.assertEqual(parsed["schema"], SCHEMA)
        self.assertEqual(parsed["status"], "DRAFT_REVIEW_ONLY")
        self.assertFalse(parsed["normative_admission"])
        self.assertFalse(parsed["production_publication_authorized"])
        self.assertEqual(parsed["rights_clearance"], "NOT_RECORDED")
        self.assertEqual(parsed["source_authentication"], "NOT VERIFIED")

    def test_file_inventory_matches_committed_tree(self):
        parsed = json.loads(build_manifest(ROOT, self.revision).decode("utf-8"))
        tracked = sorted(p.decode("utf-8") for p in
                         git(ROOT, "ls-tree", "-r", "--name-only", "-z",
                             self.revision).split(b"\0") if p)
        self.assertEqual([row["path"] for row in parsed["files"]], tracked)
        self.assertEqual(parsed["file_count"], len(tracked))
        for row in parsed["files"]:
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(row["git_blob"], r"^[0-9a-f]{40}$")
            self.assertGreater(row["bytes"], -1)


if __name__ == "__main__":
    unittest.main()