# Candidate reconciliation review (2026-12-16) — DRAFT, NON-NORMATIVE

Track D01 (Programme D) review layer over the 90 controlled candidates in
`requirements/draft-increment-01/candidates.json` (read-only). Nothing here is approved,
verified, or normatively admitted; the register remains DRAFT_NOT_APPROVED.

## Headline counts (recomputed programmatically)

| Metric | Value |
|---|---|
| Total candidates | 90 |
| Target 1.0.0 | 55 |
| Target future | 21 |
| Target pre-freeze | 13 |
| Target after admission | 1 |
| Rows without related_tests (index) | 7 |
| Rows NOT_VERIFIED (index) | 90 |

## Boundary classes (ordered classification rules in the JSON)

| Boundary class | Count | Candidate IDs |
|---|---|---|
| core_semantic_capability | 16 | OAIF-REQ-C001, OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C006, OAIF-REQ-C007, OAIF-REQ-C008, OAIF-REQ-C009, OAIF-REQ-C010, OAIF-REQ-C076, OAIF-REQ-C077, OAIF-REQ-C078, OAIF-REQ-C079, OAIF-REQ-C080, OAIF-REQ-C081 |
| cross_profile_obligation | 2 | OAIF-REQ-C026, OAIF-REQ-C027 |
| external_mapping_obligation | 6 | OAIF-REQ-C051, OAIF-REQ-C053, OAIF-REQ-C054, OAIF-REQ-C069, OAIF-REQ-C070, OAIF-REQ-C071 |
| external_migration_obligation | 1 | OAIF-REQ-C035 |
| external_recognition_obligation | 1 | OAIF-REQ-C058 |
| future_capability | 13 | OAIF-REQ-C036, OAIF-REQ-C037, OAIF-REQ-C038, OAIF-REQ-C039, OAIF-REQ-C040, OAIF-REQ-C041, OAIF-REQ-C042, OAIF-REQ-C043, OAIF-REQ-C044, OAIF-REQ-C045, OAIF-REQ-C046, OAIF-REQ-C047, OAIF-REQ-C074 |
| optional_capability_1.0.0 | 22 | OAIF-REQ-C011, OAIF-REQ-C012, OAIF-REQ-C013, OAIF-REQ-C014, OAIF-REQ-C015, OAIF-REQ-C016, OAIF-REQ-C017, OAIF-REQ-C018, OAIF-REQ-C019, OAIF-REQ-C020, OAIF-REQ-C021, OAIF-REQ-C022, OAIF-REQ-C023, OAIF-REQ-C024, OAIF-REQ-C025, OAIF-REQ-C072, OAIF-REQ-C082, OAIF-REQ-C083, OAIF-REQ-C084, OAIF-REQ-C085, OAIF-REQ-C086, OAIF-REQ-C087 |
| process_obligation | 29 | OAIF-REQ-C028, OAIF-REQ-C029, OAIF-REQ-C030, OAIF-REQ-C031, OAIF-REQ-C032, OAIF-REQ-C033, OAIF-REQ-C034, OAIF-REQ-C048, OAIF-REQ-C049, OAIF-REQ-C050, OAIF-REQ-C052, OAIF-REQ-C055, OAIF-REQ-C056, OAIF-REQ-C057, OAIF-REQ-C059, OAIF-REQ-C060, OAIF-REQ-C061, OAIF-REQ-C062, OAIF-REQ-C063, OAIF-REQ-C064, OAIF-REQ-C065, OAIF-REQ-C066, OAIF-REQ-C067, OAIF-REQ-C068, OAIF-REQ-C073, OAIF-REQ-C075, OAIF-REQ-C088, OAIF-REQ-C089, OAIF-REQ-C090 |

## Separation of the 55 targeted 1.0.0 requirements

The 55 target-1.0.0 records combine 16 core-semantic, 22 optional-capability, 2 cross-profile,
and 15 release/process obligations. They are listed exhaustively in the JSON under `targeted_1_0_0.ids`.
Future-profile obligations (21), pre-freeze process obligations (13), the single after-admission
consumer cutover (C035), and external recognition (C058) are separated out and never counted toward 1.0.0.

## External migration and mapping obligations

External mapping obligations: OAIF-REQ-C051, OAIF-REQ-C053, OAIF-REQ-C054, OAIF-REQ-C069, OAIF-REQ-C070, OAIF-REQ-C071.
External migration obligation: OAIF-REQ-C035.
These seven records correspond exactly to the index rows without related_tests minus C052,
which is a research-coverage record; all seven index rows are RESEARCH_LEAD_ONLY.

## Recorded discrepancy (honest, not fabricated)

The controlled index has 7 rows without related_tests (C051-C054, C069-C071).
Separately, review-trace-reconciliation-029.json has 64 of 90 rows with both
original_case_links and additional_partial_case_links empty. The programme plan's
64 explicit-case-link gap is confirmed; related test files are not explicit case
links. All 90 rows remain NOT_VERIFIED.

## Integration items

- Regenerating `OAIF-SRS-draft.md` (GENERATED) from this review layer is an owner integration item.
- Dependency analysis (65 NOT_YET_ANALYZED, 25 PROVISIONAL_PARTIAL) remains open.
- No candidate status, evidence, or priority may change without owner admission.
