# Machine-readable candidate definitions

- interface.schema.json: JSON Schema Draft 2020-12 structural definition of oaif/3.0.0. All structural objects are closed except namespaced extension payloads (informational or explicitly mandatory; mandatory specifications are separately pinned and require admission). No remote schema retrieval needed by the reference checker.
- profiles.json: profile-to-required-facet registry; semantic checker resolves it.
- profiles.schema.json: structural gate over profiles.json, including its registry dialect label; the cross-entry rules between profiles stay in the semantic checker.
- binding.schema.json: review-only mapping record, separate from the contract. No runtime binding generation is asserted.
- composition.schema.json: review-only graph with exact identity/version/digest and component roles; not a runtime topology or deployment descriptor.
- architecture-deployment.schema.json: structural gate over an authored deployment document -- named components on named hosts with their contract, placement, execution, timing, state and interface requirements, and the joins between them. It describes describability, not support: no deployment admitted by it is a measurement of a real ECU, hypervisor, scheduler or cloud service, and nothing here schedules, places or admits a deployment.
- provider-offer.schema.json and consumer-requirement.schema.json: review-only engineering-input records naming an exact contract and binding pin, capability subset, bounded operating needs, identity, evidence reference and validity interval; not trusted advertisements, discovery entries or deployment authorizations.
- wire-plan.schema.json: exact per-member versioned executable slice plan, cross-checked semantically against the source.
- model-plan.schema.json and native-plan.schema.json: exact per-member restricted model or native API exercise plans. These plans cannot be interpreted as runtime admission.
- binding-catalog.schema.json: global evaluation register, with planned and executable-slice states only; no qualified state asserted.
- qualification.schema.json: offline evidence-intake report with exact catalog identity, implementation/contract pins, campaign status and artifact identities; no automatic qualification.
- value.schema.json and review-payload.schema.json: portable review value and exact contract-pinned envelope structure; semantic checking against the contract is also required.
- baseline.schema.json: file inventory and digest manifest for the non-normative candidate freeze.
- Semantic rules in specification/core.md and profiles.md are additional to these schemas. A schema pass is not semantic or runtime conformance.

Each file here declares its canonical identity under the one base https://zarc-labs.github.io/OAIF/schemas/3/, and a schema may reference a sibling of that set by its bare file name instead of restating it: review-payload.schema.json references value.schema.json for the review document it wraps, so the envelope cannot decide differently from the schema the checker applies to the same bytes. A schema that carries such a reference is therefore not self-contained: resolving it needs the referenced file. The published site serves every file in this directory at that same base, so the set is served together, and the reference checker resolves it from the repository checkout without retrieving anything, refusing a missing sibling as an incomplete checkout rather than validating a document against nothing. Reference resolution carries no normative weight: it admits nothing, approves nothing and qualifies nothing.

The specifications and schemas are versioned together. Reconcile contradictions before admission.
