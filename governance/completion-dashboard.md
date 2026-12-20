# OAIF completion dashboard

Derived from `governance/completion-register.json` by `python -m oaif register-build`.
The numbers here are a rendering: a row moves only when the register says it moves, and
the register derives what it can from `specification/requirements.md`,
`bindings/catalog.json`, the research coverage register and the saved mission directive.

Register identity `oaif.completion-register/3.0.0`, profile version `3.0.0`.

Counts never include a row that names an external blocker. Mission section 20:
"An external blocker is not a successful implementation."

| Domain | Total applicable obligations | Implemented | Integrated | Software verified | Independently verified | Hardware qualified | External blockers | Remaining |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Core semantics | 100 | 61 | 43 | 43 | 0 | 0 | 4 | 35 |
| Schema system | 7 | 4 | 3 | 3 | 0 | 0 | 1 | 2 |
| Composition | 8 | 6 | 6 | 6 | 0 | 0 | 0 | 2 |
| Compatibility | 6 | 3 | 3 | 3 | 0 | 0 | 0 | 3 |
| Extension framework | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Automotive platforms | 38 | 3 | 1 | 1 | 0 | 0 | 7 | 28 |
| Automotive networks | 33 | 14 | 3 | 3 | 0 | 0 | 3 | 16 |
| Diagnostics | 12 | 5 | 2 | 2 | 0 | 0 | 1 | 6 |
| Commercial vehicles | 4 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| Charging | 8 | 1 | 0 | 0 | 0 | 0 | 2 | 5 |
| IoT | 10 | 5 | 2 | 2 | 0 | 0 | 0 | 5 |
| Distributed middleware | 26 | 10 | 1 | 1 | 0 | 0 | 1 | 15 |
| Cloud integration | 18 | 6 | 1 | 1 | 0 | 0 | 3 | 9 |
| AI | 9 | 4 | 2 | 2 | 0 | 0 | 2 | 3 |
| Robotics | 4 | 3 | 2 | 2 | 0 | 0 | 0 | 1 |
| HPC | 11 | 6 | 1 | 1 | 0 | 0 | 0 | 5 |
| Accelerators | 6 | 2 | 2 | 2 | 0 | 0 | 1 | 3 |
| Native ABI | 15 | 5 | 2 | 2 | 0 | 0 | 1 | 9 |
| Programming languages | 13 | 13 | 0 | 0 | 0 | 0 | 0 | 0 |
| Engineering tooling | 14 | 6 | 2 | 2 | 0 | 0 | 3 | 5 |
| Simulation | 10 | 6 | 3 | 3 | 0 | 0 | 1 | 3 |
| Safety assurance | 21 | 3 | 3 | 3 | 0 | 0 | 3 | 15 |
| Trust and privacy | 8 | 2 | 2 | 2 | 0 | 0 | 4 | 2 |
| SDK distribution | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Repository quality | 19 | 2 | 2 | 2 | 0 | 0 | 0 | 17 |
| Vehicle data models | 12 | 4 | 2 | 2 | 0 | 0 | 1 | 7 |
| Industrial networks | 13 | 7 | 1 | 1 | 0 | 0 | 0 | 6 |
| Timing and realtime | 6 | 3 | 2 | 2 | 0 | 0 | 1 | 2 |
| Verification and conformance | 29 | 25 | 3 | 4 | 0 | 0 | 2 | 2 |
| Research coverage | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Governance and ecosystem | 7 | 3 | 3 | 3 | 0 | 0 | 3 | 1 |

Across 473 records: 218 implemented,
103 integrated, 104 software verified,
0 independently verified,
0 hardware qualified,
46 rows naming an external blocker.

## Records by class

| Record class | Rows |
| --- | --- |
| requirement | 104 |
| research_obligation | 80 |
| interface_capability | 35 |
| technology_target | 120 |
| binding | 73 |
| language_sdk | 13 |
| review_finding | 15 |
| verification_activity | 20 |
| qualification_obligation | 13 |

## External blockers

| Blocker class | Rows |
| --- | --- |
| EXTERNAL_SPECIFICATION_REQUIRED | 34 |
| LICENSING_AUTHORIZATION_REQUIRED | 13 |
| PHYSICAL_HARDWARE_REQUIRED | 7 |
| INDEPENDENT_ASSESSMENT_REQUIRED | 14 |
| OEM_OR_SUPPLIER_ACCESS_REQUIRED | 3 |

## Evidence ladder

| Rung | Rows |
| --- | --- |
| STRUCTURALLY_VALIDATED | 0 |
| SEMANTICALLY_VALIDATED | 73 |
| REFERENCE_IMPLEMENTATION_EXECUTED | 104 |
| INDEPENDENT_IMPLEMENTATION_VERIFIED | 0 |
| NATIVE_TARGET_INTEROPERABILITY_VERIFIED | 0 |
| PHYSICAL_HARDWARE_QUALIFIED | 0 |
| INDEPENDENTLY_APPROVED | 0 |
| UNDECLARED | 296 |

## Acceptance criteria

Mission section 21's criteria, counted over every row. A row counts toward a criterion only
where the criterion applies to it, so the columns do not sum to the record count.

| Criterion | Satisfied | Not satisfied | Not applicable | Not assessed |
| --- | --- | --- | --- | --- |
| requirement_documented | 473 | 0 | 0 | 0 |
| semantics_specified | 137 | 179 | 157 | 0 |
| implementation_exists | 296 | 20 | 157 | 0 |
| integration_established | 282 | 34 | 157 | 0 |
| normal_behavior_verified | 283 | 33 | 157 | 0 |
| refusal_behavior_verified | 262 | 21 | 190 | 0 |
| limitations_explicit | 473 | 0 | 0 | 0 |
| evidence_reproducible | 316 | 0 | 157 | 0 |
| dependencies_and_rights_documented | 280 | 193 | 0 | 0 |
| catalog_scope_accurate | 193 | 0 | 280 | 0 |
| documentation_matches_implementation | 0 | 0 | 0 | 473 |

0 of 473 rows satisfy every applicable criterion. The
remaining rows are the work list, and `governance/external-qualification-plan.md` is what
the register says stands between them and completion.

This dashboard records measured reach. It is not an approval, a certification or a
release admission; `governance/release-gates.json` holds those, separately, and this
file cannot edit that one.
