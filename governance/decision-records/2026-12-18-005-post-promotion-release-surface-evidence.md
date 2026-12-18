# 2026-12-18-005 — Post-promotion release-surface evidence and the open candidate-revision question

```json
{
  "schema": "oaif.post-promotion-release-surface-evidence/1",
  "record": "governance/decision-records/2026-12-18-005-post-promotion-release-surface-evidence.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the measurements below are recorded; this record authorizes nothing, admits nothing, qualifies nothing, cuts no tag and publishes nothing",
  "record_type": "EVIDENCE",
  "authorizes": false,
  "normative_admission": false,
  "production_publication_authorized": false,
  "release_act_authorized": false,
  "release_act_authorized_meaning": "record 003 is the only release-act authorization in this estate and it authorizes exactly one tag, one Release and one status-site publish; that act was executed and is spent (record 004). Nothing in this record extends, renews or duplicates it.",
  "second_tag_cut": false,
  "second_tag_authorized": false,
  "candidate_revision_decision": "OPEN_OWNER_DECISION",
  "measured_at_revision": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
  "measured_at_tree": "ae9a3dbeb28add6a12b16a432e4adf9828ac9032",
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_POST_PROMOTION_EVIDENCE_2026-12-18",
    "authority": "Owner directives of 2026-12-18 (chat), quoted verbatim and unrepaired. Release-act authorization, verbatim: \"Go ahead — authorise the release act: fix the stale tag wording, land wave 1 on pre-main, then cut the 1.0.0 engineering/conformance candidate tag with the staged artifacts.\" Broader delegation, verbatim: \"I am autherizing everything and you can take recommneded decisions on behalf of me\" [sic, verbatim]. Standing integration and build-direction constraints, verbatim: \"Every issue must be fixed and pre-intergrate to pre-main. Dont build locally. First implement all fixes.\" and \"Dont try to build locally — let GitHub Actions take care of the build\". This record is EVIDENCE produced under that delegation; it is not itself an authorization, it authorizes no release act and admits nothing. Executed by a delegated agent; no human identity is recorded here and none was supplied.",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule and the pattern of records 001, 002, 003 and 004",
    "identity_note": "the commit this record lands under is signed with the agent identity ZARC Labs Agent <52220055+NewtonRedRing@users.noreply.github.com> and the PR is opened from that account; the owner authority is the four quoted sentences above, not the commit identity. No human approver is asserted anywhere in this file, and the agent cannot supply the independent human review that gate 5 of governance/admission-readiness.json requires.",
    "measurement_mode": "read-only: gh api GETs, git ls-remote, git diff/log/ls-tree against the fetched remote tips, curl of the published Pages site, and one downloaded CI artifact. No ref, protection setting, release, asset, tag or Pages state was written by this record."
  },
  "run_hygiene": "every run id cited below was re-read on the remote as status=completed with a job-level conclusion before this record was written; no queued or in-flight run is cited as verification anywhere in this file",
  "promotion_proof": {
    "main_tip": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
    "pre_main_tip": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
    "equal": true,
    "reads": [
      "gh api repos/zarc-labs/OAIF/git/refs/heads/main -> 3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "gh api repos/zarc-labs/OAIF/git/refs/heads/pre-main -> 3f0c8b143b5e9932f11e6464c09ee2936f712ba8"
    ],
    "reported_method": "server-side fast-forward of refs/heads/main via PATCH git/refs/heads/main with force=false from the pre-promotion tip 137acf3e48909e7358d67c39a6dcac450829040c",
    "ancestry_remeasured": "gh api repos/zarc-labs/OAIF/compare/137acf3e48909e7358d67c39a6dcac450829040c...3f0c8b143b5e9932f11e6464c09ee2936f712ba8 -> status=ahead, ahead_by=22, behind_by=0, total_commits=22. A non-zero behind_by would have made a fast-forward impossible, so the comparison is the surviving proof that the promotion discarded nothing.",
    "local_reflog_corroboration": "refs/remotes/origin/main@{1} 137acf3 -> @{0} 3f0c8b1 is recorded as a fast-forward in this clone's remote-tracking reflog; the PATCH request itself is not retrievable after the fact, so the FF character is corroborated by ancestry plus reflog rather than by the API call",
    "delete_branch_on_merge": "pre-main survives the promotion; it still exists as an independent ref at the same tip"
  },
  "released_candidate_remeasured": {
    "tag": "v1.0.0",
    "tag_object_sha": "3ddcf0054d429db7dd034725ee8e94c7d607147b",
    "peeled_commit": "234a1cda7b0d42c626701588124e78bac6c4bc66",
    "moved_since_record_004": false,
    "reads": [
      "git ls-remote --tags origin -> refs/tags/v1.0.0 3ddcf0054d429db7dd034725ee8e94c7d607147b and refs/tags/v1.0.0^{} 234a1cda7b0d42c626701588124e78bac6c4bc66",
      "git ls-remote --tags origin | wc -l -> 13 lines; the release-shaped filter matches 2 of them (the tag object and its peeled commit); gh api repos/zarc-labs/OAIF/tags -> 12 tags",
      "gh api repos/zarc-labs/OAIF/releases -> [\"v1.0.0\"], i.e. one release"
    ],
    "release": {
      "id": 488208468,
      "tag_name": "v1.0.0",
      "target_commitish": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "draft": false,
      "prerelease": true,
      "published_at": "2026-12-18T16:59:55Z",
      "assets_count": 7,
      "assets_all_state_uploaded": true,
      "assets_with_sha256_digest": 7,
      "asset_measurement": "gh api repos/zarc-labs/OAIF/releases/488208468/assets -> oaif-release-manifest.json 145089 B, oaif-release-manifest.provenance.json 1360 B, oaif-release-sbom.spdx.json 451271 B, publication-checklist-report.json 2709 B, publication-checklist.json 344 B, release-readiness.json 138613 B, SHA256SUMS 573 B; every asset state=uploaded and carries a sha256: digest",
      "attached_manifest_re_read": "the manifest downloaded from the Release itself reports schema oaif.release-manifest/1, status DRAFT_REVIEW_ONLY, source_commit 234a1cda7b0d42c626701588124e78bac6c4bc66, source_tree d84433dd8fb2cc293eb0ae29562f5a9b59cb697b, content_digest 24c6a38ef2a8438f328e278763e0ee4b1447696590218e3637e7230170d5abdc, file_count 609, normative_admission false, production_publication_authorized false, rights_clearance NOT_RECORDED, source_authentication NOT VERIFIED"
    }
  },
  "green_runs_at_promoted_tip": {
    "main_verification_run": {
      "id": "50369697624",
      "workflow": "Standalone review verification (.github/workflows/standalone-review.yml)",
      "event": "push",
      "head_branch": "main",
      "head_sha": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "status": "completed",
      "conclusion": "success",
      "jobs_all_success": true,
      "job_count": 6,
      "jobs": [
        {"id": "155393048571", "name": "verify", "conclusion": "success"},
        {"id": "155393048569", "name": "terminology", "conclusion": "success"},
        {"id": "155393048492", "name": "Native review build and installed consumers on Windows (coverage only)", "conclusion": "success"},
        {"id": "155393047938", "name": "Python and Node conformance suite on Windows (gating)", "conclusion": "success"},
        {"id": "155393048318", "name": "Python and Node conformance suite on macOS (gating)", "conclusion": "success"},
        {"id": "155394692862", "name": "Required consolidated verification verdict", "conclusion": "success"}
      ],
      "required_context_state": "the check-run named Required consolidated verification verdict — the only context in main's required_status_checks — reports completed/success at 3f0c8b14 (gh api commits/3f0c8b14/check-runs)",
      "suite_totals_from_logs": "Ran 820 tests, OK on each of the three gating legs (Linux verify 155393048571 in 22.265s, Windows 155393047938 in 120.215s, macOS 155393048318 in 52.767s)",
      "log_noise_note": "the verify log contains a ctest block reading 'The following tests FAILED: 2 - cpp_consumer (Failed)'. Measured in context, that is fixture output produced by tests/test_installed_sdk_execution.py::test_ctest_execution_outcomes, which deliberately exercises the passed/disabled/skipped/failed ctest outcome paths in throwaway build directories; the same log shows the same test Passed, Disabled and Skipped. It is not a gate failure, and the job conclusion is success.",
      "url": "https://github.com/zarc-labs/OAIF/actions/runs/50369697624"
    },
    "main_codeql_run": {
      "id": "50369697039",
      "status": "completed",
      "conclusion": "success",
      "head_sha": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "workflow_identity": "workflow id 459454253, name CodeQL, path dynamic/github-code-scanning/codeql, event dynamic, display_title 'Push on main'",
      "naming_correction": "the run object's name field reads 'Push on main', not 'CodeQL'; the CodeQL identity is established by the workflow id and path, and its four Analyze (actions / javascript-typescript / c-cpp / python) check-runs are completed/success at this commit"
    },
    "earlier_runs_at_the_same_tip": {
      "pre_main_push_run": {
        "id": "50368863178",
        "workflow": "Standalone review verification",
        "event": "push",
        "head_branch": "pre-main",
        "head_sha": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
        "status": "completed",
        "conclusion": "success",
        "verdict_job": {"id": "155391686422", "conclusion": "success"},
        "suite_totals_from_logs": "Ran 820 tests, OK on Linux (155390124638, 23.442s), Windows (155390124594, 112.544s) and macOS (155390124679, 55.619s)"
      },
      "pre_main_previous_tip": {
        "id": "50364881622",
        "workflow": "Standalone review verification",
        "event": "push",
        "head_branch": "pre-main",
        "head_sha": "033bd06c",
        "status": "completed",
        "conclusion": "success",
        "verdict_job": {"id": "155384020825", "conclusion": "success"},
        "suite_totals_from_logs": "Ran 820 tests, OK on Linux (155376249315, 16.037s), Windows (155376249374, 78.369s) and macOS (155376248878, 63.609s)"
      }
    }
  },
  "status_site_remeasurement": {
    "republish_run": {
      "id": "50370443737",
      "workflow": "Publish OAIF public status site (.github/workflows/publish-status-site.yml)",
      "event": "workflow_dispatch",
      "head_sha": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "status": "completed",
      "conclusion": "success",
      "jobs": [
        {"id": "155395629688", "name": "build", "conclusion": "success"},
        {"id": "155395630207", "name": "Status-site generator verification", "conclusion": "success"},
        {"id": "155395868630", "name": "deploy", "conclusion": "success"}
      ],
      "url": "https://github.com/zarc-labs/OAIF/actions/runs/50370443737"
    },
    "live_page": "curl -s https://zarc-labs.github.io/OAIF/ -> HTTP 200, 13466 bytes",
    "live_page_hex_tokens": ["3f0c8b143b5e9932f11e6464c09ee2936f712ba8"],
    "live_page_findings": "a regex sweep for 40-hex tokens over the fetched page returns exactly one token: the promoted tip. The pre-promotion tip 137acf3e48909e7358d67c39a6dcac450829040c is absent (0 occurrences), which is the republish proof. The released candidate revision 234a1cda7b0d42c626701588124e78bac6c4bc66 is likewise absent: the site reports the revision it was built from, not the revision that was tagged. The honest status sentence 'no normative specification or production release is approved' is still present in the published page.",
    "live_status_json": "revision 3f0c8b143b5e9932f11e6464c09ee2936f712ba8, current_authority zarc-labs/ZARC, candidate_version 0.1.0-candidate.1, target_version 1.0.0, registry_status REVIEW_ONLY, registry_normative_admission false",
    "site_still_understates_enforcement": "status.json still reports branch_protection main/pre-main = 'ADMINISTRATION REQUIRED' while branch_protection_enforcement.branches.*.recorded_enforcement = true. Cause, re-read from the published payload and unchanged from record 004: governance/admission-readiness.json is a blob-pinned release-scope anchor at 3ad1c0c34bca155f97ead4cb216c41d5fdcebff5 and tests/test_semantic_release_scope.py requires its HEAD bytes to equal that anchor, so the anchor is deliberately unrefreshed pending an owner decision. The live measurement in this record is the authority on current protection state, not the published string."
  },
  "fresh_staging_set_at_new_tip": {
    "run": {
      "id": "50370684880",
      "workflow": "Release staging (draft, non-normative) (.github/workflows/release-staging.yml)",
      "event": "workflow_dispatch",
      "head_branch": "main",
      "head_sha": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "status": "completed",
      "conclusion": "success",
      "job": {"id": "155396474532", "name": "stage", "conclusion": "success"},
      "dispatch_input_note": "the runs API returns inputs=null, so the requested revision is established from the artifact name and the staged manifest (both carry the full 40-hex tip) rather than from the dispatch input field",
      "url": "https://github.com/zarc-labs/OAIF/actions/runs/50370684880"
    },
    "artifact": {
      "id": 17260600229,
      "name": "oaif-draft-release-staging-3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "size_in_bytes": 119529,
      "expired": false,
      "file_count_in_zip": 8,
      "files": ["SHA256SUMS", "authorization-context.json", "oaif-release-manifest.json", "oaif-release-manifest.provenance.json", "oaif-release-sbom.spdx.json", "publication-checklist-report.json", "publication-checklist.json", "release-readiness.json"],
      "counting_correction": "the set is 8 files, not 7: SHA256SUMS hashes the seven release-shaped files, and authorization-context.json is the reported-only eighth file that the workflow deliberately does not hash",
      "sha256sums_self_consistency": "re-downloaded from the artifact endpoint and re-checked: 7 listed files, 7 OK, 0 bad"
    },
    "manifest": {
      "schema": "oaif.release-manifest/1",
      "status": "DRAFT_REVIEW_ONLY",
      "source_commit": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "source_tree": "ae9a3dbeb28add6a12b16a432e4adf9828ac9032",
      "content_digest": "082ab7b93c093f624cf76c76224126d37b8c20a41eac5aa1685b58de0097e26d",
      "file_count": 650,
      "normative_admission": false,
      "production_publication_authorized": false,
      "rights_clearance": "NOT_RECORDED",
      "source_authentication": "NOT VERIFIED"
    },
    "publication_checklist_report": {
      "schema": "oaif.d09-publication-checklist/1",
      "status": "DRAFT_CHECKLIST_COMPLETE",
      "release_manifest_verified_file_count": 650,
      "sbom_verified_file_count": 650,
      "provenance_verified": "PASS",
      "publication_authorized": false,
      "production_publication_authorized": false,
      "normative_admission": false,
      "rights_clearance": "NOT_RECORDED",
      "not_recorded_items": ["adoption_decision", "independent_human_review", "license_grant", "release_authorization", "rights_clearance"],
      "meaning": "DRAFT_CHECKLIST_COMPLETE is the validator's statement that a draft set is internally complete; every owner-gated item inside it is still NOT_RECORDED by design"
    },
    "release_readiness": {"schema": "oaif.review-release-readiness/1", "status": "BLOCKED", "summary_normative_admitted": 0, "summary_rights_cleared": 0, "review_rows": 158},
    "authorization_context": {
      "schema": "oaif.release-staging-authorization-context/1",
      "staged_revision": "3f0c8b143b5e9932f11e6464c09ee2936f712ba8",
      "authorization_records_present": ["governance/decision-records/2026-12-18-003-release-act-authorization.md", "governance/decision-records/2026-12-18-004-release-act-execution.md"],
      "revisions_named_in_authorization_records": ["234a1cda7b0d42c626701588124e78bac6c4bc66", "3ddcf0054d429db7dd034725ee8e94c7d607147b", "8fa3f6527baac9a2fa8e56000152b1f3b5e0d8e0", "c7e3acdfe467aa8f13fe4f41e1652d255e7d6eab", "d84433dd8fb2cc293eb0ae29562f5a9b59cb697b", "ec01cf3d0096f680360e07fe974ad17ef9d1705a"],
      "staged_revision_named_in_authorization_records": false,
      "release_readiness_status": "BLOCKED",
      "workflow_permissions": "contents:read",
      "publication_authorized_by_this_run": false,
      "cause": "the RECORDS list at .github/workflows/release-staging.yml:158-159 hardcodes records 003 and 004, whose named revisions are the released candidate and its neighbours, so the set staged at the new tip reports truthfully that no existing record names it"
    },
    "honesty": "this set is draft, non-normative, unsigned review material staged by a contents:read workflow. Staging it is not publishing it, and it attaches to nothing: no tag and no Release was moved or created by it."
  },
  "candidate_divergence": {
    "summary": "the published candidate is now 26 commits and 41 tracked paths behind main, and the delta is not documentation-only",
    "commits_between": "git rev-list --count 234a1cda..3f0c8b14 -> 26 (the 22-commit figure is the 137acf3e -> 3f0c8b14 promotion alone; the tag sits four commits further back)",
    "git_describe": "git describe --tags 3f0c8b14 -> v1.0.0-26-g3f0c8b1",
    "diff_command": "MSYS_NO_PATHCONV=1 git diff --name-status 234a1cda 3f0c8b14",
    "changed_paths": 80,
    "added_paths": 41,
    "modified_paths": 39,
    "line_delta": "+21738 / -280",
    "tree_file_counts": {"at_candidate_234a1cda": 609, "at_pre_promotion_tip_137acf3e": 610, "at_main_3f0c8b14": 650, "git_ls_files_at_HEAD": 650},
    "bucketing_rule": "deterministic path-prefix buckets, re-derived for this record: CI = .github/workflows/; NORMATIVE = idl/, schemas/, test-vectors/, requirements/; TESTS = tests/test_*.py; NATIVE_EVAL = tests/native/; TOOLING = conformance/, generators/, metamodel/namespace_model.*, sdk/consumer-examples/, governance/validate_*; OTHER_PROSE = SECURITY.md, specifications/; RECORDS_DOCS = the remaining governance/, docs/, research/, metamodel/namespace-review-01/ and root prose files",
    "buckets": {
      "NORMATIVE": 13,
      "TESTS": 21,
      "TOOLING": 11,
      "NATIVE_EVAL": 3,
      "RECORDS_DOCS": 27,
      "OTHER_PROSE": 3,
      "CI": 2
    },
    "normative_paths": ["idl/draft-namespace-model-v1.json", "idl/namespace-authority-v1.json", "idl/schema-identity-v1.json", "requirements/draft-increment-01/source-traceability.json", "schemas/draft-observation-envelope-v2.json", "schemas/draft-observation-v2.json", "test-vectors/d03-fixed-point-v2.json", "test-vectors/d03-integer-edge-v2.json", "test-vectors/d03-precision-boundary-v2.json", "test-vectors/d03-rounding-modes-v2.json", "test-vectors/d03-saturation-v2.json", "test-vectors/d03-unit-conversion-v2.json", "test-vectors/floating-point-model-v2.json"],
    "ci_paths": [".github/workflows/release-staging.yml", ".github/workflows/standalone-review.yml"],
    "consequence": "the artifact set attached to v1.0.0 enumerates 609 files; the tree at main now enumerates 650. The published candidate evidence therefore under-describes the current tree by 41 paths, including 13 normative/interface artifacts, and no re-staging at the old revision can change that, because the old revision is an immutable commit.",
    "what_this_does_not_mean": "it does not invalidate the candidate: v1.0.0 was authorized at, cut at and evidenced at 234a1cda, and everything the attached manifest says about 234a1cda remains true of 234a1cda. What it means is that the candidate cannot be read as an evidence set for main."
  },
  "branch_protection_corrected": {
    "measurement": "GET repos/zarc-labs/OAIF/branches/<branch>/protection re-read for main and pre-main on 2026-12-18, plus GET repos/zarc-labs/OAIF/rulesets and GET repos/zarc-labs/OAIF/branches/main/protection/required_signatures",
    "api_shape_correction": "the protection payload carries NO required_pull_request key at all; the review requirement lives under required_pull_request_reviews. A test that probes required_pull_request therefore reports a false negative, which is how an earlier read in this session got it wrong. This is the corrected measurement.",
    "both_branches_identical": true,
    "required_status_checks": {"strict": true, "contexts": ["Required consolidated verification verdict"]},
    "required_pull_request_reviews": {"required_approving_review_count": 1, "require_code_owner_reviews": true, "dismiss_stale_reviews": true, "require_last_push_approval": false},
    "required_conversation_resolution": true,
    "allow_force_pushes": false,
    "allow_deletions": false,
    "enforce_admins": false,
    "required_signatures": false,
    "rulesets": [],
    "consequence": "because enforce_admins is false and no ruleset supplements the classic protection, an administrator can still fast-forward main or merge into it without the required verdict context. The control that actually held for this promotion is therefore the promoted tip's own green run (50369697624, verdict job 155394692862), not branch protection. required_signatures false also means neither the tip, the released commit nor the tag object carries a verified signature."
  },
  "candidate_revision_options": [
    {
      "id": 1,
      "option": "leave the candidate where it is: v1.0.0 / 234a1cda, and treat the 26-commit delta as post-candidate work",
      "status": "ADMISSIBLE",
      "measured_support": "git describe --tags 3f0c8b14 already renders the gap as v1.0.0-26-g3f0c8b1, and the status site, the CHANGELOG preamble and record 004 each name the exact released revision, so nothing a reader can reach from main misstates what v1.0.0 covers",
      "imperfection": "the only published artifact set (609 files, content_digest 24c6a38e) describes a tree that 13 normative/interface paths have since changed, so a reviewer who wants conformance evidence for main has none that is published"
    },
    {
      "id": 2,
      "option": "cut a second candidate at 3f0c8b14",
      "status": "BLOCKED_ON_OWNER",
      "blockers": [
        "a NEW decision record authorizing a second act is required first: record 003 authorizes exactly one annotated tag, one GitHub Release and one status-site publish, and it is spent. This record is EVIDENCE and does not supply that authorization.",
        "an identity problem in the name: a prerelease series identifier such as v1.0.0-rc.2 sorts BELOW v1.0.0 under semver precedence (spec item 11: a pre-release has lower precedence than the associated normal version), so a candidate cut later would sort as if it were earlier, and tools that pick the highest version would keep picking the stale one",
        "tests/test_semantic_release_scope.py pins the product-version authority to the bare semver 1.0.0 and pins the newest dated CHANGELOG heading to it, so the repository text is arranged around one 1.0.0 identity; a second candidate name has to be chosen against that, not merely appended"
      ],
      "measured_prerequisite": "the staged set at 3f0c8b14 already exists and is reproducible (run 50370684880, artifact 17260600229, 650 files, checklist DRAFT_CHECKLIST_COMPLETE), but it reports staged_revision_named_in_authorization_records=false, so the tooling cannot yet present it as an authorized candidate set"
    },
    {
      "id": 3,
      "option": "re-target v1.0.0 at 3f0c8b14",
      "status": "EXCLUDED",
      "reason": "a published tag is never moved. Re-pointing v1.0.0 would rewrite the identity that record 004, the tag message, the Release and the seven attached assets already attest to, and would make the immutable evidence false. This is the estate rule recorded in record 004 (immutability.rule) and in record 003 (does_not_authorize), and it is not reopened here."
    }
  ],
  "follow_on_required_for_option_2": {
    "change": ".github/workflows/release-staging.yml builds its RECORDS list from a hardcoded pair of paths at lines 158-159 (records 003 and 004). Until that list names the record that authorizes a second act, any set staged at a newer revision reports staged_revision_named_in_authorization_records=false and stays unreportable as candidate evidence.",
    "deliberately_not_done_here": "this record does not edit the workflow. Editing the RECORDS list would pre-suppose the owner's answer on the candidate-revision question, which is exactly what is open, and tests/test_authority_consistency.py pins the workflow's structural inability to publish, so the change belongs with the authorization decision rather than with this evidence."
  },
  "corrections_to_the_brief_this_record_received": [
    "the artifact set attached to v1.0.0 enumerates 609 files, not 610; 610 is the tree at the pre-promotion tip 137acf3e and the ledger count written with record 004",
    "the fresh staging artifact contains 8 files, not 7 (authorization-context.json is the eighth, deliberately unhashed)",
    "the tag-to-main delta spans 26 commits, not 22; 22 is the 137acf3e -> 3f0c8b14 promotion alone",
    "the six-bucket count in the brief folds the three tests/native C/C++ evaluators into governance/docs/records; re-derived with an explicit rule the buckets are 27 records/docs + 3 native evaluators, and every other bucket reproduces exactly (13, 21, 11, 2, 3)",
    "run 50369697039 reports name='Push on main'; it is the CodeQL run by workflow id and path, and its four Analyze check-runs are success at the tip",
    "the published page cites neither 137acf3e nor 234a1cda: it carries exactly one 40-hex token, the tip it was built from"
  ],
  "does_not_claim": [
    "this record authorizes nothing: it cuts no tag, creates or edits no Release, attaches or deletes no asset, publishes no site and changes no ref. All remote writes in this record are zero.",
    "no second tag was cut and none is authorized here; the candidate-revision question is presented as open and is resolved by none of the text below",
    "no normative admission: all eight decisions in governance/admission-readiness.json remain NOT RECORDED with evidence null, and the staged checklist reports the same five owner-gated items NOT_RECORDED",
    "no contract-rights, license, contributor-terms, namespace or trademark clearance: the fresh manifest reports rights_clearance NOT_RECORDED and the readiness report measures rights_cleared 0 of 158 review rows",
    "no independent-conformance certification: 820 green tests are this repository's own review checks, authored and executed by the same single-member estate; no independent implementation run is recorded anywhere",
    "no production qualification: release-readiness stays BLOCKED at the new tip and --require-production keeps refusing",
    "no verified signature or authenticated source: required_signatures is false, the tag object is unsigned, and the manifest reports source_authentication NOT VERIFIED",
    "no administrator-bypass control: enforce_admins is false, so the green run at the tip is the reason the promotion is trustworthy, not branch protection",
    "no transfer of contract authority from zarc-labs/ZARC to OAIF: status.json still names zarc-labs/ZARC as current_authority and the synchronized release group remains NOT_FORMED",
    "no claim that the published candidate is wrong: v1.0.0's evidence is accurate for 234a1cda and stale for main; those are different statements and this record keeps them apart",
    "no inclusion of the kilometres-to-miles correction branch fix/p3-numeric-conformance (head 8fa3f6527baac9a2fa8e56000152b1f3b5e0d8e0), which record 003 excluded and which remains outside both the candidate and main"
  ],
  "registers_updated_by_this_record": [
    "governance/decision-records/index.md: the 005 row",
    "governance/local-tree-disposition.json: one RETAIN row for this record's path, taking the ledger to 651 entries",
    "governance/full-tree-audit-evidence-2026-12-17.json: tracked and ledger counts 650 -> 651, RETAIN 463 -> 464, and the growth_explanation chain extended; the COMPLETE triage is untouched at 94",
    "CHANGELOG.md: one bullet set under the existing [Unreleased] section"
  ]
}
```

## What this record is

Records 003 and 004 are a pair: an authorization and the evidence that the
authorized acts happened. This record is neither. It is the **post-promotion
release surface**, re-measured on 2026-12-18 after Wave 2 landed and `main` was
fast-forwarded to `3f0c8b14`, and it exists because that promotion silently
changed what one of the pair means: record 004's evidence is now evidence about a
commit that is 26 commits behind the branch it was promoted onto.

It authorizes nothing. Record 003 authorized exactly one tag, one GitHub Release
and one status-site publish, and record 004 shows all three spent at
`234a1cda`. A spent authorization does not renew itself because the branch moved,
so the question the move raises — **is the candidate the right revision?** — is
left open below and belongs to the owner.

## What reproduced, and what did not

Every number in the machine block was re-read rather than carried forward. Five
did not reproduce as briefed, and they are corrected in
`corrections_to_the_brief_this_record_received` rather than quietly smoothed: the
attached manifest enumerates **609** files (610 is the pre-promotion tip's tree);
the fresh staging artifact holds **8** files, not 7; the tag-to-main delta is
**26** commits, not 22; the `tests/native/` evaluators sit in their own bucket
under an explicit rule; and the run cited as "CodeQL" reports
`name: "Push on main"` and is identified by workflow id 459454253 /
`dynamic/github-code-scanning/codeql`.

## The corrected branch-protection measurement

The earlier read in this session tested `required_pull_request` and reported
*no PR requirement*. That was an API-shape error, not a state change: the classic
`GET branches/<b>/protection` payload for this repository has **no
`required_pull_request` key at all**, and the review requirement lives under
`required_pull_request_reviews`. Both branches carry
`required_approving_review_count 1`, `require_code_owner_reviews true`,
`dismiss_stale_reviews true`, `require_last_push_approval false`, strict status
checks on the single context `Required consolidated verification verdict`,
conversation resolution required, force-pushes and deletions disallowed — and
`enforce_admins` **false**, `required_signatures` **false**, with `rulesets` empty.

The consequence matters more than the correction. With `enforce_admins` false and
no ruleset supplementing it, nothing in the protection configuration prevents an
administrator from fast-forwarding `main` or merging into it without the verdict.
The reason this promotion is trustworthy is that the promoted tip has its own
green consolidated verdict — run `50369697624`, job `155394692862`, 820 tests OK
on Linux, macOS and Windows — and the ancestry comparison
(`ahead_by=22, behind_by=0`) proves the update discarded nothing. The run is the
control. Branch protection is not.

## Why the published site still reads "ADMINISTRATION REQUIRED"

Re-fetching `https://zarc-labs.github.io/OAIF/` after run `50370443737` shows the
page now cites exactly one 40-hex revision, `3f0c8b14`, and no longer cites
`137acf3e` — the republish proof. The page also still states that no normative
specification or production release is approved, which remains true of this
candidate.

What the page does *not* reflect is the applied branch protection:
`status.json` still reports `ADMINISTRATION REQUIRED` for both branches. That is
the known owner-gated anchor problem from records 003 and 004, not a new drift —
`governance/admission-readiness.json` is pinned at blob `3ad1c0c3` by
`tests/test_semantic_release_scope.py`, so refreshing it requires an
owner-approved anchor regeneration. Until then the live measurement in this
record is the authority on protection state.

## The candidate divergence, stated plainly

`MSYS_NO_PATHCONV=1 git diff --name-status 234a1cda 3f0c8b14` yields 80 paths:
41 added, 39 modified, +21738/-280. Thirteen are normative or interface artifacts
(`idl/namespace-authority-v1.json`, `idl/schema-identity-v1.json`,
`idl/draft-namespace-model-v1.json`, the two `-v2` observation schemas,
`requirements/draft-increment-01/source-traceability.json`, the six
`test-vectors/d03-*-v2.json` families and `test-vectors/floating-point-model-v2.json`),
21 are repository tests, 11 are conformance or tooling code, 3 are the native C/C++
evaluators, 2 are CI workflows and the remainder are governance records and prose.
The tree moved from 609 tracked paths to 650.

So the delta is **not documentation-only**, and the artifact set attached to
`v1.0.0` under-describes current `main` by 41 paths. Nothing repairs that by
re-running staging at the old revision: `234a1cda` is immutable, and its 609-file
manifest is a correct description of `234a1cda` forever.

## The open owner decision

Three options were measured, not rhetorized. **(1)** Leaving the candidate where
it is costs nothing and is already accurately rendered by `git describe`
(`v1.0.0-26-g3f0c8b1`), but publishes no conformance evidence for the current
tree. **(2)** A second candidate at `3f0c8b14` is technically ready — a
reproducible 650-file set staged green — and is blocked twice over: record 003
authorized exactly one act, so a *new* authorization record is a precondition, and
the name is a real problem, because `v1.0.0-rc.2` sorts **below** `v1.0.0` under
semver precedence, so the later candidate would read as the earlier one. The
staged set itself reports `staged_revision_named_in_authorization_records=false`,
and the concrete follow-on that would make option 2 reportable is the hardcoded
`RECORDS` pair at `.github/workflows/release-staging.yml:158-159`, which this
record deliberately does not touch. **(3)** Re-targeting `v1.0.0` is excluded: a
published tag is never moved, because moving it would falsify the identity that
record 004, the tag message and the seven `sha256`-digested assets already attest.

## Limits

This record proves remote state at `3f0c8b14` on 2026-12-18: refs equal, tag
unmoved, assets intact, six jobs green, the site rebuilt, the staged set
reproducible, protection measured with the API-shape error corrected. It carries
no admission, clearance, certification, signature or production meaning, it
chooses no candidate revision, and it cannot be read forward into an authorization
for a second release act.

## Dated addendum, 2026-12-18T22:21Z — the platform pre-release flag moved after the snapshots above

The `release` block above records `"prerelease": true`, and record 004 records the
same value. Both were measured accurately at their own instants. Re-measured
2026-12-18T22:21Z with `gh api repos/zarc-labs/OAIF/releases/488208468`:

| Field | Value at the re-measurement |
| --- | --- |
| `draft` | `false`, unchanged |
| `prerelease` | **`false`** |
| `published_at` | `2026-12-18T16:59:55Z`, unchanged |
| `updated_at` | `2026-12-18T20:51:04Z` — the instant the flag was cleared |
| assets | 7, every one `state: uploaded` with a `sha256:` digest, unchanged |

The snapshots are kept as measured rather than rewritten, which is this record's own
rule: an evidence record states the instant it observed. What was wrong was the
present-tense prose that repeated the flag as current, and that prose is corrected at
`README.md`, `CHANGELOG.md`, `docs/semantic-release-scope-review.md` and the
release-surface bullet of `governance/production-qualification.md`. The attached
`oaif-release-manifest.json` is not republishable: its bytes are digested by the
Release, and its `status: DRAFT_REVIEW_ONLY` comes from the staging workflow, not
from this flag.

The flag is a GitHub listing label, not an assurance state. Clearing it approves,
admits, qualifies and certifies nothing: `normative_admission` stays `false`, the
eight admission decisions in `governance/admission-readiness.json` stay
`NOT RECORDED`, the manifest keeps `production_publication_authorized: false`, and
this repository's status stays
`NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE`. No authorization record
covers a post-act re-flag, so this addendum records the measured platform state and
not a decision. The same day's measurement shows the identical label change on the
Studio candidate (`488400521`, `updated_at: 2026-12-18T20:42:37Z`), so the two
published candidates now carry the same listing state.
