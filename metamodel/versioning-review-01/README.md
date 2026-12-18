# D02 versioning policy review increment 01

Date: 2026-12-16. Programme D track D02 (semantic foundation). Draft,
review-only, non-normative. No owner approval, admission, certification or
release is claimed.

## Scope

A portable review model of three-component version policy: comparison,
change classification, compatibility and published-sequence admission. The
model is provider-independent: it assumes no package manager, toolchain,
repository or vendor technology.

## Rules under review

- Version grammar: exactly three components, each `0|[1-9][0-9]{0,4}` and
  numerically `0..65535`; no leading zeros, no build or prerelease metadata in
  this review scope. The five-digit grammar alone admits up to 99999, so the
  numeric bound is asserted separately, as every other evaluator in this
  repository does. See `idl/version-domain-v1.json` for the single version
  domain and its clause identifiers.
- `compare`: `LESS` / `EQUAL` / `GREATER`, or `INVALID`.
- `classify`: `COMPATIBLE_PATCH` (patch increase), `COMPATIBLE_MINOR` (minor
  increase), `BREAKING_MAJOR` (major increase), `UNCHANGED`, `NON_MONOTONIC`
  (decrease), or `INVALID`.
- `compatible`: `COMPATIBLE` only within the same major and non-decreasing;
  otherwise `INCOMPATIBLE` or `INVALID`.
- `admit_sequence`: a published version list must be non-decreasing;
  decreasing entries are rejected with the first offending index; at most 64
  entries; malformed members are `INVALID`.

## Files

- `vectors.json` — 25 hand-written cases with expected results written before
  implementation and verified unchanged.
- `model.json` — review scope and case count.
- Implementations: `metamodel/versioning_model.py` and
  `metamodel/versioning_model.mjs`; vector checks:
  `metamodel/check_versioning_review.mjs` and
  `conformance/check_versioning_review.mjs` (adds IDL cross-check).
- IDL: `idl/draft-versioning-policy-v1.json`.

## Limits

No prerelease/build ordering, no version-range negotiation, no dependency
resolution and no admission of any release policy as normative. Range
semantics belong with dependency negotiation review, not this increment.