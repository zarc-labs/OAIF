# OAIF documentation index

> **Document:** OAIF-DOC-INDEX · **Version:** 1.0.0 · **Status:** DRAFT — review documentation index

Everything linked here is non-normative review material unless a document
says otherwise. No normative specification, production release or rights
clearance is approved; see the [status banner in the README](../README.md)
and [GOVERNANCE.md](../GOVERNANCE.md).

## Getting started

| Document | Purpose |
| --- | --- |
| [../README.md](../README.md) | Project overview, quickstart, verification commands, provenance and transition |
| [../GOVERNANCE.md](../GOVERNANCE.md) | Governance model, SemVer target, preserve-published-identifiers policy |
| [../LICENSING.md](../LICENSING.md) | Licensing posture: Apache-2.0, SPDX headers, frozen-evidence and candidate exceptions |
| [../CODE_OF_CONDUCT.md](../CODE_OF_CONDUCT.md) | Contributor Covenant 2.1 with private-advisory enforcement |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | Contribution and review process |
| [../SECURITY.md](../SECURITY.md) | Security reporting |
| [../SUPPORT.md](../SUPPORT.md) | Support channels |
| [../CHANGELOG.md](../CHANGELOG.md) | Keep a Changelog record plus historical milestones |

## Specifications and conformance

| Document | Purpose |
| --- | --- |
| [../specifications/README.md](../specifications/README.md) | OAIF-STD-001..020 specification registry and content-frozen draft map |
| [spec-template.md](spec-template.md) | Authoring template: header block, RFC 2119/8179 keywords, conformance criteria |
| [draft-conformance-guide.md](draft-conformance-guide.md) | Standalone conformance execution and adoption guide |
| [draft-c-binding.md](draft-c-binding.md) | Draft C binding review |
| [draft-consumer-adoption.md](draft-consumer-adoption.md) | Consumer adoption review input |
| [shared-interface-review.md](shared-interface-review.md) | Shared source review across the estate |

## Programme D track reports (`prog-d/`)

Track reports and ownership records for review increments D01–D09
(`D0N-track-report.md`, `D0N-ownership.json` for N = 1..9):

[D01](prog-d/D01-track-report.md) ·
[D02](prog-d/D02-track-report.md) ·
[D03](prog-d/D03-track-report.md) ·
[D04](prog-d/D04-track-report.md) ·
[D05](prog-d/D05-track-report.md) ·
[D06](prog-d/D06-track-report.md) ·
[D07](prog-d/D07-track-report.md) ·
[D08](prog-d/D08-track-report.md) ·
[D09](prog-d/D09-track-report.md)

## Programme E track report (`prog-e/`)

[E08 release engineering](prog-e/E08-track-report.md) with its ownership
record.

## Review records and campaign reviews

| Document | Purpose |
| --- | --- |
| [d01-requirements-specification-review-2026-12-16.md](d01-requirements-specification-review-2026-12-16.md) | D01 requirements/SRS review |
| [d08-verification-disposition-review.md](d08-verification-disposition-review.md) | D08 verification disposition review |
| [d09-publication-infrastructure-review.md](d09-publication-infrastructure-review.md) | D09 publication infrastructure review |
| [e08-release-engineering.md](e08-release-engineering.md) | E08 release engineering review |
| [communication-python-review.md](communication-python-review.md) | Governed-communication Python review |
| [compatibility-python-review.md](compatibility-python-review.md) | Compatibility Python review |
| [observation-projection-review.md](observation-projection-review.md) | Observation projection review |
| [outcome-python-review.md](outcome-python-review.md) | Outcome Python review |
| [sequence-continuity-and-trace-review.md](sequence-continuity-and-trace-review.md) | Sequence continuity and trace review |
| [semantic-campaign-review.md](semantic-campaign-review.md) | Semantic review campaign record |
| [semantic-integration-review.md](semantic-integration-review.md) | Semantic integration review |
| [semantic-metamodel-index-review.md](semantic-metamodel-index-review.md) | Semantic metamodel index review |
| [semantic-profile-reconciliation-2026-12-15.md](semantic-profile-reconciliation-2026-12-15.md) | Semantic profile reconciliation |
| [semantic-release-scope-review.md](semantic-release-scope-review.md) | Semantic release scope (byte-pinned artifact scope) |
| [interop-profile-qualification-2026-12-17.md](interop-profile-qualification-2026-12-17.md) | Interop profile qualification review input |
| [unified-native-sdk-review.md](unified-native-sdk-review.md) | Unified native SDK review |
| [registered-review-execution-successor.md](registered-review-execution-successor.md) | Registered review execution successor record |

## Research increments (`../research/`)

The `research/increment-*` directories hold historical review increments.
Their zero-padding is inconsistent (`increment-01`…`increment-04` are
two-digit; `increment-024`, `increment-025` are three-digit). The
directories are intentionally **not** renamed: their paths are referenced
by hash-pinned review evidence
(`requirements/draft-increment-01/srs-candidate-preview-026.json` and
related records) and by blob-pinned tests
(`tests/test_external_alternatives_024.py`,
`tests/test_external_mapping_025.py`,
`tests/test_srs_candidate_preview_026.py`), so any rename would break the
pinned evidence chain. Map for future normalization (owner decision with
pin refresh): `increment-001`←`increment-01`, `increment-002`←`increment-02`,
`increment-003`←`increment-03`, `increment-004`←`increment-04`,
`increment-024`/`increment-025` unchanged.