# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Shared logical storage ownership review fixtures; no platform qualification."""
import copy
import json
from pathlib import Path
import subprocess
import unittest
from metamodel.storage_ownership_review import replay

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/storage-ownership-review-01"


class StorageOwnershipReviewTests(unittest.TestCase):
    def test_python_vectors(self):
        rows = json.loads((BASE / "vectors.json").read_text())["vectors"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["input"])
                actual = replay(row["input"])
                self.assertEqual(actual, row["expected"])
                self.assertEqual(row["input"], before)

    def test_js_vectors(self):
        m = json.loads((BASE / "model.json").read_text())
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_storage_ownership_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout),
                         {"vectors": m["fixture_count"], "steps": m["event_count"]})

    def test_review_scope_and_pins(self):
        m = json.loads((BASE / "model.json").read_text())
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["evidence_state"], "NOT_VERIFIED")
        rows = json.loads((BASE / "vectors.json").read_text())["vectors"]
        self.assertEqual(m["fixture_count"], len(rows))
        self.assertEqual(m["event_count"], sum(len(r["expected"].get("steps", [])) for r in rows))
        plan = json.loads((ROOT / "requirements/draft-increment-01/impact-verification-review-027.json").read_text())
        self.assertLessEqual(set(m["plans"]), {r["planned_case"]["id"] for r in plan["records"]})
        for pin in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"])
