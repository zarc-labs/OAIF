"""Contract-only release record invariants."""
import json
import unittest
from pathlib import Path

import oaif

ROOT = Path(__file__).resolve().parents[1]


class ContractRelease(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / "governance/release-gates.json").read_text())

    def test_release_record_is_contract_only(self):
        self.assertEqual(self.document["format"], "oaif.contract-release/1")
        self.assertEqual(self.document["candidate_version"], oaif.__version__)
        self.assertEqual(self.document["status"], "CONTRACT_REVIEW_CANDIDATE")
        self.assertEqual(set(self.document["gates"]), {
            "contract_conformance", "binding_catalog_integrity",
            "requirements_traceability", "design_baseline_freeze",
        })

    def test_required_evidence_exists(self):
        for path in self.document["evidence"].values():
            self.assertTrue((ROOT / path).is_file(), path)

    def test_external_qualification_is_not_a_gate(self):
        excluded = json.loads((ROOT / "governance/production-readiness.json").read_text())["excluded_checks"]
        for name in ("independent_review", "rights_clearance", "external_interoperability",
                     "native_binding_support", "production_release_authorization"):
            self.assertIn(name, excluded)

    def test_version_authority(self):
        self.assertEqual((ROOT / "VERSION").read_text().strip(), oaif.__version__)


if __name__ == "__main__":
    unittest.main()
