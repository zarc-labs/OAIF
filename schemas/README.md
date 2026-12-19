# Machine-readable candidate definitions

- interface.schema.json: JSON Schema Draft 2020-12 structural definition of oaif/2.0.0. All structural objects are closed except namespaced extension payloads (informational or explicitly mandatory; mandatory specifications are separately pinned and require admission). No remote schema retrieval needed by the reference checker.
- profiles.json: profile-to-required-facet registry; semantic checker resolves it.
- binding.schema.json: review-only mapping record, separate from the contract. No runtime binding generation is asserted.
- composition.schema.json: review-only graph with exact identity/version/digest and component roles; not a runtime topology or deployment descriptor.
- wire-plan.schema.json: exact per-member versioned executable slice plan, cross-checked semantically against the source.
- model-plan.schema.json and native-plan.schema.json: exact per-member restricted model or native API exercise plans. These plans cannot be interpreted as runtime admission.
- binding-catalog.schema.json: global evaluation register, with planned and executable-slice states only; no qualified state asserted.
- qualification.schema.json: offline evidence-intake report with exact catalog identity, implementation/contract pins, campaign status and artifact identities; no automatic qualification.
- review-value.schema.json: structural definition of an oaif.value/2.0.0 review value document (format, value and exactly one of type or member). Type resolution, exact ranges and value semantics remain with the semantic checker; this schema is not a runtime payload encoding.
- review-payload.schema.json: structural definition of the contract-pinned oaif.review-payload/2.0.0 offline envelope (format, exact id/version/canonical SHA-256 pin, one review value document). Canonical byte encoding, pin equality and value rules are checked separately; the envelope expresses no authentication, command authority, delivery or timing.
- Semantic rules in specification/core.md and profiles.md are additional to these schemas. A schema pass is not semantic or runtime conformance.

The specifications and schemas are versioned together. Reconcile contradictions before admission.
