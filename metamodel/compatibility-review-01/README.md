# Compatibility and capability composition review increment 01

Date: 2026-12-15. Owner authorized continued preparation. No exact SRS freeze, normative approval or release authorization.

Preserves all 90 candidate requirements and 13 registered draft contracts. The 23 proposed profile families are represented with synthetic exact revision 0.1.0 and explicit dependency references; three fixture-only descriptors exercise version-specific features and exclusions. These revisions are planning examples, not published contract versions. Composition does not auto-enable any feature or dependency. The validator rejects missing or conflicting selections and malformed dependency graphs. No runtime resource or safety claims.

Negotiation follows the existing review helper's exact common revision, digest pin, shared representation and required-feature semantics. The highest eligible numerical revision is selected. Digest strings in fixtures are synthetic, not actual release hashes, and matching a digest does not establish trust or validator availability. A separate six-dimensional compatibility matrix records four investigated relationships; every dimension is NOT_QUALIFIED. No automatic source, ABI, wire, timing or behavioral equivalence is inferred.

Executed 16 composition cases, 18 negotiation cases and 7 invalid registry cases in the JS module body before committing. The Python test compares the existing negotiation helper for all applicable cases, but repository CI has not yet run it. Exact dependency revision handling is a review subset: version ranges, multi-revision deployments, concrete resource composition, admission and complete representation mappings are outstanding. G05/G06 remain open. No external research claim. Sources: conformance/negotiated.py, specifications/draft-negotiated-admission-profile.md, specifications/draft-envelope-json-profile.md and requirements/draft-increment-01/profile-families.json at f6306d6a3ce14ea9ef7fe9d2e3a2c17bb9474c3b.

Run node metamodel/check_compatibility_review.mjs or python -m unittest discover -s tests -p test_compatibility_review.py.
