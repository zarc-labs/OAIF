# Release checklist

The OAIF distribution is an interface specification, schemas and portable conformance corpus, not a shipping runtime or a consumer product. Release readiness is evaluated against the scope and claims of the OAIF distribution itself.

Required before publishing:

- All defined normative rules are traceable to passing and refusing portable cases; the declared corpus, observed counts and exact artifact inventory agree.
- The complete admitted source revision passes reproducible structural, semantic, exact-value and encoding corpus checks using the pinned companion verifier. Hosted results must be associated with that exact revision.
- Full normative structural and semantic conformance is measured by a separately implemented verifier. Same-author checks and a green hosted run are not independent review.
- Release claims identify their supported domain and refusal boundaries. Consumer implementation, hardware calibration, runtime behavior and interoperability are not preconditions for a contract-only publication **unless claimed** by that publication. Any such claim requires actual evidence from exact corresponding implementations.
- Rights decision and independent review are recorded by the responsible people.
- Publication owner authorizes the exact revision and distribution.

The product's sole version source is VERSION. Neither a green CI result nor a version declaration alone constitutes publication permission. Unimplemented future extensions are not a claim of the current specification. Unsupported documents are refused rather than interpreted using undocumented behavior.
