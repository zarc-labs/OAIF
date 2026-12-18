"""Review-only compatibility and composition checks."""
import json
from pathlib import Path
import subprocess
import unittest
from dataclasses import asdict
from conformance.negotiated import negotiate

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/compatibility-review-01"


class CompatibilityReviewTests(unittest.TestCase):
    def test_js_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C009, OAIF-REQ-C080, OAIF-REQ-C088 (see conformance/verification_disposition.py).
        f = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        expected = {"compositions": len(f["compositions"]),
                    "negotiations": len(f["negotiations"]),
                    "registryRefusals": len(f["registries"])}
        run = subprocess.run(["node", str(ROOT / "metamodel/check_compatibility_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_existing_negotiation_comparison(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C009, OAIF-REQ-C021 (see conformance/verification_disposition.py).
        f = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        for case in f["negotiations"]:
            # The existing helper receives an already constructed pin map.
            # Duplicate pin rows are refused by the new wrapper, not by that helper.
            if case["id"] == "duplicate_pins":
                continue
            pins = {(p["contract"], p["revision"]): p["digest"] for p in case["pins"]}
            status, context = negotiate(case["left"], case["right"], pins)
            actual = {"status": status}
            if context is not None:
                actual["context"] = asdict(context)
                actual["context"]["features"] = list(context.features)
            self.assertEqual(actual, case["expected"], case["id"])

    def test_candidate_profiles_preserved(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C008, OAIF-REQ-C088 (see conformance/verification_disposition.py).
        m = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        f = json.loads((ROOT / "requirements/draft-increment-01/profile-families.json").read_text(encoding="utf-8"))
        self.assertIs(m["normative_admission"], False)
        self.assertEqual({p["id"] for p in m["profiles"]}, {p["id"] for p in f["profiles"]})
        for p in m["profiles"]:
            source = next(x for x in f["profiles"] if x["id"] == p["id"])
            self.assertEqual([x["id"] for x in p["dependencies"]], source["proposed_semantic_dependencies"])
