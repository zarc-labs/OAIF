# D02 capability and quality review increment 01

Date: 2026-12-16. Programme D track D02 (semantic foundation). Draft,
review-only, non-normative. No owner approval, admission, certification or
release is claimed.

## Scope

A portable review model of declared provider capabilities with a review-status
quality ladder. The model is provider-independent: it assumes no runtime,
transport, operating system or vendor technology, and quality labels describe
review standing only — they are not certifications, measurements, service
level agreements or admission decisions.

## Rules under review

- Capability token grammar: `[A-Za-z][A-Za-z0-9._-]{0,63}`; duplicate
  declaration is `DUPLICATE`.
- Modes: `read`, `write`, `configure`, `diagnose`. Invocation must match the
  declared mode (`MODE_MISMATCH` otherwise); unknown capability is
  `UNDEFINED`.
- Quality ladder: `UNREVIEWED` -> `SELF_DECLARED` -> `QUALIFIED`. Annotation
  may only move up the ladder (`NO_CHANGE` at the same level,
  `DOWNGRADE_REFUSED` below it); because retirement is terminal, correcting a
  retired capability requires declaring it under a new identifier.
- Retirement is terminal: invoke and annotate report `RETIRED`.
- Bounded inputs: at most 128 events; malformed events are `INVALID` and
  never mutate state.

## Files

- `vectors.json` — 6 vectors, 24 events, with an `oracle_provenance` block.
  Earlier revisions of this README stated that the expected per-event statuses
  were "written before implementation and verified unchanged". **That claim is
  not supported by the repository history and is withdrawn.** `vectors.json`,
  `metamodel/capability_model.py`, `metamodel/capability_model.mjs`, both
  `check_capability_review.mjs` harnesses and
  `idl/draft-capability-model-v1.json` were first committed together in
  `e1abca8` (2026-12-16 12:15), so git cannot show that any expectation preceded
  the code it locks. The vectors are therefore classified
  `IMPLEMENTATION_CAPTURED` with `independent_signoff: NOT_RECORDED`: they are
  behavior-locking regression captures of this repository's own implementation,
  not an independent oracle. The rules they exercise are stated above and in the
  IDL, but re-deriving each expected status from those rules (and recording an
  independent sign-off) is an open item, not a completed one.
- `model.json` — review scope and fixture counts.
- Implementations: `metamodel/capability_model.py` and
  `metamodel/capability_model.mjs`; vector checks:
  `metamodel/check_capability_review.mjs` and
  `conformance/check_capability_review.mjs` (adds IDL cross-check).
- IDL: `idl/draft-capability-model-v1.json`.

## Limits

No capability negotiation, no entitlement or rights model, no measurement of
quality and no admission of any capability register as normative. QUALIFIED
does not mean approved, certified or safe; it only records that the review
vectors cover the capability under this draft increment.