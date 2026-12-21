# Normative admission readiness — 105 proposed obligations — DRAFT

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT readiness record**, authored 2026-12-21 in branch
`gap/issue-365-367-qualification-readiness` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main tip, successor of the
`6724cbac` measurement revision cited in OAIF issue #367). Filed against OAIF issue #367
("Story: normative admission readiness for the 105 proposed obligations (38 rows pending
evidence)").

This record is a measurement of evidence position, not a recommendation the owner has
accepted. It admits no obligation, marks none admitted, and changes no gate:
`normative_admission` stays `NOT_APPROVED` and `governance/release-gates.json` is untouched.
Normative admission is reserved to the owner (estate decision D-07: hand-back); this record
is a readiness input only.

## 1. Measured counts at the pinned revision

Re-measure with (run from the repository root at the pinned revision):

```
grep -c "pending" specification/requirements.md
python -c "import re;rows=[l for l in open('specification/requirements.md',encoding='utf-8') if re.match(r'\|\s*OAIF2-[0-9]{3}\s*\|',l)];print(len(rows))"
python -c "import csv,collections,re;rows=list(csv.DictReader(open('research/global-sdv-coverage-2026-12-18/coverage-obligations.csv',newline='',encoding='utf-8')));print(len(rows));print(collections.Counter(t.strip() for r in rows for t in re.findall(r'\[([^]]+)\]',r['status'])))"
```

Measured at `9540a15524f90bdb5ca38d59b2279185bed06eec`:

- `specification/requirements.md`: **105** obligation rows, `OAIF2-001`…`OAIF2-105`, all
  distinct; no status column; RFC 2119 terms are "subject to normative approval"
  (`specification/core.md`).
- Rows containing the word "pending": **38** (`grep -c "pending"` = 38). Breakdown: 37 rows
  carry pending language in the Evidence/assessment column; 1 row (`OAIF2-038`) carries it
  in the Proposed obligation column ("interchange across separately implemented peers is a
  pending obligation"). Occurrences: **44** in the evidence column plus 1 in `OAIF2-038`'s
  obligation column = 45 file-wide. The issue body's "44 occurrences cited by 38 rows" is
  exact for the evidence column; the 45th occurrence is the `OAIF2-038` obligation-column
  clause, counted here so the row count (38) and occurrence count stay separately auditable.
- Readiness classification of the 105 rows (section 3): **EVIDENCE_COMPLETE 67**,
  **PENDING_NAMED 22**, **PENDING_BLOCKED_EXTERNAL 16**.
- Coverage-obligations source record
  `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv`: **80** GSDV rows;
  blocker tokens measured from the `status` column: **EXTERNAL_SPECIFICATION 34**,
  **INDEPENDENT_ASSESSMENT 14**, **LICENSING 13**, **PHYSICAL_HARDWARE 7**,
  **OEM_OR_SUPPLIER_ACCESS 3** (plus 1 row `REJECTED_JUSTIFIED` carrying
  DUPLICATES_EXISTING_REQUIREMENT/NOT_EXPRESSIBLE_IN_IDL, and 40 rows with no blocker token).
- Completion-register linkage (all 105 OAIF2 ids appear as
  `specification/requirements.md#OAIF2-XXX` references in `governance/completion-register.json`;
  49 ids map to more than one register row): per-OAIF2 blocker classes measured over the
  linked register rows' `external_blockers`: **EXTERNAL_SPECIFICATION 18**,
  **INDEPENDENT_ASSESSMENT 11**, **LICENSING 8**, **PHYSICAL_HARDWARE 7**,
  **OEM_ACCESS 1** (`OAIF2-030`). Every OAIF2 id's `qualification_status` is `NOT_RUN`; no
  obligation is admitted or qualified.
- Publication headroom: `governance/completion-register.json` is 784,341 bytes at the pinned
  revision against `PUBLICATION_LIMIT = 786432` (`oaif/register.py:1614`) — 2,091 bytes
  headroom (correction C-16); any row-adding wave must re-measure via `oaif register-build`.
  This tranche adds no register rows.

## 2. Blocker-class readiness view

Classification rule: a row is PENDING_BLOCKED_EXTERNAL when its evidence column (or, for
`OAIF2-038`, its obligation column) names a pending item AND at least one linked register
row carries an `external_blockers` class; PENDING_NAMED when pending language exists but no
linked register row carries an external blocker; EVIDENCE_COMPLETE when no pending language
exists. "Evidence-complete" means in-tree reference evidence is cited with no pending clause;
it does not mean qualified, admitted or approved.

| Blocker class | GSDV CSV rows (80) | OAIF2 rows via register (105) | Of the 38 pending rows |
| --- | --- | --- | --- |
| EXTERNAL_SPECIFICATION | 34 | 18 | 11 |
| INDEPENDENT_ASSESSMENT | 14 | 11 | 7 |
| LICENSING | 13 | 8 | 4 |
| PHYSICAL_HARDWARE | 7 | 7 | 3 |
| OEM_ACCESS | 3 | 1 | 0 |

The two columns measure different populations (GSDV coverage rows vs OAIF2 obligation rows)
and are not additive. Hardware-class rows are hardware-dependent by construction and are
never a simulated pass.

## 3. Per-row classification — all 105 obligations

Columns: readiness class; blocker classes measured over linked register rows ("none" = no
linked row carries an external blocker); evidence ladder rungs of the linked register rows.

| ID | Proposed obligation | Readiness class | Register blocker class | Evidence rung(s) |
| --- | --- | --- | --- | --- |
| OAIF2-001 | One implementation-independent contract model | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-002 | Human-readable controlled YAML and equivalent JSON | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-003 | Deterministic canonical JSON and digest | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-004 | Reject ambiguous, duplicate, malformed and oversized inputs | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-005 | Stable domain identity and independent contract/version dialect | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-006 | Closed core type system, unresolved/cyclic reference refusal; exter... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-007 | Bounded structures, enum/union, nullable/optional distinction | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-008 | Exact numeric limits and no silent precision loss | PENDING_BLOCKED_EXTERNAL | INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-009 | Describe property, operation, action, event and stream | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-010 | Async delivery, lifecycle and cancellation semantics | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-011 | Compose profiles and reject incompatible declarations | EVIDENCE_COMPLETE | PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-012 | Finite resource requirements for embedded and high-volume data | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-013 | Real-time timing and clock domains declared separately | PENDING_BLOCKED_EXTERNAL | PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-014 | Explicit caller-visible state and recovery | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-015 | Explicit trust and permission requirements | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-016 | Physical effects require safety and timing constraints | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-017 | Declare distributed discovery and partition behavior | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-018 | Restrict adaptation to approved choices | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-019 | AI model identity, uncertainty, resource and fallback requirements | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-020 | Agent capability and effect restrictions | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-021 | Device-aware tensor, buffer ownership and synchronization | PENDING_BLOCKED_EXTERNAL | INDEPENDENT_ASSESSMENT, PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-022 | Robot frame/time semantics | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-023 | Clock-aware simulation and replay | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-024 | Diagnostics correlation and privacy | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-025 | Optional binding with exact source reference and declared loss | PENDING_BLOCKED_EXTERNAL | INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-026 | Explicit conservative change classification | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-027 | Offline authoring and role-appropriate generated views | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-028 | No mandatory runtime, cloud, vendor or AI | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-029 | External standards evaluation, licensing and provenance | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-030 | No silent release admission, certification or cutover | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, OEM_ACCESS | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-031 | Portable review-value validation without mandatory runtime encoding | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-032 | Preserve exact external type artifact identity, media type and boun... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-033 | Unknown mandatory semantic extensions fail closed; informational da... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-034 | Explicit member availability and blocked required mapping disposition | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-035 | Offline exact-pinned composition with independent profiles, resolve... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-036 | Maintain versioned worldwide technology evaluation catalog identify... | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-037 | Pin exact single-member wire plan and reject unsupported profiles/t... | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-038 | Demonstrate bit-exact and context-aware bounded wire slice intercha... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-039 | Demonstrate same-member cross-binding data projections and real loc... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-040 | Block complete binding admission where independent native conforman... | EVIDENCE_COMPLETE | INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-041 | Verify native TCP framing, UDP datagram exchange, native WebSocket ... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-042 | Produce and assess exact restricted native-syntax model artifacts f... | PENDING_BLOCKED_EXTERNAL | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-043 | Exercise exact native C ABI, HDF5, DLPack CPU, Open MPI, MCP and ON... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-044 | Distinguish wire, model and native exercise evidence and enumerate ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-045 | Exercise bounded CAN FD/XL and Ethernet local ABI, FlatBuffers, Arr... | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-046 | Exact typed offline review payload, pinned to contract identity/ver... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-047 | Produce a versioned evidence-intake report for every evaluation tar... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-048 | Preserve traceability for additional native API reference exercises | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-049 | Refuse reserved IDL names and non-JSON input for JSON-native model ... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-050 | Specify structural schemas and independently reproduce canonical re... | PENDING_BLOCKED_EXTERNAL | INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-051 | Validate exact contract identity syntax and hash in qualification r... | PENDING_NAMED | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-052 | Freeze exact candidate artifacts, detect file drift and preserve re... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-053 | Preserve traceability for the timing, industrial-ethernet and disco... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-054 | Preserve traceability for the wireless attribute and security-manag... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-055 | Preserve traceability for the diagnostic data-object-property refer... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-056 | Preserve traceability for the measurement and calibration transport... | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-057 | Preserve traceability for the vehicle-description import reference ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-058 | Preserve traceability for the regional vehicle-tracking telemetry r... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-059 | Preserve traceability for the time-sensitive networking frame refer... | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-060 | Preserve traceability for the Matter cluster data-model reference e... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-061 | Preserve traceability for the accelerator binding-layer reference e... | EVIDENCE_COMPLETE | INDEPENDENT_ASSESSMENT, PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-062 | Preserve traceability for the heterogeneous compute binding-layer r... | EVIDENCE_COMPLETE | INDEPENDENT_ASSESSMENT, PHYSICAL_HARDWARE | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-063 | Preserve traceability for the robotics interface encoding reference... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-064 | Preserve traceability for the service-interface description referen... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-065 | Preserve traceability for the simulation ground-truth reference exe... | EVIDENCE_COMPLETE | EXTERNAL_SPECIFICATION, LICENSING | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-066 | Preserve traceability for the OpenSCENARIO description reference ex... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-067 | Join every obligation identifier to a normative clause and require ... | EVIDENCE_COMPLETE | INDEPENDENT_ASSESSMENT | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-068 | Publish the canonical representation as a standalone derivation cor... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-069 | Keep the external requirement coverage register a statement of meas... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-070 | Keep one machine-readable authoritative completion register whose r... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-071 | Derive the completion dashboard from the register instead of restat... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-072 | Evaluate every register row against the mission's eleven acceptance... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-073 | Enumerate every semantic obligation mission section 7 names in one ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-074 | State every semantic obligation no declaration can decide as out of... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-075 | Keep the semantic core independent of every runtime surface, decidi... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-076 | Govern namespaces, member addresses, pins and the interface URN by ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-077 | Admit one value domain per type: a two-valued boolean that refuses ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-078 | Quantise a declared fixed-point grid in exact rationals under one n... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-079 | Admit one UTC timestamp profile and one closed positive clock-uncer... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-080 | Admit an attitude only where the declared rationals satisfy it exac... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-081 | Keep declared quality a closed ordinal that ends inside this reposi... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-082 | Keep the validity states a declaration may name distinct, and keep ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-083 | Rule backpressure, continuity, persistence and dependency order ove... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-084 | Classify the difference between two pinned declarations from a clos... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-085 | Describe each of the 29 software-defined-vehicle architecture class... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-086 | Refuse a heterogeneous deployment that contradicts itself: an off-c... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-087 | Read a placement's obligations from the pinned contract rather than... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-088 | Report which dependencies reach outside the operator's ownership, r... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-089 | Read recorded artifact bytes from the object the caller named, on t... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-090 | Publish a completion register the site can actually carry: a derive... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-091 | Build the extension admission register as a closed census that stat... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-092 | Verify each extension admission record from the bytes on disk: ever... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-093 | Refuse the shapes that turn a description of semantics into an inst... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-094 | Certify a technology compatibility kit against the tree it claims r... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-095 | Execute both declared directions of every registered case and refus... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-096 | Bind a declared state discipline to the subsystem the graph assembl... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-097 | Report composition compatibility as eleven separately named dimensi... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-098 | Generate one deterministic tree per mission language, pinning every... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED, SEMANTICALLY_VALIDATED |
| OAIF2-099 | Execute each round-trip program the host can run and compare its pr... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-100 | Refuse every review value, declared construct, carrier and manifest... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-101 | Publish an OEM interface evaluation register that declares one fami... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-102 | Hold every field of every evaluation record inside the closed vocab... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-103 | Preserve the record that replaces a catalog placeholder verbatim: t... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-104 | Replace the placeholder in the binding catalog with differentiated ... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |
| OAIF2-105 | The architecture, layer, evidence-classification, identifier-stabil... | EVIDENCE_COMPLETE | none | REFERENCE_IMPLEMENTATION_EXECUTED |

("..." truncates a long obligation title for table width only; the row's full text stays in
`specification/requirements.md`, which this record does not edit.)

## 4. The 38 pending rows — exact evidence item and in-tree discharge status

"In-tree discharge" asks only whether an existing `tests/test_*.py` already produces the
named evidence. Where an in-tree test partially exercises the surface it is cited, but a
same-author reference test does not discharge an independence-named item; nothing here is a
claim that the pending item is satisfied.

| ID | Pending evidence item (as named in the row) | In-tree discharge status | Register blocker class |
| --- | --- | --- | --- |
| OAIF2-003 | independent cross-language reproduction | NOT discharged: the second canonicaliser (`test_idc_*`) is written in this repository by the same author; the row itself states independence is not established | EXTERNAL_SPECIFICATION |
| OAIF2-007 | independent payload implementation | NOT discharged: `tests/test_payload.py` exists but is same-author | none |
| OAIF2-008 | wire tests | PARTIAL in-tree: `tests/test_wire_encoding.py` (21 tests) and `tests/test_wire_interop.py` (14 tests, Python-Node localhost exchange) exercise the reference arm; the pending item is independent wire assessment | INDEPENDENT_ASSESSMENT |
| OAIF2-009 | behavioral trace | NOT discharged: declaration-level tests only (e.g. `test_accept_every_category`) | none |
| OAIF2-010 | runtime cancellation campaign | NOT discharged: `test_lifecycle_and_adapt` covers declaration; no runtime cancellation campaign exists in-tree | EXTERNAL_SPECIFICATION |
| OAIF2-012 | target resource proof | NOT discharged; hardware-dependent — never a simulated pass | EXTERNAL_SPECIFICATION, PHYSICAL_HARDWARE |
| OAIF2-013 | measurement (timing) | NOT discharged; requires physical measurement — hardware-dependent | PHYSICAL_HARDWARE |
| OAIF2-014 | runtime trace | NOT discharged: declaration-level tests only | none |
| OAIF2-015 | enforcement | NOT discharged: declaration-level tests only | none |
| OAIF2-016 | independent safety assessment | NOT discharged; external safety assessment — never a simulated pass | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT |
| OAIF2-017 | network failure tests | NOT discharged: localhost wire interop exists (`tests/test_wire_interop.py`) but no network-failure injection exists in-tree | none |
| OAIF2-018 | dynamic selection testing | NOT discharged: declaration-level tests only | none |
| OAIF2-019 | model/evaluation evidence | NOT discharged; external model-evaluation evidence | none |
| OAIF2-020 | runtime authorization | NOT discharged: declaration-level tests only | none |
| OAIF2-021 | target measurement | NOT discharged; hardware-dependent — never a simulated pass | INDEPENDENT_ASSESSMENT, PHYSICAL_HARDWARE |
| OAIF2-022 | physical qualification | NOT discharged; hardware-dependent — never a simulated pass | EXTERNAL_SPECIFICATION |
| OAIF2-023 | simulation reproduction | NOT discharged; requires licensed simulation vendor reproduction | EXTERNAL_SPECIFICATION, LICENSING |
| OAIF2-024 | system tests | NOT discharged; requires licensed system-level testing | EXTERNAL_SPECIFICATION, LICENSING |
| OAIF2-025 | all actual adapter conformance | NOT discharged; independent adapter conformance | INDEPENDENT_ASSESSMENT |
| OAIF2-026 | stronger directional proof | PARTIAL in-tree: seam tests (`test_cp_*` directional classes) exist; the stronger directional proof is pending | none |
| OAIF2-027 | customer usability tests | NOT discharged; external usability testing | none |
| OAIF2-028 | independent consumer implementations | NOT discharged; independent implementations required | EXTERNAL_SPECIFICATION |
| OAIF2-029 | rights clearance | NOT discharged; external legal/rights act | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT, LICENSING |
| OAIF2-031 | independent payload implementation | NOT discharged; independent implementation required | none |
| OAIF2-032 | external checker | NOT discharged; external checker required | none |
| OAIF2-033 | independent extension admission | NOT discharged; independent/owner admission act | none |
| OAIF2-034 | provider capability enforcement | NOT discharged; external provider enforcement evidence | none |
| OAIF2-035 | system qualification | NOT discharged; external system qualification | none |
| OAIF2-037 | cross-peer and full type/interaction coverage | PARTIAL in-tree: 7 localhost exchanges exist per `specification/future-interoperability.md`; full type/interaction coverage and independently implemented peers are pending | EXTERNAL_SPECIFICATION |
| OAIF2-038 | interchange across separately implemented peers | PARTIAL in-tree: same localhost exchange arm as OAIF2-037; separately implemented peers pending | none |
| OAIF2-039 | network/hardware and full behavior | NOT discharged; hardware-dependent — never a simulated pass | none |
| OAIF2-041 | general-stack qualification | NOT discharged; external general-stack qualification | none |
| OAIF2-042 | native generation/toolchain qualification | NOT discharged; external, licensing-blocked toolchain qualification | EXTERNAL_SPECIFICATION, INDEPENDENT_ASSESSMENT, LICENSING |
| OAIF2-043 | comprehensive target qualification | NOT discharged; external comprehensive target qualification | none |
| OAIF2-047 | independent trust and content review | NOT discharged; independent review act | none |
| OAIF2-049 | independent native compiler assessment | NOT discharged; independent compiler assessment | none |
| OAIF2-050 | independent semantic implementation | NOT discharged; independent implementation required | INDEPENDENT_ASSESSMENT |
| OAIF2-051 | independent evidence trust review | NOT discharged; independent review act | none |

## 5. Proposed admission batching for the owner's decision

Proposed batches (draft; the owner decides, re-orders or rejects — nothing here is an
admission proposal the owner has accepted):

- **Batch A — evidence-complete, no external blocker (55 rows):** candidate for first
  normative admission review. Dominant register domains: Core semantics (33 rows),
  Governance and ecosystem (4), Composition (4), Automotive networks (3), Simulation (3).
  These rows cite in-tree reference evidence with no pending clause; admission still
  requires the owner's normative act and an independent-review pass (campaign plan,
  `research/qualification-campaign-plan-2026-12-21.md`).
- **Batch B — evidence-complete but linked rows carry external blockers (12 rows):**
  `OAIF2-001, 011, 030, 036, 040, 045, 056, 059, 061, 062, 065, 067`. Admission of these
  should follow (or be explicitly carved out from) the external blockers named on their
  linked register rows — EXTERNAL_SPECIFICATION, LICENSING, OEM_ACCESS or
  INDEPENDENT_ASSESSMENT as tabled in section 3.
- **Batch C — pending-named, no register blocker (22 rows):** the agent can draft the
  missing in-tree evidence for several items (runtime traces, dynamic-selection tests,
  network-failure tests, customer-usability scaffolds); independence-named items in this
  batch (OAIF2-007, 031, 047, 049, 051) still require external actors.
- **Batch D — pending-blocked-external (16 rows):** admission waits on external
  specification, licensing, hardware or independent-assessment evidence; batching by
  register domain: Core semantics (7), Schema system (3), Vehicle data models (3),
  Distributed middleware (2), Governance and ecosystem (2), Native ABI (2), AI (2), Cloud
  integration (2), and single rows in Timing and realtime, Safety assurance,
  Accelerators, Robotics, Simulation, Diagnostics, Compatibility, Trust and privacy,
  Verification and conformance. Hardware-class rows in this batch are never a simulated
  pass.

## 6. Structural ceiling and non-claims

- Normative admission is owner-only: `normative_admission: NOT_APPROVED`;
  `tests/test_release_gates.py` refuses agent-actor decision records. This record is a
  readiness input; it is not an admission, not an approval, and not a recommendation the
  owner has accepted.
- No obligation is marked admitted; no register row is added; `specification/requirements.md`
  row count is unchanged (105); `governance/completion-register.json` is untouched.
- No reviewer/approver/signer/review_date identity is recorded.
- "Readiness" measures evidence position at the pinned revision only; it expires when the
  tree moves — re-run the section 1 commands before citing these counts at any other
  revision.
- Hardware/HIL obligations are hardware-dependent and never a simulated pass.