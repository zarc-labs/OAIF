# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check trace inventory completeness and exact source identity, not acceptance."""
import ast
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = "requirements/draft-increment-01/"


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class TraceReconciliationReviewTests(unittest.TestCase):
    def test_all_candidate_rows_and_source_anchors(self):
        record = load("requirements/draft-increment-01/review-trace-reconciliation-029.json")
        self.assertIs(record["normative_admission"], False)
        self.assertEqual(record["scope"], "REVIEW_ONLY_NOT_FROZEN")
        raw = subprocess.check_output(["git", "ls-tree", "-r", "-z", record["source_commit"]], cwd=ROOT)
        blobs = {}
        for item in raw.split(b"\0"):
            if item:
                meta, path = item.split(b"\t", 1)
                _, kind, sha = meta.decode().split()
                if kind == "blob":
                    blobs[path.decode()] = sha
        for anchor in record["inputs"]:
            self.assertEqual(blobs[anchor["path"]], anchor["git_blob"])
        preview = load(BASE + "srs-candidate-preview-026.json")
        index = {x["requirement"]: x for x in load(BASE + "review-evidence-index.json")["rows"]}
        impact = {x["requirement"]: x for x in load(BASE + "impact-verification-review-027.json")["records"]}
        self.assertEqual(len(record["records"]), 90)
        self.assertEqual([x["requirement"] for x in record["records"]], [x["id"] for x in preview["records"]])
        for row, original in zip(record["records"], preview["records"], strict=True):
            self.assertEqual((row["target"], row["verification_id"], row["acceptance"], row["method"]),
                             (original["target"], original["verification_id"], original["acceptance"], original["method"]))
            self.assertEqual(row["verification"], "NOT_VERIFIED")
            self.assertEqual(row["independent_disposition"], "OPEN_REVIEW_REQUIRED")
            expected = {"original_case_links": original["original_case_links"],
                        "additional_partial_case_links": impact.get(row["requirement"], {}).get("new_case_links", []),
                        "related_tests": index[row["requirement"]]["related_tests"],
                        "related_design": index[row["requirement"]]["related_design"]}
            for key, prior in expected.items():
                self.assertEqual(len(row[key]), len(prior))
                for link, historical in zip(row[key], prior, strict=True):
                    self.assertEqual({k:v for k,v in link.items() if k not in ("current_blob","source_state")}, historical)
                    current = blobs.get(link["path"])
                    self.assertEqual(link["current_blob"], current)
                    self.assertEqual(link["source_state"], "ABSENT" if current is None else "UNCHANGED" if current == link["git_blob"] else "CHANGED")
            for link in row["new_review_methods"]:
                parsed = ast.parse((ROOT / link["path"]).read_text(encoding="utf-8"))
                methods = {n.name for n in ast.walk(parsed) if isinstance(n, ast.FunctionDef)}
                self.assertIn(link["method"], methods)
                self.assertEqual(link["scope"], "PARTIAL_REVIEW_ONLY")
