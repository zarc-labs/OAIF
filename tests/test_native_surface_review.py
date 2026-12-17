# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Consistency of the reviewed native surface increment, not ABI conformance."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "governance"


class NativeSurfaceReviewTests(unittest.TestCase):
    def test_scoped_review_has_matching_inventory_and_no_admission(self):
        review = json.loads((ROOT / "native-surface-review-increment.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "initial-surface-review.json").read_text(encoding="utf-8"))
        by_path = {row["path"]: row for row in inventory["rows"]}
        self.assertEqual(review["schema"], "oaif.native-surface-review/1")
        self.assertEqual(review["status"], "REVIEW_INPUT")
        self.assertEqual(review["source"]["repository"], "zarc-labs/ZARC")
        self.assertRegex(review["source"]["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(review["source"]["inventory_revision"], inventory["source_revisions"]["ZARC"])
        self.assertEqual(review["rights_basis"]["license"], "MIT")
        self.assertEqual(review["rights_basis"]["normative_approval"], "NOT_RECORDED")
        records = review["records"]
        self.assertEqual(len(records), 4)
        self.assertEqual(len({row["path"] for row in records}), len(records))
        for row in records:
            original = by_path[row["path"]]
            self.assertEqual(original["git_blob"], row["git_blob"])
            self.assertEqual(original["disposition"], "PRODUCT_SDK_INSTALL_SURFACE_REVIEW")
            self.assertEqual(row["install_list"], original["install_list"])
            self.assertIn(row["classification"], {"PORTABLE_SEMANTIC_CANDIDATE",
                                                  "SEMANTIC_CANDIDATE_WITH_PRODUCT_STATE"})
            for field in ("semantic_scope", "product_boundary", "required_review", "trace"):
                self.assertTrue(row[field], field)
            self.assertRegex(row["test"]["git_blob"], r"^[0-9a-f]{40}$")
            self.assertIs(row["abi_admission"], False)
            self.assertIs(row["normative_admission"], False)
            self.assertEqual(row["test_execution"], "NOT_RUN_IN_THIS_REVIEW")
        self.assertEqual(review["shared_dependency"]["git_blob"],
                         by_path[review["shared_dependency"]["path"]]["git_blob"])


if __name__ == "__main__":
    unittest.main()
