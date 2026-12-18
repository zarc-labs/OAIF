# Semantic metamodel review increment 01

Date: 2026-12-15, extended 2026-12-18. Owner accepted the previous engineering increment and authorized continuing preparation. No exact SRS freeze, normative approval or release authorization.

## Design

A semantic contract is not an API signature, transport packet or product implementation. This review model records 32 explicit attributes in three states: REFERENCED (scoped source evidence), NOT_APPLICABLE (reasoned proposed exclusion), OPEN (unresolved/unqualified). Every attribute requires a rationale. OPEN is not a pass and NOT_APPLICABLE requires review. Identity and revision are separate from attributes. Each example references its source specification and pinned commit, existing registry identity, and candidate requirement IDs.

The model is deliberately informative: existing draft specifications, IDL, generated outputs and conformance registry remain authoritative within their present review scope. No historical contract is replaced, and no new operational contract is registered. A later canonical metamodel needs formal semantics, reviewed generation and versioned admission, not merely metadata.

## Worked examples and coverage

- Numeric scaling: signed 32-bit domains, exact rational rounding, overflow/refusal, Q16.16, no wire or ABI assumption.
- Observation envelope: dimensionless ppm, explicit availability, clock quality, domain/epoch, sequencing, and limits of provenance and freshness.
- All 16 current registry identities accounted for in the coverage index: 16 worked metadata examples and no pending mappings.
- Programme D identities mapped on 2026-12-18 (issue #57): D03 numeric and quantity semantics, D04 observation stream and D04 observation envelope extension. Each is mapped from its own registered specification and fixture family, not from a product implementation.
- Illustrative integer bounds, scaled integer, enumerations, units and clock variants separated from representation. General dimensions, affine quantities, full structured type system and float mappings remain open.
- No new rights, independent implementations or qualification evidence asserted.

Sources inspected at a3ecd16e2a326f6c0c2ed5ca1c0f6b0f8ee3afac: registry/draft-interfaces.json; draft-common-vocabulary.md; draft-numeric-profile.md; draft-stateful-profile.md; draft-observation-envelope-profile.md; idl/draft-observation-envelope-v1.json; current candidate requirements. This increment makes no new external research claim.

## Provenance of each mapping

`source_commit` is the revision the review series was opened against and is never rewritten: every row keeps it at a3ecd16e2a326f6c0c2ed5ca1c0f6b0f8ee3afac, including rows added later. `evidence_commit` records the revision at which the sources cited by that row were actually inspected. The three Programme D specifications and their fixture families did not exist at the series base pin, so those rows cite 49e1ad44fd932029b7e88148795edaae45fa3c82 instead. `tests/test_review_metamodel.py` resolves both claims against Git: every `evidence_commit` must be reachable from HEAD and must actually contain the row's specification and its registered vector file. A row can therefore never claim inspection at a revision that did not hold its sources.

The 2026-12-18 extension of `contracts.json` and `coverage.json` carries `provenance: DELEGATED_AGENT_EXECUTED_2026-12-18`. No reviewer, approver or review date is recorded for any mapping: rights clearance stays `NOT_RECORDED`, `provenance_rights` stays `OPEN` for every row, and independent review remains outstanding.

## Verification

A standalone Python structural checker and 20 positive/negative unittest cases are included. Run python -m metamodel.validate_review and python -m unittest discover -s tests -p test_review_metamodel.py. Structural checks are not operation conformance tests. CI for the stacked draft and independent review remain outstanding. Prior public research links are research leads until reverified against actual accessible source content and versions.

## Next work

Formalize portable types and unit algebra with justified bounds, analyze existing contract inconsistencies and representation limitations, and add traceable semantic test vectors. Independent review of the Programme D vectors remains outstanding: their four evaluators were authored within one programme, so agreement is review evidence rather than independently developed conformance. Continue full source/caller audit and review of overlap with external projects before admitting new semantics. The 90 requirements and their allocation remain draft, and no rights clearance is recorded for any identity.
