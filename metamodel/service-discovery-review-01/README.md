# Service discovery review increment 01 — 2026-12-16

Review only (Programme D track D05). The 90 candidate requirements and 13 registered draft contracts remain unchanged. No freeze, normative admission, certification or release authorization.

This pair completes the D05 discovery slice of plan §6.5: governed registration of exact (service, contract, revision) rows, exact-identity discovery refusals, and recursive declared-dependency availability composition. It extends the static discovery experiment in communication-review-01 with distinct refusal causes (UNKNOWN_SERVICE, UNSUPPORTED_REVISION, UNAVAILABLE, DUPLICATE_ENTRY) and dependency-composition outcomes (DEPENDENCY_UNKNOWN, DEPENDENCY_UNAVAILABLE, CYCLIC_DEPENDENCY, including self-dependency).

Synthetic in-memory semantics only: no dynamic discovery, discovery protocol, authentication, reachability probing, caching, freshness or negotiation claim. Availability is a declaration, not a measurement. Dependency resolution assumes at most one registry row per service name. Gap G11 remains OPEN_REVIEW_REQUIRED; requirements C004/C005/C085 are candidate links only.

Executed 5 registration cases, 5 discovery cases and 7 resolution cases in both language implementations (Python `metamodel/service_discovery_model.py` and Node `metamodel/service_discovery_model.mjs`); refusals verified to leave the registry unmutated. Track-level refusal vectors: `test-vectors/d05-discovery-refusals-v1.json`. Independent external mapping review remains outstanding. Run `node metamodel/check_service_discovery_review.mjs`.