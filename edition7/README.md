# OAIF Edition 7 candidate — semantic library

Target release: 7.0.0. Candidate increment: 7.0.0-rc.5. Publication blocked. Existing Edition 6 remains the authoritative bundle release pending complete migration and review.

This increment adds a proposed contract-only semantic library, schema, one fictional reference library, 33 declaration cases, 14 exact value cases, 13 library compatibility cases, traceability and an explicit remaining-work register. The second increment adds typed static composition and exact local time-domain declarations. The third increment adds an integrated module set and three scoped profile declarations. The fourth increment adds read-only query/outcome declarations, abstract representation classifications and two optional profiles. No runtime, SDK, execution service or product qualification is included.

- [Language](SEMANTICS.md)
- [Schema](semantic-library.schema.json)
- [Reference library](semantic-library.example.json)
- [Declaration cases](semantic-library.cases.json)
- [Value cases](semantic-library.values.json)
- [Compatibility](COMPATIBILITY.md)
- [Compatibility cases](semantic-library.compatibility-cases.json)
- [Composition language](COMPOSITION.md) and [schema](composition.schema.json)
- [Composition cases](composition.cases.json)
- [Timing language](TIMING.md) and [schema](timing.schema.json)
- [Timing declaration cases](timing.cases.json) and [value cases](timing.values.json)
- [Module set](MODULE-SET.md), [schema](module-set.schema.json), [example](module-set.example.json) and [cases](module-set.cases.json)
- [Interaction](INTERACTION.md), [schema](interaction.schema.json), [cases](interaction.cases.json)
- [Representations](REPRESENTATIONS.md), [schema](representations.schema.json), [cases](representations.cases.json)
- [Expanded module set](module-set.extended.example.json) and [cases](module-set.extended.cases.json)
- [Edition transition carrier](EDITION-TRANSITION.md), [schema](edition-transition.schema.json), [inventory](edition-transition.inventory.json) and [cases](edition-transition.cases.json)
- [Implementer and release gates](RELEASE-GATES.md)
- [Trace register](trace.json)
- [Work register](work.json)
- [Candidate state](release-candidate.json)

Focused local diagnostics matched 33/33 declaration, 14/14 value and 13/13 structural compatibility expected outcomes; second increment 22/22 composition declarations, 15/15 timing declarations and 9/9 timing value outcomes; third increment 16/16 focused module-set outcomes. Fourth increment: 14/14 query, 13/13 representation and 9/9 focused expanded profile cases matched. Prior results were not rerun as a complete regression in this increment. This was authored and exercised in the same engineering session; it is not independent conformance, a pinned external verifier run, downstream acceptance or release approval. The existing Edition 6 version and publication records remain unchanged.

The fifth increment adds the conservative Edition 6 transition carrier; the normative source remains applicable and a native conversion is not asserted.

The local companion structural check matched all 134 declaration-schema expectations, found 170 unique traceable case IDs, and preserved all nine Edition 6 reference bundles as JSON values. This does not evaluate native migration, all semantic cases, or independent conformance.
