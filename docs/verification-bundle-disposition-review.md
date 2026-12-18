# D08 verification-disposition review (draft increment 01)

Status: REVIEW_ONLY. Non-normative review proposal; no normative admission, approval, certification or release authorization is claimed or implied.

## Scope and method

This document assigns a deliberate verification disposition to EVERY one of the 90 candidate requirements in draft increment 01 (`requirements/draft-increment-01/candidates.json`, read-only), cross-referenced against the evidence index (`requirements/draft-increment-01/review-evidence-index.json`, read-only; all 90 rows currently `NOT_VERIFIED`). The table below is computed programmatically by `conformance/verification_disposition.py` from those two read-only inputs; `tests/test_verification_bundle_disposition_review.py` recomputes it and fails on any drift. The evidence index itself is forbidden to edit; updating it is recorded as an integration item in the D08 track report and PR body.

Disposition rules, applied in order:

1. Indexed `EXTERNAL_OR_APPROVAL_GATE` -> **external-gate** (owner-gated admission/review evidence; references the indexed review tests).
2. Indexed `RESEARCH_LEAD_ONLY` -> **analysis**. These are exactly the seven requirements that lack explicit case links; each receives a deliberate analysis disposition tied to its candidate record. Executable case linkage remains open and is listed as an integration item.
3. Otherwise, the requirement has a **validated obligation→case binding** -> **executable-test** (references the indexed `related_tests`). A binding only counts when `conformance/verification_disposition.py` can open the cited test file, parse it, find the cited case identifier, and read the requirement ID literally inside that case's own source (`Class.method` or module-level `test_*` function). A file-level citation is never sufficient, and an unparseable, absent, renamed or silent case is reported as `BINDING_FAILED` and drops the requirement to a lower class.
4. Otherwise -> **review** (references the indexed `related_design`), or **analysis** where no design artifact is indexed either. A `review` row is not a failure: it states that no executing case exists for that obligation yet.

The previous hand-written override for `OAIF-REQ-C030` is **removed**. That requirement now reaches `executable-test` through the same mechanically validated binding rule as every other row (`tests/test_verification_bundle.py#BundleExecutionEvidenceTests.test_build_without_execution_reports_cannot_claim_pass`), and its note records that the promotion comes from the binding rather than from the candidate method string (`demonstration`).

D08 supplementary artifacts (golden vectors, cross-language aggregator, version-compatibility harness, offline bundle) are cited per requirement in the supplements column where they directly exercise the requirement; they supplement, and do not replace, the indexed evidence. The supplements column is NOT part of the binding test: a supplement path alone never produces `executable-test`.

## Obligation → case binding (measured)

Binding coverage is reported by `conformance/verification_disposition.py` (`binding_summary`) and is recomputed by `tests/test_verification_bundle_disposition_review.py`:

| Measure | Value |
| --- | --- |
| Candidate requirements | 90 |
| Requirements with a validated case binding (`BOUND`) | 44 |
| Requirements with no validated case binding (`UNBOUND`) | 46 |
| `executable-test` dispositions | 44 |
| `executable-test` dispositions WITHOUT a validated binding | 0 |
| Test-case citations declared as bindings | 83 |
| Distinct test cases cited as bindings | 55 |

Before this change the document asserted `executable-test` for 58 requirements while only 7 (`OAIF-REQ-C001`..`C007`-style metamodel rows) cited a test file at all, and none cited a case identifier; the mapping was a method-string heuristic (`"test" in method`) with one hand-written override. The 44 bindings here are mechanically checked, and 14 requirements that previously claimed `executable-test` are now honestly downgraded to `review`: ten future-profile rows whose only cited case asserts `verification_plan` state `PLANNED_NOT_EXECUTED` (`OAIF-REQ-C036`, `C037`, `C039`, `C040`, `C041`, `C042`, `C043`, `C045`, `C046`, `C047`) and four rows with no executing case in the tree at all (`OAIF-REQ-C026`, `C064`, `C079`, `C081`). The remaining `UNBOUND` rows are `external-gate` (7), `analysis` (7) and `review` rows whose obligation is exercised by an artifact rather than a test.

Closing the remaining 32 `review` gaps requires writing executing cases, not editing this table; each downgraded row's note states the blocking scope. Eighteen of those 32 rows were already `review` before this change, and 14 were downgraded from an unsupported `executable-test` claim.

## Summary

| Disposition | Count |
| --- | --- |
| executable-test | 44 |
| analysis | 7 |
| review | 32 |
| external-gate | 7 |
| **Total** | **90** |

## Disposition table (90 requirements)

| Requirement | Domain | Method | Indexed disposition | D08 disposition | References | D08 supplements | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OAIF-REQ-C001 | foundation | inspection | PARTIAL_REVIEW_ARTIFACT | review | metamodel/review-01/contracts.json, metamodel/quantity-review-01/catalog.json, metamodel/outcome-review-01/catalog.json, metamodel/representation-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C002 | foundation | test+inspection | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C003 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C004 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C005 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C006 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C007 | foundation | test+inspection | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C008 | composition | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_compatibility_review.py | - | - |
| OAIF-REQ-C009 | composition | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_compatibility_review.py | - | - |
| OAIF-REQ-C010 | composition | demonstration | PARTIAL_REVIEW_ARTIFACT | review | metamodel/compatibility-review-01/model.json, metamodel/compatibility-review-01/matrix.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C011 | numeric | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-numeric-v1.json | - |
| OAIF-REQ-C012 | observation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-observation-v1.json | - |
| OAIF-REQ-C013 | observation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-observation-v1.json | - |
| OAIF-REQ-C014 | time | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | test-vectors/d08-golden-envelope-v1.json | - |
| OAIF-REQ-C015 | time | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | test-vectors/d08-golden-envelope-v1.json | - |
| OAIF-REQ-C016 | time | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-envelope-v1.json | - |
| OAIF-REQ-C017 | sequence | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C018 | sequence | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C019 | service | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_governed_service_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C020 | service | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_governed_service_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C021 | compatibility | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_compatibility_review.py | conformance/verification_version_compat.py | - |
| OAIF-REQ-C022 | compatibility | inspection | PARTIAL_REVIEW_ARTIFACT | review | metamodel/compatibility-review-01/model.json, metamodel/compatibility-review-01/matrix.json | conformance/verification_version_compat.py | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C023 | communication | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_communication_review.py | - | - |
| OAIF-REQ-C024 | communication | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_communication_review.py | - | - |
| OAIF-REQ-C025 | representation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-binary32-v1.json | - |
| OAIF-REQ-C026 | resources | analysis+test | PARTIAL_REVIEW_ARTIFACT | review | sdk/review-counter/README.md, sdk/review-counter/include/oaif/counter_review.h, generators/counter_review.mjs | - | NO_EXECUTING_CASE: no test publishes or compares a measured/analyzed resource bound; owner decision required on which bound is claimed |
| OAIF-REQ-C027 | bindings | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_counter_sdk_review.py | - | - |
| OAIF-REQ-C028 | conformance | inspection+test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_conformance_runner.py, tests/test_draft_profile_bundle.py | conformance/verification_crosslang_aggregate.py | - |
| OAIF-REQ-C029 | conformance | independent review | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C030 | conformance | demonstration | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_conformance_runner.py, tests/test_draft_profile_bundle.py | conformance/verification_bundle.py, tests/test_verification_bundle.py | reaches executable-test through a validated case binding, not through the candidate method string ('demonstration') |
| OAIF-REQ-C031 | conformance | inspection | PARTIAL_REVIEW_ARTIFACT | review | registry/draft-interfaces.json, conformance/run_review.py, governance/build_review_bundle.py, governance/build_draft_profile_bundle.py | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C032 | governance | independent review | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C033 | governance | inspection | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C034 | governance | independent review | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C035 | migration | inspection+test | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C036 | hardware | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C037 | control | independent review+test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C038 | diagnostics | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_measurement_diagnostic_profiles.py | - | - |
| OAIF-REQ-C039 | persistence | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C040 | configuration | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C041 | deployment | test+inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C042 | execution | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C043 | simulation | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C044 | measurement | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_measurement_diagnostic_profiles.py | - | - |
| OAIF-REQ-C045 | accelerator | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C046 | offboard | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C047 | engineering | test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/future-profile-design-review.json, requirements/draft-increment-01/future-profile-design-review.md | - | DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state PLANNED_NOT_EXECUTED, so no executing case exists for this obligation |
| OAIF-REQ-C048 | requirements | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_candidate_alignment.py, tests/test_candidate_requirements_increment.py, tests/test_local_tree_disposition.py | - | - |
| OAIF-REQ-C049 | requirements | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C050 | requirements | independent review | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C051 | network | test+inspection | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C051 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C052 | research | inspection | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C052 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C053 | mapping | inspection+test | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C053 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C054 | mapping | inspection+demonstration | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C054 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C055 | governance | inspection | PARTIAL_REVIEW_ARTIFACT | review | governance/maintenance-and-participation-draft.md, governance/maintenance-review-model.json, governance/maintenance-review-vectors.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C056 | governance | independent review | EXTERNAL_OR_APPROVAL_GATE | external-gate | tests/test_admission_readiness.py, tests/test_draft_admission.py | - | owner-gated admission/review evidence; no track-local closure; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C057 | documentation | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/OAIF-SRS-draft.md, governance/build_review_bundle.py, governance/specification-governance.md | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C058 | adoption | inspection | PARTIAL_REVIEW_ARTIFACT | review | governance/maintenance-and-participation-draft.md, governance/maintenance-review-model.json, governance/maintenance-review-vectors.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C059 | adoption | demonstration | PARTIAL_REVIEW_ARTIFACT | review | registry/draft-interfaces.json, conformance/run_review.py, governance/build_review_bundle.py, governance/build_draft_profile_bundle.py | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C060 | governance | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C061 | governance | inspection | PARTIAL_REVIEW_ARTIFACT | review | governance/maintenance-and-participation-draft.md, governance/maintenance-review-model.json, governance/maintenance-review-vectors.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C062 | governance | inspection | PARTIAL_REVIEW_ARTIFACT | review | governance/maintenance-and-participation-draft.md, governance/maintenance-review-model.json, governance/maintenance-review-vectors.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C063 | repository | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C064 | repository | inspection+test | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no work-package register exists in the tree to check against declared evidence; blocking scope = governance work packages |
| OAIF-REQ-C065 | documentation | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/OAIF-SRS-draft.md, governance/build_review_bundle.py, governance/specification-governance.md | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C066 | roadmap | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/OAIF-SRS-draft.md, governance/build_review_bundle.py, governance/specification-governance.md | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C067 | requirements | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C068 | requirements | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C069 | diagnostics | inspection+test | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C069 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C070 | engineering | test | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C070 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C071 | execution | inspection+test | RESEARCH_LEAD_ONLY | analysis | requirements/draft-increment-01/candidates.json#OAIF-REQ-C071 | - | no explicit case link; research-lead gated analysis disposition; NO_EXECUTING_CASE: no case in the tree names this requirement |
| OAIF-REQ-C072 | representation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C073 | conformance | test+inspection | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_conformance_runner.py, tests/test_draft_profile_bundle.py | test-vectors/d08-golden-observation-v1.json, test-vectors/d08-golden-numeric-v1.json, test-vectors/d08-golden-binary32-v1.json, test-vectors/d08-golden-envelope-v1.json | - |
| OAIF-REQ-C074 | measurement | inspection+test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_measurement_diagnostic_profiles.py | - | - |
| OAIF-REQ-C075 | requirements | inspection+test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_candidate_alignment.py, tests/test_candidate_requirements_increment.py, tests/test_local_tree_disposition.py | - | - |
| OAIF-REQ-C076 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | - | - |
| OAIF-REQ-C077 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_counter_sdk_review.py | - | - |
| OAIF-REQ-C078 | foundation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-binary32-v1.json | - |
| OAIF-REQ-C079 | foundation | test | PARTIAL_REVIEW_ARTIFACT | review | metamodel/review-01/contracts.json, metamodel/quantity-review-01/catalog.json, metamodel/outcome-review-01/catalog.json, metamodel/representation-review-01/model.json | - | NO_EXECUTING_CASE: no executing case maps binding-level error outcomes to semantic contract outcomes for a declared binding |
| OAIF-REQ-C080 | composition | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_compatibility_review.py | - | - |
| OAIF-REQ-C081 | composition | test+inspection | PARTIAL_REVIEW_ARTIFACT | review | sdk/review-counter/README.md, sdk/review-counter/include/oaif/counter_review.h, generators/counter_review.mjs | - | NO_EXECUTING_CASE: the review SDK builds and links but no case asserts a no-heap/static-allocation configuration |
| OAIF-REQ-C082 | observation | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_metamodel.py, tests/test_quantity_review.py, tests/test_outcome_review.py, tests/test_representation_review.py | test-vectors/d08-golden-observation-v1.json | - |
| OAIF-REQ-C083 | time | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C084 | sequence | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_stateful_profiles.py, tests/test_observation_envelope_profile.py, tests/test_behavior_review.py | - | - |
| OAIF-REQ-C085 | service | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_communication_review.py | - | - |
| OAIF-REQ-C086 | communication | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_communication_review.py | - | - |
| OAIF-REQ-C087 | communication | test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_communication_review.py | - | - |
| OAIF-REQ-C088 | conformance | inspection+test | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_compatibility_review.py | - | - |
| OAIF-REQ-C089 | governance | test+inspection | PARTIAL_REVIEW_ARTIFACT | executable-test | tests/test_review_bundle.py | - | - |
| OAIF-REQ-C090 | research | inspection | PARTIAL_REVIEW_ARTIFACT | review | requirements/draft-increment-01/candidates.json, requirements/draft-increment-01/alignment.json, governance/requirements-engineering-execution.md, metamodel/communication-review-01/model.json | - | NO_EXECUTING_CASE: no case in the tree names this requirement |

## Requirements previously identified without explicit case links

The evidence index lacks `related_tests` for exactly seven requirements; all are indexed `RESEARCH_LEAD_ONLY`:

- `OAIF-REQ-C051` (network, method `test+inspection`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C052` (research, method `inspection`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C053` (mapping, method `inspection+test`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C054` (mapping, method `inspection+demonstration`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C069` (diagnostics, method `inspection+test`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C070` (engineering, method `test`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.
- `OAIF-REQ-C071` (execution, method `inspection+test`): deliberate disposition **analysis** — research-lead gated; executable case linkage remains an open integration item, not a fabricated pass.

## External gates

- `OAIF-REQ-C029` (conformance): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C032` (governance): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C033` (governance): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C034` (governance): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C035` (migration): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C050` (requirements): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py
- `OAIF-REQ-C056` (governance): owner-gated admission/review evidence; no track-local closure; indexed evidence: tests/test_admission_readiness.py, tests/test_draft_admission.py

## Honesty boundaries

- All 90 index rows remain `NOT_VERIFIED`; this document is a review proposal, not verification closure.
- A `BOUND` classification proves only that a real, parseable test case exists that names the obligation. It does not prove the case passes, that its expected values are independently derived, or that it runs in CI: the linked golden-vector corpus is classified `IMPLEMENTATION_CAPTURED` with `independent_signoff: NOT_RECORDED` (see `docs/draft-conformance-guide.md`, oracle provenance).
- Binding validation reads the working tree at review time; it is not an execution record. Execution evidence for bundles is a separate gate (`conformance/verification_bundle.py`, finding OAIF-C04).
- Cross-language agreement is a *claim*, not a default. `conformance/verification_crosslang_aggregate.py` reports `status_summary: NOT_CLAIMED` with `cross_language_claim: REFUSED: …` unless every selected check executed with exit code 0 against an exact 40-hex `source_commit`/`source_tree` from a clean tracked tree, and every referenced vector fixture was digested by the aggregator itself (a check cannot self-attest its digests). An empty selection claims nothing; a dirty tree is refused without extracting, so no check runs against mutable bytes.
- Known residual, not closed in this branch: the numeric/d03 corpus still uses an in-repo Python module as both implementation and reference oracle, and the four per-language expected blocks in `test-vectors/d03-unit-conversion-v1.json` are byte-identical, so Python/C/C++/Node agreeing on that corpus proves reproducibility rather than cross-language agreement. That corpus belongs to the numeric-semantics track (`docs/track-reports/numeric-semantics-ownership.json`) and is outside this branch's editable scope, so the defect is disclosed here and left open.
- The obligation → case marker is a comment convention: it proves the cited case *declares* the obligation, not that the assertion inside it is meaningful. Reviewer judgement is still required per case.
- Emulator, browser, hardware and Renode/QEMU checks: NOT RUN (no emulators installed; none installed by this track).
- Physical clock accuracy, physical qualification and formal release remain deferred/NOT RUN.
- Approval and acceptance boundaries stay owner-gated.
