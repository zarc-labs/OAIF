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
| Core semantics | 87 | 31 | 18 | 18 | 0 | 0 | 0 | 56 |
| Schema system | 4 | 3 | 3 | 3 | 0 | 0 | 0 | 1 |
| Composition | 3 | 2 | 2 | 2 | 0 | 0 | 0 | 1 |
| Compatibility | 5 | 3 | 3 | 3 | 0 | 0 | 0 | 2 |
| Extension framework | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Automotive platforms | 21 | 3 | 1 | 1 | 0 | 0 | 0 | 18 |
| Automotive networks | 33 | 14 | 3 | 3 | 0 | 0 | 0 | 19 |
| Diagnostics | 12 | 5 | 2 | 2 | 0 | 0 | 0 | 7 |
| Commercial vehicles | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| Charging | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 7 |
| IoT | 10 | 5 | 2 | 2 | 0 | 0 | 0 | 5 |
| Distributed middleware | 25 | 10 | 1 | 1 | 0 | 0 | 0 | 15 |
| Cloud integration | 18 | 6 | 1 | 1 | 0 | 0 | 0 | 12 |
| AI | 9 | 4 | 2 | 2 | 0 | 0 | 0 | 5 |
| Robotics | 4 | 3 | 2 | 2 | 0 | 0 | 0 | 1 |
| HPC | 11 | 6 | 1 | 1 | 0 | 0 | 0 | 5 |
| Accelerators | 6 | 2 | 2 | 2 | 0 | 0 | 0 | 4 |
| Native ABI | 13 | 4 | 2 | 2 | 0 | 0 | 0 | 9 |
| Programming languages | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 13 |
| Engineering tooling | 14 | 6 | 2 | 2 | 0 | 0 | 0 | 8 |
| Simulation | 10 | 6 | 3 | 3 | 0 | 0 | 0 | 4 |
| Safety assurance | 21 | 3 | 3 | 3 | 0 | 0 | 0 | 18 |
| Trust and privacy | 8 | 2 | 2 | 2 | 0 | 0 | 0 | 6 |
| SDK distribution | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Repository quality | 18 | 1 | 1 | 1 | 0 | 0 | 0 | 17 |
| Vehicle data models | 12 | 4 | 2 | 2 | 0 | 0 | 0 | 8 |
| Industrial networks | 13 | 7 | 1 | 1 | 0 | 0 | 0 | 6 |
| Timing and realtime | 5 | 3 | 2 | 2 | 0 | 0 | 0 | 2 |
| Verification and conformance | 26 | 4 | 4 | 4 | 0 | 0 | 0 | 22 |
| Research coverage | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| Governance and ecosystem | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |

Across 423 records: 144 implemented,
71 integrated, 71 software verified,
0 independently verified,
0 hardware qualified,
0 rows naming an external blocker.

## Records by class

| Record class | Rows |
| --- | --- |
| requirement | 71 |
| research_obligation | 80 |
| interface_capability | 35 |
| technology_target | 103 |
| binding | 73 |
| language_sdk | 13 |
| review_finding | 15 |
| verification_activity | 20 |
| qualification_obligation | 13 |

## External blockers

| Blocker class | Rows |
| --- | --- |
| EXTERNAL_SPECIFICATION_REQUIRED | 0 |
| LICENSING_AUTHORIZATION_REQUIRED | 0 |
| PHYSICAL_HARDWARE_REQUIRED | 0 |
| INDEPENDENT_ASSESSMENT_REQUIRED | 0 |
| OEM_OR_SUPPLIER_ACCESS_REQUIRED | 0 |

## Evidence ladder

| Rung | Rows |
| --- | --- |
| STRUCTURALLY_VALIDATED | 0 |
| SEMANTICALLY_VALIDATED | 73 |
| REFERENCE_IMPLEMENTATION_EXECUTED | 71 |
| INDEPENDENT_IMPLEMENTATION_VERIFIED | 0 |
| NATIVE_TARGET_INTEROPERABILITY_VERIFIED | 0 |
| PHYSICAL_HARDWARE_QUALIFIED | 0 |
| INDEPENDENTLY_APPROVED | 0 |
| UNDECLARED | 279 |

This dashboard records measured reach. It is not an approval, a certification or a
release admission; `governance/release-gates.json` holds those, separately, and this
file cannot edit that one.
