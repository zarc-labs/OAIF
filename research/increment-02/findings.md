# Research and candidate requirements increment 02

Date: 2026-12-15. **Review only.** This is not a frozen SRS, normative specification, proof of global coverage, or release approval.

## Results

- 12 public web search result source records, including cross-standard topics and additional examples from India, Brazil, Saudi Arabia and Australia. These supplement PR #83; overlap with earlier sources is intentional verification, not a count of unique worldwide sources.
- Pinned OAIF main revision 850356c156905d2126c035e68649ca52864d4c2b: additional inspection of specifications/draft-governed-service-profile.md, specifications/draft-envelope-json-profile.md, specifications/draft-measurement-diagnostic-profiles.md, idl/draft-observation-envelope-v1.json and governance/draft_registry.py.
- 50 initial candidate requirements with acceptance criteria and method; 120/140 decisions have at least one candidate reference and 20 have none. A link does not establish full derivation or fulfillment.
- Provisional allocations: 1.0.0: 34; after admission: 1; future: 12; pre-freeze: 3.

## Source findings and dispositions

| Finding | Evidence | Disposition |
| --- | --- | --- |
| Common communication semantics already exist in other ecosystems | R02-S04 | Compare actual protocol behavior and rights before designing new communication definitions |
| Vehicle data catalog already exists | R02-S03 | Evaluate vocabulary mappings; avoid duplicating a catalog without justification |
| Engineering test and recording formats exist | R02-S05, S06, S07 | Separate portable provider semantics from file formats and simulator algorithms |
| Governance of service dependencies exists in a review draft | draft-governed-service-profile.md | Retain and examine dependency cascade and explicit recovery; no resource admission, external time trust or authorization established |
| Canonical JSON is limited to one synthetic envelope | draft-envelope-json-profile.md | Retain scoped representation; do not treat as general transport or canonicalization standard |
| Measurement and diagnostic profiles distinguish host, target and supplied evidence | draft-measurement-diagnostic-profiles.md | Preserve these distinctions; diagnostic correlation is metadata-only and does not establish validity or clock alignment |
| Envelope IDL defines one narrow unit and integer range | draft-observation-envelope-v1.json | General semantic type/quantity metamodel remains a candidate design gap |
| Draft registry validates fixture identities and review checks | governance/draft_registry.py | Extend requirements-level traceability and independent qualification without replacing working draft infrastructure |

## Next audit and requirements work

Complete content-level repository and caller review, validate actual stakeholder needs, review additional regions and sources (especially Africa and unrepresented vehicle categories), map requirements to individual needs/source evidence, refine atomicity, assign dependencies and priorities, identify measurable profile-specific bounds, and obtain independent review. No external standards text is incorporated. Current contract authority remains ZARC. All candidate evidence states remain NOT_VERIFIED.

This branch is based on PR #82 to use the exact 140-decision record. PR #83 is separate research evidence. Reconcile both path-ledger updates during integration; never discard prior evidence or bypass review.
