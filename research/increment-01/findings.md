# Research and audit increment 01 — 2026-12-15

Status: partial evidence, review only. No normative admission, SRS freeze, external endorsement, verified mapping, or rights clearance. The source register records 22 official-source or project-source search-result screenings; the last column of substantive content is an OAIF inference, not a confirmed stakeholder statement.

## Pinned repository census

| Repository | Main commit | Tree | Tracked blobs |
| --- | --- | --- | ---: |
| OAIF | 850356c156905d2126c035e68649ca52864d4c2b | 74d591ed519e2fead6165627a46841356cf3279d | 132 |
| ZARC | e4ffab66eacf9847247d71adc8dc61fd8aaafeb2 | 4a86b68f5bd33133dd326417a6ed2fedefaabc2f | 2415 |
| ZARC-Studio | cd20f20790d3180555a50f34ceed4adf1705eb70 | 46a8e9c987aad7e84e371adb05beceed8002c58c | 742 |

All three recursive tree results were non-truncated. Total 3289 tracked blob paths; not 3289 content reviews. A rough filename filter for headers, proto/IDL/FIDL, schema JSON and API directories selected 4, 178 and 13 paths respectively. It is not a comprehensive interface inventory: it misses interfaces in source, documentation and some IDL JSON paths.

## Verified changes since earlier audit

Eight OAIF files inspected at the pinned main revision: registry/draft-interfaces.json, specifications/draft-common-vocabulary.md, specifications/draft-observation-envelope-profile.md, specifications/draft-negotiated-admission-profile.md, governance/admission-readiness.json, conformance/run_review.py, conformance/check_numeric_native.py, .github/workflows/standalone-review.yml.

- Registry now declares 13 draft contracts, all with rights clearance NOT_RECORDED. No normative admission.
- Observation envelope preserves holdover and lost clock states, provides identity and sequencing context, and avoids narrowing timestamp uncertainty. The profile still defines only dimensionless values in ppm; durable restart and exhaustion policy are out of scope.
- Negotiated admission now uses revision-specific semantic digests, representations and required/offered features. Its example validates a parsed observation envelope; this is not transport or general composition qualification.
- Native numeric checker now includes binary32 vectors and 256 deterministic differential checks. Prior missing native binary32-vector finding is addressed at source level, not freshly executed here.
- Consolidated runner selects registered review checks and validates output counts. It still has a fixed implementation adapter mapping and is not a complete normative requirements-to-verification framework.
- CI defines one Ubuntu/Python environment and offline archive inspection, SDK verification, and review interoperability. These steps do not constitute independent organizational qualification.
- Existing admission-readiness record explicitly marks required decisions not recorded and branch enforcement administration required.

## Downstream shared schema comparison

The 13 relative paths under ZARC interfaces/schemas/local-engineering/ and Studio contracts/zarc-interfaces/local-engineering/ have matching Git blob identities at the pinned commits: case, change-request, conformance, design, evidence, exchange-package, inventory, needs, permissions, requirements, verification and workspace schemas, plus registry.json. No missing or differing path in that compared directory pair. This demonstrates identical file contents at those revisions, not proof of consumer behavior, rights, or suitability for OAIF normative admission.

## Candidate requirement directions (not approved requirements)

| ID | Evidence anchors | Proposed direction | Needed evidence |
| --- | --- | --- | --- |
| NEED-C01 | SRC-001,002,014–020; OAIF-003,005,006 | Separate portable semantics from platform realization | Review actual platform integration and independent implementations |
| NEED-C02 | SRC-003; envelope profile; OAIF-012,021,022 | Typed quantities, explicit units, domain and uncertainty without representation narrowing | Mapping feasibility and boundary tests |
| NEED-C03 | SRC-005,006; negotiated admission; OAIF-019,020,138 | Revision-bound representation and feature compatibility with declared composition | Independent exchange and incompatibility evidence |
| NEED-C04 | SRC-009–011; OAIF-039–041 | Interoperable engineering observations, model and test provider semantics | Qualified mappings; avoid duplicating existing formats |
| NEED-C05 | SRC-012,013; OAIF-036–038 | Explicit trust, update and assurance evidence boundaries | Applicable legal review and separate product qualification |
| NEED-C06 | SRC-008,020,021; OAIF-023,045–058,127 | Measured resource overhead and offline reproducible scoped conformance | Representative targets and external test evidence |
| NEED-C07 | Matching shared schemas; OAIF-015,099,133 | Preserve consumer compatibility and single semantic authority during migration | Caller inspection, rights, exact admission and cutover evidence |

## Outstanding coverage

This is a first targeted sample, not a global exhaustive survey. OEM sample spans Europe, North America, China, Japan and Korea; South Asia, Africa, Middle East, Oceania, Latin America, additional vehicle categories, tiers, universities, regulatory systems, actual stakeholder interviews and full standards clause/rights review remain open. No proprietary nonpublic material accessed. No source was copied into a normative specification. Detailed source content and version review, full content and caller audit of all three repos, current CI results, reproducible execution, independent reviewers and release gates are outstanding.
