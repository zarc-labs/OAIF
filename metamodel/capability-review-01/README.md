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

- `vectors.json` — 6 hand-written vectors, 24 events, expected per-event
  statuses written before implementation and verified unchanged.
- `model.json` — review scope and fixture counts.
- Implementations: `metamodel/d02_capability_model.py` and
  `metamodel/d02_capability_model.mjs`; vector checks:
  `metamodel/check_d02_capability_review.mjs` and
  `conformance/check_d02_capability_review.mjs` (adds IDL cross-check).
- IDL: `idl/draft-capability-model-v1.json`.

## Limits

No capability negotiation, no entitlement or rights model, no measurement of
quality and no admission of any capability register as normative. QUALIFIED
does not mean approved, certified or safe; it only records that the review
vectors cover the capability under this draft increment.