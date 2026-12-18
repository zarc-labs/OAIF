# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Drive the stateful-service service discovery review pair in both language implementations."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.service_discovery_model import register, discover, resolve

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/service-discovery-review-01"
TRACK = ROOT / "test-vectors/d05-discovery-refusals-v1.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ServiceDiscoveryReviewTests(unittest.TestCase):
    def test_review_vectors_python(self):
        fixture = load(BASE / "vectors.json")
        expected = {"registrations": len(fixture["registrations"]),
                    "discoveryCases": len(fixture["discovery"]),
                    "resolutionCases": len(fixture["resolution"])}
        for case in fixture["registrations"]:
            rows = copy.deepcopy(case["rows"])
            got = register(rows, case["row"])
            self.assertEqual(got["status"], case["expected"]["status"], case["id"])
            if got["status"] == "REGISTERED":
                self.assertEqual(len(rows), len(case["rows"]) + 1)
            else:
                self.assertEqual(rows, case["rows"])
        for case in fixture["discovery"]:
            rows = copy.deepcopy(case["rows"])
            self.assertEqual(discover(rows, case["query"])["status"], case["expected"]["status"], case["id"])
            self.assertEqual(rows, case["rows"])
        for case in fixture["resolution"]:
            rows = copy.deepcopy(case["rows"])
            self.assertEqual(resolve(rows, case["target"])["status"], case["expected"]["status"], case["id"])
            self.assertEqual(rows, case["rows"])
        run = subprocess.run(["node", str(ROOT / "metamodel/check_service_discovery_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_track_vectors_python(self):
        fixture = load(TRACK)
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        self.assertEqual(fixture["contract"], "draft.oaif.d05-service-discovery/1")
        unknown = [c for c in fixture["discovery"] if c["expected"]["status"] == "UNKNOWN_SERVICE"]
        self.assertTrue(unknown, "mandatory unknown-service-id refusal vector missing")
        from metamodel.service_discovery_model import verify
        counts = verify(fixture)
        self.assertEqual(counts["registrations"], len(fixture["registrations"]))
        self.assertEqual(counts["discoveryCases"], len(fixture["discovery"]))
        self.assertEqual(counts["resolutionCases"], len(fixture["resolution"]))

    def test_model_scope_and_requirements(self):
        model = load(BASE / "model.json")
        candidates = load(ROOT / "requirements/draft-increment-01/candidates.json")
        self.assertEqual(model["status"], "REVIEW_ONLY")
        self.assertIs(model["normative_admission"], False)
        self.assertLessEqual(set(model["requirements"]), {r["id"] for r in candidates["records"]})
        self.assertEqual(model["gap"], "G11")
        self.assertEqual(model["source_commit"], "8b700b63491f097409cd7e05661aab4b0918aabe")


if __name__ == "__main__":
    unittest.main()