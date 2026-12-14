"""Keep review-only OAIF admission records consistent with the candidate."""

import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = {
    "contract-rights", "public-namespace", "trademark-clearance",
    "license-and-contributor-terms", "semantic-and-compatibility-review",
    "independent-conformance", "release-authorization", "consumer-cutover",
}


class AdmissionReadinessTests(unittest.TestCase):
    def test_candidate_remains_review_only(self):
        record = json.loads((ROOT / "governance/admission-readiness.json").read_text())
        manifest = json.loads((ROOT / "candidates/0.1.0-candidate.1/manifest.json").read_text())
        self.assertEqual(record["schema"], "oaif.admission-readiness/1")
        self.assertEqual(record["candidate_version"], manifest["version"])
        self.assertEqual(record["contract_id"], manifest["contracts"][0]["id"])
        self.assertEqual(record["contract_sha256"], manifest["contracts"][0]["sha256"])
        self.assertEqual(record["current_authority"], manifest["authority"])
        self.assertEqual(manifest["authority"], "zarc-labs/ZARC")
        self.assertIs(manifest["normative_admission"], False)
        self.assertIs(record["normative_admission"], False)
        self.assertEqual(set(record["decisions"]), DECISIONS)
        for decision in record["decisions"].values():
            self.assertEqual(decision, {"state": "NOT RECORDED", "evidence": None})
        self.assertEqual(record["branch_protection"], {
            "main": "ADMINISTRATION REQUIRED",
            "pre-main": "ADMINISTRATION REQUIRED",
            "required_workflow": "Standalone review verification",
            "required_job": "verify",
        })


if __name__ == "__main__":
    unittest.main()
