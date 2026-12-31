# OAIF — Open Automotive Interface Framework

OAIF is a contract-only specification for portable engineering information. The sole product release identity is [VERSION](VERSION). Format identifiers and declaration versions identify their own grammar or object; they are independent of the product release identity.

## Normative specification

- [Engineering package and component passport](contract/ENGINEERING-PACKAGE.md) — [schema](contract/engineering-package.schema.json) and [example](contract/engineering-package.example.json).
- [JSON encoding](contract/ENCODING.md).
- [Contract entry point and profile selection](contract/MODULE-SET.md) — [module-set schema](contract/module-set.schema.json).
- [Typed value documents](contract/VALUE-DOCUMENT.md) — [schema](contract/value-document.schema.json) and [value cases](contract/value-document.cases.json).
- [Semantic library](contract/SEMANTICS.md) — named types, exact numerical values, quantities, units and frames.
- [Typed composition](contract/COMPOSITION.md) — static engineering assembly, port cardinality, configuration baselines and viewpoints.
- [Physical measurement documents](contract/MEASUREMENT-DOCUMENT.md) — exact quantities, uncertainty, source and observation status.
- [Timing](contract/TIMING.md) — clock domains, directed correspondences and exact engineering timing budgets.
- [Interaction](contract/INTERACTION.md) — queries, engineering tasks, events, streams and recorded typed histories.
- [Representation classifications](contract/REPRESENTATIONS.md) — exact, conditional, lossy and unsupported domains with portable value trials.

The [complete reference module set](contract/module-set.extended.example.json) demonstrates the seven selectable profiles. Portable declaration and value cases are indexed in [contract/trace.json](contract/trace.json).

## Scope

The contract defines engineering declarations and their admission rules. It does not provide a runtime, middleware, device drivers, SDK, deployment system, physical safety qualification, or technology-specific interoperability guarantee. Cross-library named-type resolution, operational control and named technology mappings are outside the defined language. Consumers must refuse unsupported documents rather than infer meanings.

No ZARC or ZARC-Studio consumer interoperability, physical qualification or runtime realization is asserted by this contract-only release candidate. Those would require evidence of the corresponding implementation, and are separate adoption milestones.

The companion verifier exercises the portable declaration, exact-value and JSON encoding cases. Publication requires the actual evidence and decisions described in [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md). See [release.json](release.json) for the tracked artifact inventory and current decision state.
