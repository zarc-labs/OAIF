"""Run the synthetic communication review scenarios."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/communication-review-01"


class CommunicationReviewTests(unittest.TestCase):
    def test_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C023, OAIF-REQ-C024, OAIF-REQ-C085, OAIF-REQ-C086, OAIF-REQ-C087 (see conformance/verification_disposition.py).
        f = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        expected = {"subscriptionSteps": sum(len(x["steps"]) for x in f["subscriptions"]),
                    "requestSteps": sum(len(x["steps"]) for x in f["requests"]),
                    "discoveryCases": len(f["discovery"]),
                    "invalidInitializations": len(f["invalidInitializations"])}
        run = subprocess.run(["node", str(ROOT / "metamodel/check_communication_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_trace_and_scope(self):
        m = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        c = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text(encoding="utf-8"))
        self.assertIs(m["normative_admission"], False)
        self.assertLessEqual(set(m["requirements"]), {r["id"] for r in c["records"]})
        self.assertEqual(m["gap"], "G11")
