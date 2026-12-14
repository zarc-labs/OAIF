# Synthetic exchange review candidate 0.1.0-candidate.1

This narrow, non-normative candidate is a byte-for-byte review copy of the ZARC synthetic recipient delivery schema. The source schema and the existing Studio copy were compared at the exact commits in manifest.json; their Git blob identities and bytes agree. ZARC continues to own the current production contract. No public namespace change, general automotive standard claim or independent qualification is implied.

## Classification

The source is publicly distributed under MIT: ZARC LICENSE and REUSE.toml at the stated source revision cover interfaces/schemas/**. The original LICENSE is retained alongside the copied schema. REUSE records copyright 2026 Susmith Manalil Radhakrishnan and ZARC contributors. This candidate contains only the schema, not product internals, private data or restricted specifications.

The schema constrains a fixed synthetic two-check delivery. Its named battery/inverter dependencies, C0 state and NOT RUN acceptance make it an experimental interoperability example, not a general vehicle interface. The twelve local-engineering schemas marked not-shared in the source coverage manifest remain outside this candidate despite byte-identical vendored copies. SDK/ABI and generated contracts remain subject to separate review.

## Semantics and limits

A valid delivery carries an exact schema identifier, a fixed mandatory capability list, and one recipient envelope. Its two nested checks must use the declared enum values, units and digest-shaped strings. Numeric limits must be strictly positive. Unknown fields are refused. Structural validation does not prove that the declared digests, engineering conclusions or recipient identity are true; no signer identity, physical measurements or acceptance can be inferred.

The conformance examples validate the published JSON Schema using an independent standard validator; they are synthetic structural tests only. No normative authority transfers until applicable rights, semantic review, immutable release and consumer qualification are completed. Existing consumers retain their original contract authority and can compare a pinned candidate offline before cutover.
