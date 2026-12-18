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
        self.assertEqual(record["branch_protection"], {
            "main": "ENFORCED EXCEPT ADMINISTRATOR BYPASS",
            "pre-main": "ENFORCED EXCEPT ADMINISTRATOR BYPASS",
            "required_workflow": "Standalone review verification",
            "required_job": "verdict",
            "required_context": "Required consolidated verification verdict",
            "measured_on": "2026-12-18",
            "measurement_source": ("GET /repos/zarc-labs/OAIF/branches/main/protection "
                                   "and /branches/pre-main/protection at revision "
                                   "b3d62678a70b1589c48d2025b0766f90a217158f"),
            "measured": {
                "required_status_contexts": ["Required consolidated verification verdict"],
                "strict_status_checks": True,
                "required_approving_review_count": 1,
                "require_code_owner_reviews": True,
                "dismiss_stale_reviews": True,
                "require_last_push_approval": False,
                "required_conversation_resolution": True,
                "allow_force_pushes": False,
                "allow_deletions": False,
                "required_signatures": False,
                "enforce_admins": False,
                "verdict_job_inventory": ["terminology", "verify", "platform-macos",
                                          "platform-windows"],
            },
            "limitation": ("enforce_admins is false on both refs, so a repository "
                           "administrator can still merge without the required review or "
                           "verdict; the value above is therefore stated short of "
                           "administrator bypass. Every measured field is identical on "
                           "the two branches. No commit-signature requirement is "
                           "claimed, and a green verdict records only that the four "
                           "consolidated verification jobs succeeded: it admits nothing "
                           "normative and asserts no product acceptance."),
            "refresh_record": ("governance/decision-records/"
                               "2026-12-18-006-branch-protection-anchor-refresh.md"),
        })
        # The refreshed value is tied to the workflow that produces the required
        # context, so the record cannot survive a rename of the gating job.
        workflow = (ROOT / ".github/workflows/standalone-review.yml").read_text(
            encoding="utf-8")
        self.assertIn("name: Standalone review verification", workflow)
        self.assertIn("  verdict:\n    name: Required consolidated verification verdict",
                      workflow)
        # The pre-enforcement wording is gone from the record, not merely superseded.
        self.assertNotIn("ADMINISTRATION REQUIRED", json.dumps(record))
        # The refresh moved one object only; the eight admission decisions stay unmet.
        self.assertEqual(len(record), 8)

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
