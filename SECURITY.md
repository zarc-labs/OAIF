# Security reporting

Report suspected vulnerabilities through [GitHub private vulnerability reporting](https://github.com/zarc-labs/OAIF/security/advisories/new), when enabled. Include the affected commit, the affected specification, schema, conformance tool or governance tool, and sanitized reproduction information. Keep product internals, supplier exports, vehicle data and restricted third-party material out of public issues.

OAIF is a normative interface-specification repository with review-only drafts and tooling; it has no product runtime. Security-relevant scope therefore covers defects in published interface definitions, IDL/schema artifacts, conformance and review tooling, review bundles and verification workflows that could mislead an implementer or compromise verification integrity.

**Affected interface library version:** OAIF interface library `1.0.0` (the product-version authority in `CMakeLists.txt`; this tree carries no earlier published product version). Because no release is publication-authorized, report against the exact commit SHA rather than against a release tag, and treat the interface library version as a code identifier only: it is distinct from the `oaif/1.0.0` specification baseline recorded in `idl/` and from the review candidate identity `0.1.0-candidate.1`.

Report security and evidence-scope concerns separately from specification review acceptance. The [synthetic exchange review candidate](candidates/0.1.0-candidate.1/README.md) records the current byte-pinned review scope; no normative admission or production release is approved.