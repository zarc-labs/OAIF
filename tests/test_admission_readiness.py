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

    def test_project_policy_is_distinct_from_contract_admission(self):
        record = json.loads((ROOT / "governance/project-policy-decision.json").read_text())
        self.assertEqual(record["schema"], "oaif.project-policy-decision/1")
        self.assertEqual(record["status"], "APPROVED_PROJECT_DIRECTION")
        policy = record["policy"]
        self.assertEqual(policy["target_product_version"], "1.0.0")
        self.assertEqual(policy["licensing"]["eligible_new_code"], "Apache-2.0")
        self.assertEqual(policy["licensing"]["eligible_new_specifications"], "CC-BY-4.0")
        self.assertEqual(policy["contribution"], "DCO")
        self.assertEqual(policy["branch_policy"]["required_job"], "verify")
        self.assertEqual(policy["branch_policy"]["required_independent_approvals"], 1)
        self.assertFalse(policy["branch_policy"]["allow_admin_bypass"])
        execution = record["execution"]
        self.assertIs(execution["prepare_artifacts"], True)
        self.assertIs(execution["prepare_consumer_migration"], True)
        self.assertIs(execution["production_qualified"], False)
        self.assertIs(execution["publication_authorized_for_specific_revision"], False)
        self.assertIs(execution["normative_admission"], False)
        self.assertEqual(execution["current_contract_authority"], "zarc-labs/ZARC")
        self.assertIn("individual rights and normative contract admission", record["outstanding"])


if __name__ == "__main__":
    unittest.main()
