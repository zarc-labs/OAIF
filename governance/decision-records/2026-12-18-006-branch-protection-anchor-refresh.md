# 2026-12-18-006 — Owner-approved refresh of the `branch_protection` anchor in `governance/admission-readiness.json`

```json
{
  "schema": "oaif.branch-protection-anchor-refresh-decision/1",
  "record": "governance/decision-records/2026-12-18-006-branch-protection-anchor-refresh.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the refresh described below is in force as a pin exception and a measurement record; it admits nothing normative, authorizes no publication, cuts no tag and closes no admission gate",
  "record_type": "DECISION",
  "authorizes": false,
  "normative_admission": false,
  "production_publication_authorized": false,
  "closes_admission_decisions": 0,
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_ANCHOR_REFRESH_2026-12-18",
    "authority": "Owner directives of 2026-12-18 (chat), quoted verbatim and unrepaired: \"Drisya, code owner, is approving everything and continue and do all the needfull to prepare for release 1.0.0\" [sic, verbatim] and \"Merge everything to main and clean everything. Dont loose any changes. I dont want any draft concept. If some authorization needed, just giving you all recommended authorization\" [sic, verbatim]. The specific item is issue zarc-labs/OAIF#204, which record 002 stopped-and-reported rather than executing. This record is the owner-approved anchor regeneration that issue #204 names as the only admissible route; it is a delegated-authorisation record, not a human code review.",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule and the pattern of records 001 through 005",
    "identity_note": "the commit landing this record is authored with the agent identity ZARC Labs Agent <52220055+NewtonRedRing@users.noreply.github.com>; the owner authority is the two quoted sentences above, not the commit identity. No human reviewer is asserted, and an AI-authored record cannot satisfy the independent human review that gate 5 of governance/admission-readiness.json requires.",
    "measurement_mode": "read-only before the edit: gh api GET repos/zarc-labs/OAIF/branches/{main,pre-main}/protection, workflow source inspection, and git ls-files / git show / git hash-object pin measurement. The only writes are the file edits enumerated in refreshed_artifacts."
  },
  "owner_authorization": {
    "issue": "zarc-labs/OAIF#204",
    "blocker_recorded_by": "governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md stop_and_report",
    "route_required_by_the_gate": "owner-approved regeneration of the release-scope anchor, because editing the file without declaring a successor would require weakening tests/test_semantic_release_scope.py or rewriting a pinned release-scope artifact",
    "forbidden_alternatives_not_taken": [
      "deleting governance/admission-readiness.json from the anchors of governance/semantic-release-scope-review.json, which would make the path an unpinned CONTROLLED EVIDENCE row and redden tests/test_local_tree_disposition_semantics.py",
      "relaxing the reference-commit byte comparison in tests/test_semantic_release_scope.py::check_pin to a weaker or conditional form",
      "rewriting the historical pins in requirements/draft-increment-01/review-evidence-index.json, whose rows are evidence of what was reviewed at that register's own source_commit"
    ]
  },
  "live_measurement": {
    "measured_on": "2026-12-18",
    "measured_at_revision": "b3d62678a70b1589c48d2025b0766f90a217158f",
    "method": "gh api repos/zarc-labs/OAIF/branches/main/protection and gh api repos/zarc-labs/OAIF/branches/pre-main/protection",
    "main": {
      "required_status_contexts": ["Required consolidated verification verdict"],
      "strict_status_checks": true,
      "required_approving_review_count": 1,
      "require_code_owner_reviews": true,
      "dismiss_stale_reviews": true,
      "require_last_push_approval": false,
      "required_conversation_resolution": true,
      "allow_force_pushes": false,
      "allow_deletions": false,
      "required_signatures": false,
      "enforce_admins": false,
      "lock_branch": false,
      "block_creations": false,
      "required_linear_history": false
    },
    "pre_main": {
      "required_status_contexts": ["Required consolidated verification verdict"],
      "strict_status_checks": true,
      "required_approving_review_count": 1,
      "require_code_owner_reviews": true,
      "dismiss_stale_reviews": true,
      "require_last_push_approval": false,
      "required_conversation_resolution": true,
      "allow_force_pushes": false,
      "allow_deletions": false,
      "required_signatures": false,
      "enforce_admins": false,
      "lock_branch": false,
      "block_creations": false,
      "required_linear_history": false
    },
    "branches_identical": true,
    "correction_to_the_prior_read": "record 005 corrected the API-shape error (the payload key is required_pull_request_reviews, not required_pull_request) but left governance/admission-readiness.json unrefreshed; this record carries that correction into the pinned record.",
    "rulesets": "no ruleset supplements the classic protection on either branch",
    "verdict_job": "jobs.verdict with name \"Required consolidated verification verdict\" in .github/workflows/standalone-review.yml (workflow name \"Standalone review verification\"); it needs exactly terminology, verify, platform-macos and platform-windows and fails unless all four report success",
    "why_the_prior_value_was_wrong": "\"ADMINISTRATION REQUIRED\" described the pre-enforcement state captured at the release-scope reference commit. Enforcement was applied on 2026-12-17 and independently read back on 2026-12-18 by governance/branch-protection-enforcement.json, so the pinned record disagreed with the register the authority index names authoritative for branch_protection_state."
  },
  "pin_refresh": {
    "anchor": "governance/admission-readiness.json",
    "field": "branch_protection",
    "reference_commit": "f334a15e3fb27dc35533535b88f74b5387db7a1f",
    "reference_pin": "3ad1c0c34bca155f97ead4cb216c41d5fdcebff5",
    "successor_blob": "f247fc028a424c97dcf0f7a9d49638d3ed2861d1",
    "successor_bytes": 2715,
    "mechanism": "declared successor exception in tests/test_semantic_release_scope.py::check_pin, selected by the exact (path, reference_pin) pair and validated against this record: the successor blob must equal the HEAD bytes, and every top-level key other than branch_protection must remain byte-identical to the reference-commit object",
    "allowed_difference": "only the branch_protection object differs; its keys must equal exactly the set recorded here and the decisions, candidate_version, contract identity, current_authority and normative_admission fields must be unchanged",
    "admitted_key_set": ["limitation", "main", "measured", "measured_on", "measurement_source", "pre-main", "refresh_record", "required_context", "required_job", "required_workflow"],
    "admitted_values": {
      "main": "ENFORCED EXCEPT ADMINISTRATOR BYPASS",
      "pre-main": "ENFORCED EXCEPT ADMINISTRATOR BYPASS",
      "required_job": "verdict"
    },
    "registers_retaining_the_historical_pin": [
      "governance/semantic-release-scope-review.json anchors: unchanged at 3ad1c0c34bca155f97ead4cb216c41d5fdcebff5, because check_pin reproduces the pin from the reference-commit object",
      "requirements/draft-increment-01/review-evidence-index.json: the seven related_design git_blob rows stay 3ad1c0c3 and are carried forward through REVIEWED_SUCCESSORS in tests/test_consolidated_evidence.py, which reproduces the pin at that register's own source_commit before requiring the successor",
      "requirements/draft-increment-01/review-trace-reconciliation-029.json: unchanged, because its fourteen rows resolve against that record's own source_commit tree rather than HEAD",
      "governance/2026-12-16-exact-main-review-register.json: unchanged, because its input anchor is anchored at its own source_commit and tests/test_local_tree_disposition_semantics.py accepts a digest that the path has ever held",
      "governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md and 2026-12-18-005-post-promotion-release-surface-evidence.md: byte-unchanged, because they record what was true and stopped-and-reported when written"
    ]
  },
  "refreshed_artifacts": [
    "governance/admission-readiness.json",
    "governance/decision-records/2026-12-18-006-branch-protection-anchor-refresh.md",
    "governance/decision-records/index.md",
    "governance/branch-protection-enforcement.json",
    "governance/authority-index.json",
    "governance/local-tree-disposition.json",
    "governance/full-tree-audit-evidence-2026-12-17.json",
    "tests/test_admission_readiness.py",
    "tests/test_consolidated_evidence.py",
    "tests/test_semantic_release_scope.py",
    "governance/build_status_site.py",
    "CHANGELOG.md",
    "GOVERNANCE.md"
  ],
  "residual_staleness": {
    "governance/project-policy-decision.json": "policy.branch_policy.required_job still reads \"verify\" while the required context is produced by jobs.verdict. That file is itself a release-scope anchor with its own owner-approved successor chain (reference pin d45b55dd4ebaacda23e9d80978368f9eef213882, admitted successor ef17a66aea4815f6237a904bb613822241308108) and tests/test_admission_readiness.py:59 asserts the \"verify\" value. Changing it needs a second declared anchor successor and is therefore left open rather than folded into this refresh.",
    "enforce_admins": "false on both branches, so the platform still permits an administrator to merge without the review or the verdict; the refreshed value is worded to state that limit rather than to claim full enforcement."
  },
  "not_claimed": [
    "no normative admission: normative_admission stays false in every record touched here",
    "no admission decision is recorded: all eight decisions in this file remain NOT RECORDED",
    "no tag, release, branch ref, protection setting or Pages state is written by this record",
    "no certification, conformance, product acceptance or independent assessment is asserted",
    "a green consolidated verdict is not evidence of admission; the verdict job itself prints that the run asserts no normative admission and no product acceptance"
  ]
}
```

## What this record does

It executes the one route that issue zarc-labs/OAIF#204 named as admissible: refresh the
`branch_protection` object inside the digest-pinned
`governance/admission-readiness.json` **and** declare the resulting blob as an
owner-approved successor pin, so the gate that previously forbade the edit now
validates it instead of merely rejecting drift.

Before this change the record asserted a state that two other artifacts in the same
repository contradicted. `governance/branch-protection-enforcement.json` — the
register `governance/authority-index.json` names authoritative for
`branch_protection_state` — recorded enforcement applied 2026-12-17 and read back
2026-12-18, and it carried a `do-not-refresh` decision naming
`governance/admission-readiness.json` as stale. The published status site reproduced
both facts side by side and explained the disagreement as an unrefreshed pin. That
explanation was honest, and it is now retired.

## Why the historical pins stay

`3ad1c0c34bca155f97ead4cb216c41d5fdcebff5` is not overwritten anywhere it functions as
history. The release-scope register keeps it because `check_pin` reproduces the pin
from the reference-commit object and then requires the declared successor at HEAD; the
requirements evidence index keeps it because its rows are evidence of the bytes that
were reviewed at that register's own `source_commit`, and the admitted route there is
`REVIEWED_SUCCESSORS`, which reproduces the historical blob at that commit before
requiring the successor. Records 002 and 005 are byte-unchanged for the same reason:
they record what was known and what was stopped at the time of writing.

## Verification

The gate that blocked the edit is the gate that now proves it. Both assertions are
positive controls, not absences:

- `tests/test_semantic_release_scope.py` reproduces `blob(3ad1c0c3)` for the reference
  commit, requires HEAD bytes to hash to
  `f247fc028a424c97dcf0f7a9d49638d3ed2861d1`, requires the `branch_protection` key set
  to equal this record's `admitted_key_set`, and requires every other top-level key to
  be byte-identical to the reference-commit object.
- `tests/test_admission_readiness.py` asserts the refreshed dictionary field by field
  against the values recorded above.
- `tests/test_consolidated_evidence.py` carries the seven historical rows through the
  successor table.
- `governance/build_status_site.py` no longer narrates a stale pin that does not exist;
  the readiness section states the measured value, the `measured_on` date and the
  `enforce_admins` limitation, and the site is republished from the promoted tip.
