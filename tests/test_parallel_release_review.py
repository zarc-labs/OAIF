# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Verify the additional review evidence without changing historical records."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ParallelReleaseReviewTests(unittest.TestCase):
    def test_srs_supplement(self):
        base = "requirements/draft-increment-01/"
        record = read(base + "review-evidence-supplement-028.json")
        self.assertFalse(record["normative_admission"])
        for row in record["inputs"]:
            blob = subprocess.check_output(["git", "rev-parse", record["source_commit"] + ":" + row["path"]], cwd=ROOT, text=True).strip()
            self.assertEqual(blob, row["git_blob"])
        preview = read(base + "srs-candidate-preview-026.json")
        conflicts = read(base + "controlled-srs-review-018.json")
        fixture = read("test-vectors/review-observation-projection-v1.json")
        self.assertEqual(record["summary"]["candidates"], len(preview["records"]))
        self.assertEqual(record["summary"]["impacted"], len(read(base + "impact-verification-review-027.json")["records"]))
        self.assertEqual(record["summary"]["proposed_wording_changes"], preview["summary"]["changed"])
        self.assertEqual(record["summary"]["conflicts"], len(conflicts["conflicts"]))
        self.assertEqual([x["id"] for x in record["conflict_review"]], [x["id"] for x in conflicts["conflicts"]])
        for item, original in zip(record["conflict_review"], conflicts["conflicts"], strict=True):
            self.assertEqual(item["requirements"], original["requirements"])
            self.assertEqual(item["state"], "OPEN_REVIEW_REQUIRED")
            self.assertEqual(item["decision"], "NOT_ACCEPTED")
            self.assertLessEqual(set(item["new_partial_case_ids"]), {v["id"] for v in fixture["vectors"]})

    def test_downstream_refresh(self):
        row = read("governance/downstream-anchor-refresh-review.json")
        self.assertFalse(row["normative_admission"])
        self.assertEqual(row["authority"], "zarc-labs/ZARC")
        old = read(row["historical_input"]["path"])
        historical = read(row["inventory_input"]["path"])
        self.assertEqual(len(row["historical_paths"]), len(historical["entries"]))
        self.assertEqual(len(row["additional_candidates"]), len(old["candidates"]))
        self.assertEqual([x["record_type"] for x in row["records"]], [x["record_type"] for x in old["records"]])
        for current, original in zip(row["historical_paths"], historical["entries"], strict=True):
            self.assertEqual((current["repository"], current["path"], current["previous_blob"]),
                             (original["repository"], original["path"], original["git_blob"]))
        for current, original in zip(row["additional_candidates"], old["candidates"], strict=True):
            self.assertEqual((current["repository"], current["path"], current["previous_blob"]),
                             (original["repository"], original["path"], original["blob"]))
        for current, original in zip(row["records"], old["records"], strict=True):
            self.assertEqual(len(current["anchors"]), len(original["anchors"]))
            self.assertEqual(current["caller_review"], "STATIC_TREE_ONLY")
            self.assertEqual(current["rights_clearance"], "NOT_RECORDED")
            for anchor, prior in zip(current["anchors"], original["anchors"], strict=True):
                self.assertEqual((anchor["repository"], anchor["path"], anchor["previous_blob"]),
                                 (prior["repository"], prior["path"], prior["blob"]))
        paths = row["historical_paths"] + row["additional_candidates"] + [a for r in row["records"] for a in r["anchors"]]
        for item in paths:
            blob = item["current_blob"]
            state = "ABSENT" if blob is None else "UNCHANGED" if blob == item["previous_blob"] else "CHANGED"
            self.assertEqual(item["state"], state)
            if blob is not None:
                self.assertRegex(blob, r"^[0-9a-f]{40}$")
