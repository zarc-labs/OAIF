"""Keep review-only OAIF admission records consistent with the candidate."""

import json
import subprocess
import sys
from pathlib import Path
import unittest

from governance.build_review_bundle import git, sha256
from governance.release_readiness import RECORDS, admission_matrix, build_report

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = {
    "contract-rights", "public-namespace", "trademark-clearance",
    "license-and-contributor-terms", "semantic-and-compatibility-review",
    "independent-conformance", "release-authorization", "consumer-cutover",
}


class AdmissionReadinessTests(unittest.TestCase):
    def test_candidate_remains_review_only(self):
        record = json.loads((ROOT / "governance/admission-readiness.json")
                            .read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "candidates/0.1.0-candidate.1/manifest.json")
                              .read_text(encoding="utf-8"))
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
        protection = record["branch_protection"]
        # Branch protection was measured directly on 2026-12-18 through the
        # GitHub branch-protection REST API. The record carries the measured
        # state; an unverified placeholder must never return.
        for branch in ("main", "pre-main"):
            self.assertEqual(
                protection[branch], "ENFORCED EXCEPT ADMINISTRATOR BYPASS",
                f"{branch} reverted to an unverified branch-protection placeholder")
            self.assertNotIn("ADMINISTRATION REQUIRED", json.dumps(protection),
                             "branch_protection must not regress to the "
                             "pre-verification ADMINISTRATION REQUIRED placeholder")
        self.assertEqual(protection["required_workflow"], "Standalone review verification")
        self.assertEqual(protection["required_context"],
                         "Required consolidated verification verdict")
        self.assertEqual(protection["required_job"], "verdict")
        self.assertEqual(protection["measurement_source"],
                         "GitHub branch-protection REST API")
        self.assertRegex(protection["measured_on"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertIs(protection["enforce_admins"], False)
        self.assertIs(protection["administrator_can_bypass"], True)
        measured = protection["measured"]
        self.assertEqual(measured["required_status_checks_contexts"],
                         ["Required consolidated verification verdict"])
        self.assertIs(measured["required_status_checks_strict"], True)
        self.assertEqual(measured["required_approving_review_count"], 1)
        self.assertIs(measured["dismiss_stale_reviews"], True)
        self.assertIs(measured["require_code_owner_reviews"], True)
        self.assertIs(measured["require_last_push_approval"], False)
        self.assertIs(measured["required_conversation_resolution"], True)
        self.assertIs(measured["allow_force_pushes"], False)
        self.assertIs(measured["allow_deletions"], False)
        self.assertIs(measured["required_signatures"], False)
        self.assertIs(measured["required_linear_history"], False)
        self.assertIs(measured["enforce_admins"], False)
        self.assertIn("administrator", protection["limitation"].lower())
        # The recorded required context must be a real job name in the recorded
        # workflow, otherwise the protection record claims an unverifiable gate.
        workflow = (ROOT / ".github/workflows/standalone-review.yml").read_text(
            encoding="utf-8")
        self.assertIn("name: Standalone review verification", workflow)
        self.assertIn("name: Required consolidated verification verdict", workflow)
        self.assertIn("  verdict:", workflow)
        # require_code_owner_reviews is only operative because a CODEOWNERS file
        # exists; without one the setting is inert, not an extra approval gate.
        self.assertTrue((ROOT / protection["codeowners_file"]).exists())
        # The enforcement record is the same on both protected refs.
        self.assertEqual(protection["main"], protection["pre-main"])

    def test_project_policy_is_distinct_from_contract_admission(self):
        record = json.loads((ROOT / "governance/project-policy-decision.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(record["schema"], "oaif.project-policy-decision/1")
        self.assertEqual(record["status"], "APPROVED_PROJECT_DIRECTION")
        policy = record["policy"]
        self.assertEqual(policy["target_product_version"], "1.0.0")
        self.assertEqual(policy["licensing"]["eligible_new_code"], "Apache-2.0")
        self.assertEqual(policy["licensing"]["eligible_new_specifications"], "Apache-2.0")
        amendment = json.loads((ROOT / "governance/licensing-policy-amendment.json")
                               .read_text(encoding="utf-8"))
        self.assertEqual(amendment["licensing"]["eligible_new_specifications"], "Apache-2.0")
        self.assertEqual(record["licensing_amendment"]["prior_decision_blob"], amendment["supersedes"]["blob"])
        self.assertEqual(record["licensing_amendment"]["prior_decision_commit"], amendment["supersedes"]["revision"])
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


    def test_exact_revision_preflight_covers_all_review_inputs(self):
        revision = git(ROOT, "rev-parse", "HEAD").decode().strip()
        report = build_report(ROOT, revision)
        self.assertEqual(report, build_report(ROOT, revision))
        self.assertEqual(report["source_commit"], revision)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["production_publication_authorized"])
        self.assertEqual(report["summary"]["normative_admitted"], 0)
        self.assertEqual(report["summary"]["rights_cleared"], 0)
        inventory = json.loads(git(ROOT, "show", f"{revision}:{RECORDS[0]}"))
        self.assertEqual(report["summary"]["by_category"], inventory["counts"])
        self.assertEqual(len(report["admission_matrix"]), len(inventory["entries"]))
        for row in report["admission_matrix"]:
            self.assertFalse(row["normative_admission"])
            self.assertTrue(row["required_actions"])
        for path in RECORDS:
            self.assertEqual(report["record_sha256"][path],
                             sha256(git(ROOT, "show", f"{revision}:{path}")))

    def test_release_preflight_refuses_inconsistent_surface_records(self):
        inventory, census, surface = (
            json.loads((ROOT / path).read_bytes()) for path in RECORDS[:3]
        )
        surface["rows"][0]["normative_admission"] = True
        with self.assertRaisesRegex(ValueError, "surface identity or admission mismatch"):
            admission_matrix(inventory, census, surface)

    def test_surface_review_rejects_unknown_or_incompatible_classification(self):
        inventory, census, surface = (
            json.loads((ROOT / path).read_bytes()) for path in RECORDS[:3]
        )
        for replacement in ("APPROVED", "PRODUCT_SDK_INSTALL_SURFACE_REVIEW"):
            with self.subTest(disposition=replacement):
                candidate = json.loads(json.dumps(surface))
                row = candidate["rows"][0]
                previous = row["disposition"]
                row["disposition"] = replacement
                candidate["counts"][previous] -= 1
                candidate["counts"][replacement] = candidate["counts"].get(replacement, 0) + 1
                with self.assertRaisesRegex(ValueError, "surface disposition incompatible"):
                    admission_matrix(inventory, census, candidate)

    def test_surface_review_refuses_malformed_metadata(self):
        inventory, census, surface = (
            json.loads((ROOT / path).read_bytes()) for path in RECORDS[:3]
        )
        for field, value, message in (
            ("caller_review", "COMPLETE", "unknown surface caller review"),
            ("declared_studio_consumers", "contracts/contract-package.mjs", "invalid declared consumer paths"),
            ("declared_studio_consumers", ["contracts/a.mjs", "contracts/a.mjs"], "invalid declared consumer paths"),
            ("path", [], "invalid surface path identity"),
        ):
            with self.subTest(field=field, value=value):
                candidate = json.loads(json.dumps(surface))
                candidate["rows"][0][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    admission_matrix(inventory, census, candidate)
        candidate = json.loads(json.dumps(surface))
        candidate["format"] = "unknown"
        with self.assertRaisesRegex(ValueError, "surface review status or revision mismatch"):
            admission_matrix(inventory, census, candidate)
        candidate = json.loads(json.dumps(surface))
        candidate["counts"]["CURRENT_SHARED_SCHEMA_REVIEW"] = True
        with self.assertRaisesRegex(ValueError, "surface review inventory or counts mismatch"):
            admission_matrix(inventory, census, candidate)

    def test_release_preflight_reports_blocked_exit_status(self):
        revision = git(ROOT, "rev-parse", "HEAD").decode().strip()
        run = subprocess.run(
            [sys.executable, "-m", "governance.release_readiness",
             "--commit", revision, "--require-production"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(json.loads(run.stdout)["status"], "BLOCKED")
        with self.assertRaisesRegex(ValueError, "exact commit ID"):
            build_report(ROOT, "HEAD")


if __name__ == "__main__":
    unittest.main()
