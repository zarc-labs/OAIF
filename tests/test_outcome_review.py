"""Run shared review-only outcome fixtures using the committed Node module."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/outcome-review-01"


class OutcomeReviewTests(unittest.TestCase):
    def test_scoped_outcome_vectors(self):
        data = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        expected = {}
        for row in data["vectors"]:
            expected[row["kind"]] = expected.get(row["kind"], 0) + 1
        completed = subprocess.run(
            ["node", str(ROOT / "metamodel/check_outcome_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30
        )
        self.assertEqual(json.loads(completed.stdout), expected)

    def test_catalog_trace(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C004 (see conformance/verification_disposition.py).
        catalog = json.loads((BASE / "catalog.json").read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "registry/draft-interfaces.json").read_text(encoding="utf-8"))
        candidates = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text(encoding="utf-8"))
        self.assertIs(catalog["normative_admission"], False)
        ids = {(r["id"], r["revision"]) for r in registry["entries"]}
        self.assertLessEqual(set(catalog["requirements"]), {r["id"] for r in candidates["records"]})
        keys = set()
        for row in catalog["groups"]:
            self.assertIn((row["contract"], row["revision"]), ids)
            key = row["contract"], row["revision"], row["facet"]
            self.assertNotIn(key, keys)
            keys.add(key)
            self.assertTrue((ROOT / row["source"]).is_file())
            self.assertEqual(len(row["labels"]), len({label["label"] for label in row["labels"]}))
