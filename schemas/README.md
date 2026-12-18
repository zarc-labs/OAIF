# Machine-readable candidate definitions

- interface.schema.json: JSON Schema Draft 2020-12 structural definition of oaif/2.0.0. All structural objects are closed except namespaced informational extension content. No remote schema retrieval needed by the reference checker.
- profiles.json: profile-to-required-facet registry; semantic checker resolves it.
- binding.schema.json: review-only mapping record, separate from the contract. No runtime binding generation is asserted.
- Semantic rules in specification/core.md and profiles.md are additional to these schemas. A schema pass is not semantic or runtime conformance.

The specifications and schemas are versioned together. Reconcile contradictions before admission.
