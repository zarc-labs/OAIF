# Profile boundary map (2026-12-16) — DRAFT, NON-NORMATIVE

Aligns the 90 candidates with the draft candidate profile families (read-only). Families remain
PROPOSED_NOT_REGISTERED planning constructs; this map registers nothing and admits nothing.

## Family alignment

| Family | Target | Kind | Domains | Candidates |
|---|---|---|---|---|
| candidate.core | 1.0.0 | COMMON_SEMANTIC_RULES | foundation, composition | 16 |
| candidate.numeric | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | numeric | 1 |
| candidate.time | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | time | 4 |
| candidate.sequence | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | sequence | 3 |
| candidate.observation | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | observation | 3 |
| candidate.service | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | service | 3 |
| candidate.compatibility | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | compatibility | 2 |
| candidate.communication | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | communication | 4 |
| candidate.representation | 1.0.0 | OPTIONAL_CAPABILITY_FAMILY | representation | 2 |
| candidate.resources | future | OPTIONAL_CAPABILITY_FAMILY | resources | 1 |
| candidate.hardware | future | OPTIONAL_CAPABILITY_FAMILY | hardware | 1 |
| candidate.control | future | OPTIONAL_CAPABILITY_FAMILY | control | 1 |
| candidate.diagnostics | future | OPTIONAL_CAPABILITY_FAMILY | diagnostics | 2 |
| candidate.persistence | future | OPTIONAL_CAPABILITY_FAMILY | persistence | 1 |
| candidate.configuration | future | OPTIONAL_CAPABILITY_FAMILY | configuration | 1 |
| candidate.deployment | future | OPTIONAL_CAPABILITY_FAMILY | deployment | 1 |
| candidate.execution | future | OPTIONAL_CAPABILITY_FAMILY | execution | 2 |
| candidate.simulation | future | OPTIONAL_CAPABILITY_FAMILY | simulation | 1 |
| candidate.measurement | future | OPTIONAL_CAPABILITY_FAMILY | measurement | 2 |
| candidate.accelerator | future | OPTIONAL_CAPABILITY_FAMILY | accelerator | 1 |
| candidate.offboard | future | OPTIONAL_CAPABILITY_FAMILY | offboard | 1 |
| candidate.engineering | future | OPTIONAL_CAPABILITY_FAMILY | engineering | 2 |
| candidate.network | future | OPTIONAL_CAPABILITY_FAMILY | network | 1 |

## Boundary classes across all 90 candidates

| Boundary class | Count |
|---|---|
| core_semantic_capability | 16 |
| cross_profile_obligation | 2 |
| external_mapping_obligation | 6 |
| external_migration_obligation | 1 |
| external_recognition_obligation | 1 |
| future_capability | 13 |
| optional_capability_1.0.0 | 22 |
| process_obligation | 29 |

## Coverage

- 35 candidate domains; 24 map onto the 23 draft families' 24 domains.
- 34 candidates sit in domains without a family (process, mapping, adoption, or roadmap obligations).
- Domains without a family: adoption, bindings, conformance, documentation, governance, mapping, migration, repository, requirements, research, roadmap.

## Tensions and observations

- Target tension: OAIF-REQ-C026 (resources) record target 1.0.0 vs family candidate.resources target future.
- candidate.core covers foundation+composition (16 candidates, all target 1.0.0); Core is semantic, not executable.
- Candidate OAIF-REQ-C026 (resources, target 1.0.0) sits against the future-target candidate.resources family; the family note keeps resource evidence as an applicable release/process obligation.
- The bindings domain (OAIF-REQ-C027) has no candidate profile family; binding scope obligations remain release/process level.
- 11 candidate domains (adoption, bindings, conformance, documentation, governance, mapping, migration, repository, requirements, research, roadmap) carry no profile family; they are process, mapping, or adoption obligations rather than capability profiles.
- The six external mapping obligations (C051, C053, C054, C069, C070, C071) and the consumer cutover (C035) are excluded from capability profile boundaries.
- No map entry changes any family, target, or status; all remain PROPOSED_NOT_REGISTERED / DRAFT_NOT_APPROVED.

## Integration items

- Any family promotion, registration, or target change is an owner decision, not a track action.
- The C026/C027 boundary questions feed the future profile-design review track.
