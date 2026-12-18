# Candidate requirements and verification trace

Status values below describe evidence scope, never product acceptance. Every requirement has an identifier, observable intent and planned/checkable evidence. "Reference check" refers only to the local authoring checker and its tests; independent and target-level qualification remain NOT RUN.

| ID | Proposed obligation | Evidence/assessment |
| --- | --- | --- |
| OAIF2-001 | One implementation-independent contract model | Architecture/core/schema; inspect |
| OAIF2-002 | Human-readable controlled YAML and equivalent JSON | Reference check: test_yaml_json_equivalent |
| OAIF2-003 | Deterministic canonical JSON and digest | test_canonical_sorting_and_utf8; independent cross-language reproduction pending |
| OAIF2-004 | Reject ambiguous, duplicate, malformed and oversized inputs | test_bad_source, test_oversize |
| OAIF2-005 | Stable domain identity and independent contract/version dialect | test_structural_errors |
| OAIF2-006 | Closed core type system, unresolved/cyclic reference refusal; external formats explicitly pinned | test_type_errors |
| OAIF2-007 | Bounded structures, enum/union, nullable/optional distinction | test_all_examples, test_type_errors; independent payload implementation pending |
| OAIF2-008 | Exact numeric limits and no silent precision loss | test_exact_ranges; wire tests pending |
| OAIF2-009 | Describe property, operation, action, event and stream | test_all_examples; behavioral trace pending |
| OAIF2-010 | Async delivery, lifecycle and cancellation semantics | test_lifecycle_and_adapt, test_trust_and_effects; runtime cancellation campaign pending |
| OAIF2-011 | Compose profiles and reject incompatible declarations | test_profile_registry_alignment_and_coverage, test_profile_conflict |
| OAIF2-012 | Finite resource requirements for embedded and high-volume data | test_profile_conflict, test_all_examples; target resource proof pending |
| OAIF2-013 | Real-time timing and clock domains declared separately | test_profile_conflict, test_hard_realtime_discovery; measurement pending |
| OAIF2-014 | Explicit caller-visible state and recovery | test_lifecycle_and_adapt; runtime trace pending |
| OAIF2-015 | Explicit trust and permission requirements | test_trust_and_effects; enforcement pending |
| OAIF2-016 | Physical effects require safety and timing constraints | test_trust_and_effects; independent safety assessment pending |
| OAIF2-017 | Declare distributed discovery and partition behavior | test_hard_realtime_discovery; network failure tests pending |
| OAIF2-018 | Restrict adaptation to approved choices | test_lifecycle_and_adapt; dynamic selection testing pending |
| OAIF2-019 | AI model identity, uncertainty, resource and fallback requirements | test_all_examples; model/evaluation evidence pending |
| OAIF2-020 | Agent capability and effect restrictions | test_trust_and_effects; runtime authorization pending |
| OAIF2-021 | Device-aware tensor, buffer ownership and synchronization | test_buffer_and_frames, test_all_examples; target measurement pending |
| OAIF2-022 | Robot frame/time semantics | test_buffer_and_frames; physical qualification pending |
| OAIF2-023 | Clock-aware simulation and replay | test_lifecycle_and_adapt; simulation reproduction pending |
| OAIF2-024 | Diagnostics correlation and privacy | test_all_examples; system tests pending |
| OAIF2-025 | Optional binding with exact source reference and declared loss | test_binding_example, test_binding_errors; all actual adapter conformance pending |
| OAIF2-026 | Explicit conservative change classification | test_comparison; stronger directional proof pending |
| OAIF2-027 | Offline authoring and role-appropriate generated views | test_cli; customer usability tests pending |
| OAIF2-028 | No mandatory runtime, cloud, vendor or AI | Architecture review; independent consumer implementations pending |
| OAIF2-029 | External standards evaluation, licensing and provenance | references and governance; rights clearance pending |
| OAIF2-030 | No silent release admission, certification or cutover | release-gates.json; exact independent approval required |
| OAIF2-031 | Portable review-value validation without mandatory runtime encoding | test_value campaign; independent payload implementation pending |
| OAIF2-032 | Preserve exact external type artifact identity, media type and bounds; refuse unassessed content | test_external_schema, test_inspect_cli; external checker pending |
| OAIF2-033 | Unknown mandatory semantic extensions fail closed; informational data preserved | test_required_extension; independent extension admission pending |
| OAIF2-034 | Explicit member availability and blocked required mapping disposition | test_required_and_optional_mapping; provider capability enforcement pending |
| OAIF2-035 | Offline exact-pinned composition with independent profiles, resolved required roles and explicit blocked state | test_composition_schema_and_example, test_composition_missing_and_wrong_connections, test_composition_exact_pin, test_composition_cli; system qualification pending |

Further domain-specific requirements should be derived from rights-cleared OEM/supplier use cases and reviewed with stakeholders. These 35 candidate obligations establish the architecture and reference-tool scope; they are not a claim that every possible automotive interface has been cataloged.
