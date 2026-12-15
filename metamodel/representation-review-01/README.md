# Representation review increment 01 — 2026-12-15

Review only. The 90 candidate requirements and 13 registered draft contracts remain unchanged. No freeze, normative admission or release authorization.

The existing observation-envelope canonical JSON is deliberately scoped to ASCII identifiers and bounded nonnegative values up to 2^53-1. It is not replaced or generalized here. This separate synthetic sample explores full signed and unsigned 64-bit domains, conditional value presence and exact cross-language representation. The same sample can be expressed in canonical decimal-string JSON or fixed big-endian bytes. The external context supplies exact semantic identity and revision. The byte format is represented as lowercase hex only in fixtures and review helper interfaces; no networking or native ABI is implied.

Executed 16 round trips (each includes encode and decode), 15 encoding refusals and 17 decoding refusals in the JS module body before commit. Added a separately coded Python implementation and shared fixtures. Python and actual ESM/Node driver execution require separate verification; no independent organizational evidence is claimed. G06 remains open. General structured-type generation, arbitrary precision policies, float representation, external vocabulary mappings, full observation adaptation and independent qualification are outstanding.

Run node metamodel/check_representation_review.mjs and python -m unittest discover -s tests -p test_representation_review.py.
