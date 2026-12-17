# OAIF specification registry

> **Document:** OAIF-STD-REG · **Version:** 1.0.0 · **Status:** DRAFT — registry of review proposals, not a normative admission

This registry maps stable OAIF specification identifiers (`OAIF-STD-0NN`)
to the specification drafts under `specifications/`. The identifiers are
stable navigation handles only: they do not admit anything normatively,
create contract IDs, or replace the draft interface registry
(`registry/draft-interfaces.json`), which remains the single record of
provisional `draft.oaif.*` contracts and their review checks. New
specifications MUST follow [`docs/spec-template.md`](../docs/spec-template.md)
(title, stable ID, version, status, normative-keywords section,
conformance criteria) and MUST be added to the table below. Filenames are
deliberately unchanged; the stable ID is the canonical reference.

Normative keywords (`MUST`, `SHOULD`, `MAY`, ...) used across these
drafts carry the meanings defined by RFC 2119 as clarified by RFC 8179,
per the [normative-keywords section of
`draft-common-vocabulary.md`](draft-common-vocabulary.md#normative-keywords-rfc-2119-and-rfc-8179).
English is the sole normative language of OAIF specifications;
translations are non-normative aids.

## Identifier registry

| Stable ID | File | Provisional contract ID(s) | Version | Status |
| --- | --- | --- | --- | --- |
| OAIF-STD-001 | `draft-binary32-profile.md` | `draft.oaif.binary32-conversion/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-002 | `draft-common-outcome-model.md` | unregistered | 1.0.0 | DRAFT — review only |
| OAIF-STD-003 | `draft-common-vocabulary.md` | unregistered | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-004 | `draft-d03-numeric-semantics.md` | `draft.oaif.d03-numeric-semantics/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-005 | `draft-d04-observation-envelope-extension.md` | `draft.oaif.observation-envelope-extension/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-006 | `draft-d04-observation-stream.md` | `draft.oaif.observation-stream/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-007 | `draft-dependency-model.md` | unregistered | 1.0.0 | DRAFT — review only |
| OAIF-STD-008 | `draft-envelope-json-profile.md` | `draft.oaif.envelope-json/1` | 1.0.0 | DRAFT — review representation |
| OAIF-STD-009 | `draft-floating-point-model.md` | unregistered | 1.0.0 | DRAFT — review only |
| OAIF-STD-010 | `draft-governed-service-profile.md` | `draft.oaif.governed-service/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-011 | `draft-measurement-diagnostic-profiles.md` | `draft.oaif.resource-measurement/1`, `draft.oaif.diagnostic-correlation/1` | 1.0.0 | DRAFT — review proposals |
| OAIF-STD-012 | `draft-negotiated-admission-profile.md` | `draft.oaif.negotiated-admission/1` | 1.0.0 | DRAFT — review only |
| OAIF-STD-013 | `draft-numeric-profile.md` | `draft.oaif.numeric-scaling/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-014 | `draft-observation-envelope-profile.md` | `draft.oaif.observation-envelope/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-015 | `draft-observation-profile.md` | `draft.oaif.observation/1` | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-016 | `draft-physical-quantity-model.md` | unregistered | 1.0.0 | DRAFT — review only |
| OAIF-STD-017 | `draft-portable-type-model.md` | unregistered | 1.0.0 | DRAFT — review only |
| OAIF-STD-018 | `draft-semantic-profile.md` | unregistered | 1.0.0 | DRAFT — review proposal |
| OAIF-STD-019 | `draft-stateful-profile.md` | `draft.oaif.clock-quality/1`, `draft.oaif.compatibility/1`, `draft.oaif.record-sequence/1`, `draft.oaif.service-lifecycle/1` | 1.0.0 | DRAFT — review proposals |
| OAIF-STD-020 | `draft-structured-type-model.md` | unregistered | 1.0.0 | DRAFT — review increment 2 |

Version 1.0.0 is the initial registry version for every draft; a draft
version is bumped when its content changes in a reviewed wave.

## Content-frozen drafts

The following drafts are byte-frozen by committed review evidence that
the test suite verifies against the current tree; their bytes (and
therefore any header-block retrofit) change only through an
owner-recorded pin-refresh decision, the same mechanism documented in
[`LICENSING.md`](../LICENSING.md):

| File | Frozen by (enforced) |
| --- | --- |
| `draft-binary32-profile.md` | `governance/semantic-release-scope-review.json`; `governance/source-audit-019.json` |
| `draft-d03-numeric-semantics.md` | `governance/semantic-release-scope-review.json` |
| `draft-d04-observation-envelope-extension.md` | `governance/semantic-release-scope-review.json` |
| `draft-d04-observation-stream.md` | `governance/semantic-release-scope-review.json` |
| `draft-envelope-json-profile.md` | `governance/semantic-release-scope-review.json`; conformance interop campaign digest |
| `draft-governed-service-profile.md` | review-evidence index; trace reconciliation; release scope |
| `draft-measurement-diagnostic-profiles.md` | `governance/source-audit-019.json`; review-evidence index; trace reconciliation; release scope |
| `draft-negotiated-admission-profile.md` | `governance/semantic-release-scope-review.json` |
| `draft-numeric-profile.md` | `governance/source-audit-019.json`; release scope |
| `draft-observation-envelope-profile.md` | `governance/source-audit-020.json`; review-evidence index; trace reconciliation; release scope |
| `draft-observation-profile.md` | `governance/source-audit-019.json`; release scope |
| `draft-stateful-profile.md` | review-evidence index; trace reconciliation; release scope |

`governance/semantic-release-scope-review.json` is verified by
`tests/test_semantic_release_scope.py`, which requires the HEAD bytes of
each pinned artifact to equal its bytes at the recorded reference
commit. The review-evidence and trace-reconciliation pins are enforced
by `tests/test_consolidated_evidence.py` and
`tests/test_trace_reconciliation_review.py`; the source-audit pins by
`tests/test_source_audit_019.py` / `tests/test_source_audit_020.py`.

`draft-common-vocabulary.md` (OAIF-STD-003) was likewise pinned by
`governance/source-audit-019.json`; its RFC 2119/817 keywords wave added
a reviewed successor under the documented successor-chain mechanism in
that test, and it now carries the uniform header block. The remaining
drafts have been retrofitted with the uniform status header block of
[`docs/spec-template.md`](../docs/spec-template.md).