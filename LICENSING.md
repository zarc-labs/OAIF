# Licensing posture

This document is the single place where OAIF records how licensing is
applied across the repository. It makes no rights clearance, no license
grant, and no release authorization; those remain governed acts recorded
in `governance/`.

## Repository license

The OAIF repository, including all hand-written source code and
specification drafts, is licensed under the Apache License, Version 2.0
(see [`LICENSE`](LICENSE)). The Apache-2.0 appendix in `LICENSE` is
executed: the copyright notice reads "Copyright 2024-2026 ZARC Labs".

## SPDX headers

Hand-written source files carry SPDX headers near the top of the file:

```text
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
```

using the comment syntax of the file format. Generated files carry the
same identifiers plus a "Generated from" marker naming their source
artifact; generated files are always produced by the repository
generators (`generators/`, `governance/`) and must never be edited by
hand. Because generator output is ASCII-only by contract, generated
files use the plain-text form "Copyright 2024-2026 ZARC Labs" instead of
the "©" symbol.

Generated JSON data files (for example `bindings/model-metadata/generated/model_metadata.json`)
cannot carry comments; their licensing annotation is recorded in
[`REUSE.toml`](REUSE.toml) following REUSE conventions for annotating
files that cannot hold headers.

Data files under `test-vectors/`, `conformance/`, `metamodel/`, and
`idl/` are review fixtures and contract data, not hand-written source;
they are intentionally left without in-file headers. Their digests are
pinned by governance records and conformance checks, and modifying them
to insert headers would break vector identity.

## Frozen-evidence exception: blob-pinned review files

A set of source files are byte-pinned by committed review evidence and
the verification suite fails on any change to their bytes:

- Dated source audits (`governance/source-audit-019.json` …
  `governance/source-audit-022.json`) and the exact-main review register
  (`governance/2026-12-16-exact-main-review-register.json`) pin review
  inputs at exact Git blobs.
- The consolidated review evidence
  (`requirements/draft-increment-01/review-evidence-index.json`,
  `review-evidence-supplement-028.json`,
  `review-trace-reconciliation-029.json`) pins every referenced design
  and test file at its exact current blob; `tests/test_consolidated_evidence.py`
  enforces this against the Git index.
- Metamodel review models (`metamodel/storage-ownership-review-01/model.json`,
  `branching-service-review-01/model.json`, `clock-comparison-review-01/model.json`)
  pin their source files.
- Review IDLs (`idl/draft-*-v1.json`) pin the conformance validators that
  implement them via `sources` blob entries.
- The semantic review campaigns
  (`governance/semantic-review-integration.json`,
  `governance/semantic-metamodel-index-review.json`) pin campaign artifacts
  at exact blobs/sha256 and verify them through committed-tree checks.
- The review-counter generated metadata
  (`sdk/review-counter/metadata.py`, `sdk/review-counter/metadata.mjs`,
  `sdk/review-counter/include/oaif/counter_metadata.h`) is produced by the
  blob-pinned generator `generators/counter_review.mjs` and must remain
  byte-identical to its output (enforced by
  `generators/check_counter_review.mjs --check` via
  `tests/test_counter_sdk_review.py`). Because the frozen generator emits
  these bytes without SPDX headers, the outputs carry none.
- `governance/provenance_recorder.py` content is bound to committed-tree
  checks by `tests/test_publication_infrastructure_provenance_recorder.py`.

Amending a dated review register is an owner decision requiring re-review
(`GOVERNANCE.md`), so these files keep their original bytes and carry no
SPDX header. The excluded hand-written source files are:

- `api/oaif/review_numeric.h`
- `bindings/c/review_numeric.c`
- `conformance/binary32.py`
- `conformance/check_numeric_native.py`
- `conformance/common_outcomes.mjs`
- `conformance/dependency_negotiation.mjs`
- `conformance/envelope.py`
- `conformance/floating_point.mjs`
- `conformance/governed_service.py`
- `conformance/measurement.py`
- `conformance/negotiated.py`
- `conformance/numeric.py`
- `conformance/observation.mjs`
- `conformance/observation.py`
- `conformance/observation_projection.mjs`
- `conformance/observation_projection.py`
- `conformance/physical_quantities.mjs`
- `conformance/portable_types.mjs`
- `conformance/run_review.py`
- `conformance/stateful.py`
- `generators/counter_review.mjs`
- `governance/build_draft_profile_bundle.py`
- `governance/build_review_bundle.py`
- `metamodel/behavior_review.mjs`
- `metamodel/communication_review.mjs`
- `metamodel/outcome_review.mjs`
- `sdk/review-counter/include/oaif/counter_review.h`
- `tests/test_admission_readiness.py`
- `tests/test_behavior_review.py`
- `tests/test_candidate_alignment.py`
- `tests/test_candidate_requirements_increment.py`
- `tests/test_communication_review.py`
- `tests/test_compatibility_review.py`
- `tests/test_counter_sdk_review.py`
- `tests/test_draft_admission.py`
- `tests/test_draft_profile_bundle.py`
- `tests/test_future_profile_design_review.py`
- `tests/test_governed_service_profile.py`
- `tests/test_local_tree_disposition.py`
- `tests/test_maintenance_review.py`
- `tests/test_measurement_diagnostic_profiles.py`
- `tests/test_numeric_properties.py`
- `tests/test_observation_envelope_profile.py`
- `tests/test_observation_profile.py`
- `tests/test_observation_projection.py`
- `tests/test_outcome_review.py`
- `tests/test_quantity_review.py`
- `tests/test_representation_review.py`
- `tests/test_review_bundle.py`
- `tests/test_review_conformance_runner.py`
- `tests/test_review_metamodel.py`
- `tests/test_sequence_continuity_review.py`
- `tests/test_stateful_profiles.py`

Re-add headers to these files only together with an explicit,
owner-recorded pin-refresh decision. Pinned specification drafts (for
example `specifications/draft-observation-profile.md`) and pinned JSON
evidence are likewise unmodified.

## Vendor-neutrality exception: negotiated-admission negotiation files

The negotiated-admission profile-negotiation review files are verified to contain no
implementation- or vendor-specific references
(`tests/test_negotiated_admission_profile_negotiation.py`, forbidden token `zarc`). They
therefore carry no copyright-notice header:

- `conformance/check_profile_negotiation.mjs`
- `conformance/check_profile_negotiation.py`
- `metamodel/profile_declaration_model.mjs`
- `metamodel/profile_declaration_model.py`

## Dual-posture exception: immutable candidates

`candidates/0.1.0-candidate.1/` is an immutable review snapshot. Its
`LICENSE` file is the MIT License naming an individual contributor, and
those bytes are pinned by `governance/consumption-pin-manifest.json` and
verified against the working tree by the test suite. Per
`governance/licensing-policy-amendment.json`, existing material preserves
its original licenses and notices until individual rights clearance and
explicit relicensing. Do not add headers to, relicense, or otherwise
modify candidate files.

## SBOM

Deterministic review SBOMs are produced by `governance/sbom_generator.py`
for exact commits. SBOM licensing fields are intentionally `NOASSERTION`:
the SBOM is a review artifact and draws no license conclusion from the
presence or absence of file headers.

## Third-party text and external standards

Two third-party rights surfaces are recorded, neither of which is cleared:

- **RFC-derived keyword text.** `specifications/draft-common-vocabulary.md`
  reproduces the RFC 2119 / RFC 8179 keyword meanings. It now carries the IETF
  Trust / BCP 78 legal-provisions notice for that text, and
  `governance/rfc-keyword-rights-review.json` records the position: the notice
  is recorded, the rights question is open, and clearance is routed to the
  owner with external legal review. `tests/test_rfc_keyword_rights_notice.py`
  fails any future file that reproduces RFC keyword text without the notice.
  Nothing in this repository issues a clearance opinion on that reproduction.
- **External standard citations.** `governance/external-standards-register.json`
  records which external standards are relevant to which OAIF decisions and
  profiles, what each requires, how far OAIF's position is graded, and where
  evidence inside this repository points. The standards themselves are
  copyright- or licence-restricted documents: this repository reproduces no
  standard text, quotes no clause text, and asserts no compliance, conformity
  or certification against any of them. Grading is conservative and each row
  names what remains unverified.

Both registers are review evidence for an implementer's own assurance and
rights work. They are not a licence grant, not rights clearance and not a
statement that any OAIF artifact conforms to anything.
