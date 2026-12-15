# Semantic metamodel review increment 01

Date: 2026-12-15. Owner accepted the previous engineering increment and authorized continuing preparation. No exact SRS freeze, normative approval or release authorization.

## Design

A semantic contract is not an API signature, transport packet or product implementation. This review model records 32 explicit attributes in three states: REFERENCED (scoped source evidence), NOT_APPLICABLE (reasoned proposed exclusion), OPEN (unresolved/unqualified). Every attribute requires a rationale. OPEN is not a pass and NOT_APPLICABLE requires review. Identity and revision are separate from attributes. Each example references its source specification and pinned commit, existing registry identity, and candidate requirement IDs.

The model is deliberately informative: existing draft specifications, IDL, generated outputs and conformance registry remain authoritative within their present review scope. No historical contract is replaced, and no new operational contract is registered. A later canonical metamodel needs formal semantics, reviewed generation and versioned admission, not merely metadata.

## Worked examples and coverage

- Numeric scaling: signed 32-bit domains, exact rational rounding, overflow/refusal, Q16.16, no wire or ABI assumption.
- Observation envelope: dimensionless ppm, explicit availability, clock quality, domain/epoch, sequencing, and limits of provenance and freshness.
- All 13 current registry identities accounted for in the coverage index: 2 worked metadata examples and 11 pending mappings.
- Illustrative integer bounds, scaled integer, enumerations, units and clock variants separated from representation. General dimensions, affine quantities, full structured type system and float mappings remain open.
- No new rights, independent implementations or qualification evidence asserted.

Sources inspected at a3ecd16e2a326f6c0c2ed5ca1c0f6b0f8ee3afac: registry/draft-interfaces.json; draft-common-vocabulary.md; draft-numeric-profile.md; draft-stateful-profile.md; draft-observation-envelope-profile.md; idl/draft-observation-envelope-v1.json; current candidate requirements. This increment makes no new external research claim.

## Verification

A standalone Python structural checker and 12 positive/negative unittest cases are included. Run python -m metamodel.validate_review and python -m unittest discover -s tests -p test_review_metamodel.py. Structural checks are not operation conformance tests. CI for the stacked draft and independent review remain outstanding. Prior public research links are research leads until reverified against actual accessible source content and versions.

## Next work

Map the remaining 11 draft contracts, formalize portable types and unit algebra with justified bounds, analyze existing contract inconsistencies and representation limitations, and add traceable semantic test vectors. Continue full source/caller audit and review of overlap with external projects before admitting new semantics. The 90 requirements and their allocation remain draft.
