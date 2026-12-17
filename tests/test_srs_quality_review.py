# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural SRS quality review checks, not independent qualification."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SRSQualityReviewTests(unittest.TestCase):
    def test_quality_rows(self):
        q = read(BASE + "candidates.json")
        a = read(BASE + "srs-quality-review-017.json")
        self.assertIs(a["normative_admission"], False)
        ids = {r["id"]: r for r in q["records"]}
        self.assertEqual(len(a["rows"]), len(ids))
        self.assertEqual({r["requirement"] for r in a["rows"]}, set(ids))
        for row in a["rows"]:
            self.assertEqual(row["target"], ids[row["requirement"]]["target"])
            self.assertEqual(row["disposition"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(row["finding"].strip())
        for group in a["overlap_groups"]:
            self.assertLessEqual(set(group["requirements"]), set(ids))
            self.assertEqual(group["status"], "PROPOSED_DISTINCTION_REVIEW_REQUIRED")

    def test_fixture_pins_and_identities(self):
        a = read(BASE + "srs-quality-review-017.json")
        raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-s", "-z"])
        tracked = {}
        for record in raw.split(b"\0"):
            if record:
                metadata, path = record.split(b"\t", 1)
                mode, blob, stage = metadata.split()
                self.assertEqual(stage, b"0")
                tracked[path.decode()] = blob.decode()
        self.assertEqual(tracked[BASE + "candidates.json"], a["candidate_blob"])
        seen = set()
        requirements = {r["requirement"] for r in a["rows"]}
        for link in a["case_links"]:
            self.assertIn(link["requirement"], requirements)
            key = tuple(link[k] for k in ("requirement", "path", "group", "case_id"))
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(link["evidence_state"], "NOT_VERIFIED")
            self.assertEqual(tracked[link["path"]], link["git_blob"])
            fixture = read(link["path"])
            self.assertEqual(sum(r["id"] == link["case_id"] for r in fixture[link["group"]]), 1)
            self.assertTrue(link["scope"].strip())
