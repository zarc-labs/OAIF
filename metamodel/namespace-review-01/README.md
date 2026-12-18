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

- Token grammar: `^[A-Za-z][A-Za-z0-9]*(?:[._-][A-Za-z0-9]+)*$` with a
  64-character bound, for namespaces and identifiers. The tightened form is
  rationaled in `idl/namespace-authority-v1.json` and is exercised by the
  `ns-label-grammar-conforming` and `ns-label-grammar-non-conforming` vectors:
  `a..b`, `a.`, `a-`, `a--b`, `.a`, a 65-character label and any embedded
  whitespace are refused as `INVALID`, while every token previously in use
  still conforms.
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

- `vectors.json` — 11 hand-written vectors, 59 events, expected per-event
  statuses written before implementation and verified unchanged.
- Authority declarations: `idl/namespace-authority-v1.json` (namespace root,
  segments, scoped uniqueness, collision handling, delegation) and
  `idl/schema-identity-v1.json` (the `urn:oaif` disclaimer and the canonical
  `$id` scheme), checked by `conformance/check_namespace_authority.mjs`.
- `model.json` — review scope and fixture counts.
- Implementations: `metamodel/namespace_model.py` and
  `metamodel/namespace_model.mjs`; vector checks:
  `metamodel/check_namespace_review.mjs` and
  `conformance/check_namespace_review.mjs` (adds IDL cross-check).
- IDL: `idl/draft-namespace-model-v1.json`.

## Limits

Uniqueness is claimed only within a declaration scope, where one scope is one
ordered replay of one event sequence: inside a scope a namespace label is
declared once and a `(namespace, identifier)` pair addresses one live entry.
Two namespaces in the same scope may reuse an identifier (the `ns-cross-namespace-qualification`
vector shows the same identifier resolving to two distinct bodies), and two
independent scopes may declare the same namespace label with different
meanings — this model replays one scope at a time and cannot see that, so it
detects no cross-namespace or cross-scope collision. Cross-scope collision
handling is therefore stated as a consumer obligation in
`idl/namespace-authority-v1.json` with `implemented_in_this_revision: false`
rather than implied by a status no evaluator emits.

There is still no global identifier space, no implicit global search, no
aliasing, no version-range semantics (see the versioning review), and no
admission of any namespace registry as normative. The namespace root, the
reserved/partner/open/illustrative segments and the delegation rule are now
declared in `idl/namespace-authority-v1.json`; that declaration is
repository-local text and obtains no registration anywhere. Formal semantics,
reviewed generation and versioned admission remain open work for a later
canonical metamodel.