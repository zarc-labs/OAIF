# D02 namespace and identifier review increment 01

Date: 2026-12-16. Programme D track D02 (semantic foundation). Draft,
review-only, non-normative. No owner approval, admission, certification or
release is claimed.

## Scope

A portable review model of qualified identifiers inside explicitly declared
namespaces. The model is provider-independent: it assumes no registry
service, transport, storage, programming language or vendor technology. It
exists to make namespace, identifier and revision semantics reviewable as
exact paired Python/JavaScript models with shared vectors.

## Rules under review

- Token grammar: `[A-Za-z][A-Za-z0-9._-]{0,63}` for namespaces and identifiers.
- Namespaces must be declared before any define/resolve/retire against them
  (`UNKNOWN_NAMESPACE` otherwise); duplicate declaration is `DUPLICATE`.
- Identifiers start at revision 1 (`BAD_FIRST_REVISION` otherwise); later
  revisions must strictly increase (`STALE_REVISION`, `DUPLICATE_REVISION`).
- Exact-revision resolution must match the recorded revision
  (`REVISION_MISMATCH`); earlier revision bodies are not retained.
- Retirement is terminal: later define, resolve and retire report `RETIRED`.
- Only the latest body is retained; no history service is implied.
- Bounded inputs: at most 128 events, revision at most 2^53-1, body at most
  256 printable ASCII characters; malformed events are `INVALID` and never
  mutate state.

## Files

- `vectors.json` — 8 hand-written vectors, 31 events, expected per-event
  statuses written before implementation and verified unchanged.
- `model.json` — review scope and fixture counts.
- Implementations: `metamodel/d02_namespace_model.py` and
  `metamodel/d02_namespace_model.mjs`; vector checks:
  `metamodel/check_d02_namespace_review.mjs` and
  `conformance/check_d02_namespace_review.mjs` (adds IDL cross-check).
- IDL: `idl/draft-namespace-model-v1.json`.

## Limits

No cross-namespace uniqueness claim, no global identifier space, no aliasing,
no version-range semantics (see the versioning review), and no admission of
any namespace registry as normative. Formal semantics, reviewed generation
and versioned admission remain open work for a later canonical metamodel.