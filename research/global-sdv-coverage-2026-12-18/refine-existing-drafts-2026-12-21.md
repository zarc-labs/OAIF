# GSDV REFINE_EXISTING obligation-text refinement drafts — DRAFT, 2026-12-21

Status: **DRAFT / NON-NORMATIVE / RESEARCH ONLY**. Provenance: **DELEGATED_AGENT**
(delegated-decision anchor: campaign record `DELEGATED-DECISIONS-2026-12-21.md`).
No reviewer, approver, signer or review-date identity is recorded here; admission of any
requirement change is **owner-gated** and remains `NOT_APPROVED`
(`specification/core.md` §1: RFC 2119 terms are "subject to normative approval").

Issue: OAIF #360. Source data:
`research/global-sdv-coverage-2026-12-18/coverage-obligations.csv` (80 rows, GSDV-01…GSDV-80)
and its `dispositions.md`. Every OAIF2 link below inherits the directory README's caveat that
`related_candidate_requirements` links are "preliminary trace leads rather than verified
equivalence". Nothing here is a legal or rights determination.

## Published count (revision-pinned)

**31 rows carry a `RECORDED_REFINE_EXISTING` disposition (bare or bracket-tagged), out of 80.**

Measured at revision `9540a15524f90bdb5ca38d59b2279185bed06eec` (branch base, `origin/pre-main`).

Re-measurement command (from the repository root at that revision):

```
python -c "import csv;rows=list(csv.DictReader(open('research/global-sdv-coverage-2026-12-18/coverage-obligations.csv',encoding='utf-8-sig')));print('total',len(rows));print('refine',sum(1 for r in rows if r['status'].strip().startswith('RECORDED_REFINE_EXISTING')))"
```

Output at the pin: `total 80` / `refine 31`. The 31 ids: GSDV-01, 02, 03, 06, 07, 08, 09, 10,
11, 12, 13, 14, 15, 16, 21, 22, 24, 25, 28, 39, 41, 43, 45, 47, 49, 50, 58, 66, 67, 75, 76.
All 31 OAIF2 anchors named by these rows were verified present in
`specification/requirements.md` at the same revision (31 distinct anchor ids; the register
carries 105 OAIF2 rows, all still proposed and unadmitted).

## Global admission note (applies to every entry below)

Each entry is a **proposed** obligation-text delta only. `specification/requirements.md`,
`specification/core.md` §7, `governance/` records and every obligation status are untouched
and MUST NOT be edited on the strength of this document. Admission of any requirement change,
any status flip, and any gate record is an owner-only act: `tests/test_release_gates.py`
refuses an agent-authored decision record (`assertNotIn("agent", record["actor"].lower())`),
so no entry below can become an admission by agent action, by construction. Rows bracketed
`PHYSICAL_HARDWARE_REQUIRED` are **hardware-dependent**: their evidence is never a simulated
pass. Rows bracketed `INDEPENDENT_ASSESSMENT_REQUIRED`, `LICENSING_AUTHORIZATION_REQUIRED`
or `EXTERNAL_SPECIFICATION_REQUIRED` cannot reach admission by repository-internal means
alone and are listed as such in the hand-back section.

---

## Semantic IR / core cluster

### GSDV-01 — Canonical semantic IR (core, P0; tag: EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "Canonical semantic IR"; proposed obligation "Unify type, service, quantity,
  state, outcome and constraint identities with immutable revision and digest."; anchors
  `OAIF2-001;OAIF2-003`; acceptance evidence "Generate two language bindings from one pinned IR
  and compare semantics."
- Existing anchor text (verbatim, `specification/requirements.md` @ 9540a15):
  - OAIF2-001 — "One implementation-independent contract model"
  - OAIF2-003 — "Deterministic canonical JSON and digest"
- Proposed refinement (DRAFT): extend OAIF2-001 so that the one implementation-independent
  contract model unifies type, service, quantity, state, outcome and constraint identities,
  each identity revision-immutable and digest-addressable, and no identity is restated per
  carrying technology. Extend OAIF2-003 so contract identity is derived from the digest of the
  unified model, making two bindings generated from one pinned IR semantically comparable.
- Proposed evidence (DRAFT): generate two language bindings from one pinned IR and compare
  semantics; comparison results recorded against the pinned IR digest.
- Admission: owner-gated; this draft admits nothing.

### GSDV-02 — Portable primitive and composite types (types, P0)

- CSV row: title "Portable primitive and composite types"; proposed obligation "Specify exact
  integer widths, signedness, float behavior, enum unknown handling, unions, optionals, arrays,
  maps, UTF-8 normalization and length limits by profile."; anchors `OAIF2-006;OAIF2-007`;
  acceptance evidence "Round-trip boundary vectors across C, C++, Rust, Python and JS where
  claimed."
- Existing anchor text (verbatim):
  - OAIF2-006 — "Closed core type system, unresolved/cyclic reference refusal; external formats
    explicitly pinned"
  - OAIF2-007 — "Bounded structures, enum/union, nullable/optional distinction"
- Proposed refinement (DRAFT): extend OAIF2-007 (with OAIF2-006's closed vocabulary) so a
  profile states exact integer widths and signedness, float behavior, enum unknown handling,
  union and optional rules, array/map bounds, UTF-8 normalization and length limits; an
  implementation refuses a value or shape outside the declared per-profile limits instead of
  coercing silently.
- Proposed evidence (DRAFT): round-trip boundary vectors across C, C++, Rust, Python and JS
  where a binding is claimed; each vector cites the profile that declares the limit.
- Admission: owner-gated.

### GSDV-03 — Numerical semantics (numeric, P0; tag: INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Numerical semantics"; proposed obligation "Define overflow, saturation,
  rounding, exceptional values, fixed point, precision, conversion loss and deterministic
  algorithms."; anchor `OAIF2-008`; acceptance evidence "Run golden and property vectors on
  independently built representations."
- Existing anchor text (verbatim):
  - OAIF2-008 — "Exact numeric limits and no silent precision loss"
- Proposed refinement (DRAFT): extend OAIF2-008 so a contract declares, per numeric member,
  overflow/saturation behavior, rounding mode, exceptional-value representation, fixed-point
  and precision rules, and conversion-loss policy; an implementation applies one deterministic
  algorithm and refuses, rather than silently degrading, a conversion outside the declared
  loss policy.
- Proposed evidence (DRAFT): golden and property vectors executed on independently built
  representations; results disclose any representation-dependent divergence.
- Admission: owner-gated; the CSV bracket requires independent assessment before admission.

## Time, streams, identity, outcomes, versioning, encoding cluster

### GSDV-06 — Clock domains and timestamps (time, P0; tag: PHYSICAL_HARDWARE_REQUIRED)

- CSV row: title "Clock domains and timestamps"; proposed obligation "Distinguish wall,
  monotonic, GNSS, simulation, synchronized and local clocks; specify epoch, resolution,
  uncertainty and long-duration representation."; anchor `OAIF2-013`; acceptance evidence
  "Check restart, drift, holdover, wrap, leap policy and incomparable domains."
- Existing anchor text (verbatim):
  - OAIF2-013 — "Real-time timing and clock domains declared separately"
- Proposed refinement (DRAFT): extend OAIF2-013 so a contract enumerates its clock domains
  (wall, monotonic, GNSS, simulation, synchronized, local) and, per domain, declares epoch,
  resolution, uncertainty and long-duration representation; timestamps from incomparable
  domains are never silently compared or converted.
- Proposed evidence (DRAFT): restart, drift, holdover, wrap, leap-policy and incomparable-domain
  checks. **Hardware-dependent (HIL):** these checks are never a simulated pass; they require
  physical or hardware-verified clock sources.
- Admission: owner-gated; hardware-dependent evidence blocks a simulated-only admission.

### GSDV-07 — Continuity and ordering (stream, P0)

- CSV row: title "Continuity and ordering"; proposed obligation "Separate reliable contiguous
  streams from lossy telemetry and unordered samples; define loss, duplicates, replay indication
  and resynchronization."; anchors `OAIF2-009;OAIF2-010`; acceptance evidence "Exercise
  restart, gap, duplicate and out-of-order vectors per profile."
- Existing anchor text (verbatim):
  - OAIF2-009 — "Describe property, operation, action, event and stream"
  - OAIF2-010 — "Async delivery, lifecycle and cancellation semantics"
- Proposed refinement (DRAFT): extend OAIF2-009 so a stream member declares its continuity
  class (reliable contiguous, lossy telemetry, unordered samples) and, per class, the handling
  of loss, duplicates, replay indication and resynchronization; an implementation MUST NOT
  present a lossy or unordered stream as contiguous.
- Proposed evidence (DRAFT): restart, gap, duplicate and out-of-order vectors exercised per
  declared continuity class.
- Admission: owner-gated.

### GSDV-08 — Identity and topology (identity, P0)

- CSV row: title "Identity and topology"; proposed obligation "Define vehicle, instance, ECU,
  zone, service, sensor, channel, software and ephemeral identity scopes; avoid requiring
  personal identifiers."; anchor `OAIF2-005`; acceptance evidence "Validate collision,
  replacement, namespace and privacy-preserving identity scenarios."
- Existing anchor text (verbatim):
  - OAIF2-005 — "Stable domain identity and independent contract/version dialect"
- Proposed refinement (DRAFT): extend OAIF2-005 so identity is scoped per declared domain
  (vehicle, instance, ECU, zone, service, sensor, channel, software, ephemeral), scopes are
  collision-free under replacement, and the contract never requires personal identifiers.
- Proposed evidence (DRAFT): collision, replacement, namespace and privacy-preserving identity
  scenarios validated.
- Admission: owner-gated.

### GSDV-09 — Outcome taxonomy (errors, P0)

- CSV row: title "Outcome taxonomy"; proposed obligation "Separate refusal, acceptance,
  delivery, completion, cancellation, timeout, invalid data and degraded operation; define
  effects."; anchor `OAIF2-014`; acceptance evidence "Verify state and output invariants for
  every declared failure class."
- Existing anchor text (verbatim):
  - OAIF2-014 — "Explicit caller-visible state and recovery"
- Proposed refinement (DRAFT): extend OAIF2-014 so an operation declares the distinct outcome
  classes refusal, acceptance, delivery, completion, cancellation, timeout, invalid data and
  degraded operation, each with its declared effects on state and outputs; an implementation
  MUST NOT collapse one class into another (notably cancellation into completion).
- Proposed evidence (DRAFT): state and output invariants verified for every declared failure
  class.
- Admission: owner-gated.

### GSDV-10 — Compatibility and evolution (versioning, P0)

- CSV row: title "Compatibility and evolution"; proposed obligation "Define semantic, source,
  ABI, wire, timing and behavioral compatibility, feature selection, migration and
  deprecation."; anchors `OAIF2-026;OAIF2-005`; acceptance evidence "Exercise mixed-version
  matrix, incompatible features and explicit refusal."
- Existing anchor text (verbatim):
  - OAIF2-026 — "Explicit conservative change classification"
  - OAIF2-005 — "Stable domain identity and independent contract/version dialect"
- Proposed refinement (DRAFT): extend OAIF2-026 so change classification names each axis
  (semantic, source, ABI, wire, timing, behavioral), a consumer declares feature selection,
  and migration/deprecation state is explicit; an incompatible pair is refused explicitly,
  never silently bridged.
- Proposed evidence (DRAFT): mixed-version matrix exercised; incompatible features produce
  explicit refusal records.
- Admission: owner-gated.

### GSDV-11 — Wire representations (encoding, P0; tag: EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "Wire representations"; proposed obligation "Evaluate JSON, CBOR, protobuf,
  CDR and bounded binary formats; distinguish canonical bytes from abstract values and declare
  limits."; anchors `OAIF2-037;OAIF2-003`; acceptance evidence "Test exact round-trip, unknown
  fields, capacity and canonicalization rules."
- Existing anchor text (verbatim):
  - OAIF2-037 — "Pin exact single-member wire plan and reject unsupported
    profiles/types/semantics and identity drift"
  - OAIF2-003 — "Deterministic canonical JSON and digest"
- Proposed refinement (DRAFT): extend OAIF2-037 (with OAIF2-003's canonicalization) so a wire
  plan declares its encoding family among evaluated formats (JSON, CBOR, protobuf, CDR, bounded
  binary), distinguishes canonical bytes from abstract values, and declares capacity limits;
  unknown fields and over-capacity inputs are refused or handled per the declared rule, never
  silently dropped.
- Proposed evidence (DRAFT): exact round-trip, unknown-field, capacity and canonicalization
  tests per declared encoding.
- Admission: owner-gated; external-format specification rights remain an owner/external concern.

## Service lifecycle / discovery / RPC / pub-sub / QoS cluster

### GSDV-12 — Service lifecycle (service, P0)

- CSV row: title "Service lifecycle"; proposed obligation "Unify declared state, effective
  readiness, dependency loss, cancellation, deadline and recovery semantics."; anchors
  `OAIF2-009;OAIF2-010`; acceptance evidence "Run transition matrix and dependency failure
  scenarios."
- Existing anchor text (verbatim):
  - OAIF2-009 — "Describe property, operation, action, event and stream"
  - OAIF2-010 — "Async delivery, lifecycle and cancellation semantics"
- Proposed refinement (DRAFT): extend OAIF2-010 so a service unifies declared state and
  effective readiness, and declares dependency-loss, cancellation, deadline and recovery
  semantics; readiness is never inferred from declaration alone.
- Proposed evidence (DRAFT): lifecycle transition matrix and dependency failure scenarios run.
- Admission: owner-gated.

### GSDV-13 — Service discovery and registry (discovery, P0)

- CSV row: title "Service discovery and registry"; proposed obligation "Define identity, scope,
  capabilities, availability, lease expiry and stale endpoint handling without mandating
  transport."; anchor `OAIF2-017`; acceptance evidence "Verify absent, duplicate, stale and
  incompatible advertisements."
- Existing anchor text (verbatim):
  - OAIF2-017 — "Declare distributed discovery and partition behavior"
- Proposed refinement (DRAFT): extend OAIF2-017 so a discovery record declares identity, scope,
  capabilities, availability, lease expiry and stale-endpoint handling, without mandating any
  transport; an expired lease's endpoint is stale, not available.
- Proposed evidence (DRAFT): absent, duplicate, stale and incompatible advertisements verified.
- Admission: owner-gated.

### GSDV-14 — Request and response (rpc, P0)

- CSV row: title "Request and response"; proposed obligation "Define correlation, bounded
  completion, cancellation, idempotency, retry policy and uncertain completion."; anchor
  `OAIF2-010`; acceptance evidence "Simulate timeout, duplicate requests and provider restart."
- Existing anchor text (verbatim):
  - OAIF2-010 — "Async delivery, lifecycle and cancellation semantics"
- Proposed refinement (DRAFT): extend OAIF2-010 so an operation declares request correlation,
  bounded completion, cancellation behavior, idempotency, retry policy and the uncertain-
  completion state; an uncertain outcome is reported as uncertain, never as success or failure.
- Proposed evidence (DRAFT): timeout, duplicate request and provider restart simulated; each
  resolves to a declared outcome class.
- Admission: owner-gated.

### GSDV-15 — Events and subscriptions (pubsub, P0)

- CSV row: title "Events and subscriptions"; proposed obligation "Define subscription lifecycle,
  snapshot versus delta, history, filtering and backpressure."; anchor `OAIF2-010`; acceptance
  evidence "Test subscribe/unsubscribe, producer loss, bounded queues and late join."
- Existing anchor text (verbatim):
  - OAIF2-010 — "Async delivery, lifecycle and cancellation semantics"
- Proposed refinement (DRAFT): extend OAIF2-010 so an event member declares subscription
  lifecycle, snapshot/delta semantics, history availability, filtering and backpressure; a late
  joiner's view is declared, not improvised.
- Proposed evidence (DRAFT): subscribe/unsubscribe, producer loss, bounded queues and late join
  tested.
- Admission: owner-gated.

### GSDV-16 — Communication QoS (qos, P0; tag: EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "Communication QoS"; proposed obligation "Declare reliability, ordering,
  durability, deadline, priority, bandwidth and resource trade-offs; map DDS/SOME-IP/uProtocol
  where applicable."; anchors `OAIF2-010;OAIF2-012`; acceptance evidence "Demonstrate actual
  claimed QoS under congestion and failure; report unsupported guarantees."
- Existing anchor text (verbatim):
  - OAIF2-010 — "Async delivery, lifecycle and cancellation semantics"
  - OAIF2-012 — "Finite resource requirements for embedded and high-volume data"
- Proposed refinement (DRAFT): extend OAIF2-012 (with OAIF2-010's delivery semantics) so a
  contract declares its QoS envelope (reliability, ordering, durability, deadline, priority,
  bandwidth, resource trade-offs) and any standards mapping (DDS/SOME-IP/uProtocol) is a
  declared, evaluated mapping rather than an implicit guarantee; an unsupported guarantee is
  reported as unsupported.
- Proposed evidence (DRAFT): claimed QoS demonstrated under congestion and failure; unsupported
  guarantees explicitly reported.
- Admission: owner-gated.

## Execution / OS / memory / resources cluster

### GSDV-21 — Real-time execution (execution, P0; tag: PHYSICAL_HARDWARE_REQUIRED)

- CSV row: title "Real-time execution"; proposed obligation "Define task activation,
  priorities, deadlines, jitter, scheduling policy assumptions and overload outcomes."; anchor
  `OAIF2-013`; acceptance evidence "Measure execution and deadline evidence on MCU and HPC
  reference targets."
- Existing anchor text (verbatim):
  - OAIF2-013 — "Real-time timing and clock domains declared separately"
- Proposed refinement (DRAFT): extend OAIF2-013 so a hard-real-time contract declares task
  activation, priorities, deadlines, jitter bounds, scheduling-policy assumptions and overload
  outcomes; an overload produces the declared outcome, not silent deadline loss.
- Proposed evidence (DRAFT): execution and deadline evidence measured on MCU and HPC reference
  targets. **Hardware-dependent (HIL):** never a simulated pass.
- Admission: owner-gated; hardware-dependent evidence blocks a simulated-only admission.

### GSDV-22 — OS and runtime portability (execution, P1; tag: EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "OS and runtime portability"; proposed obligation "Assess POSIX, AUTOSAR
  Classic/Adaptive, RTOS, Linux, QNX, Zephyr, FreeRTOS and bare metal; no universal OS
  dependency."; anchor `OAIF2-028`; acceptance evidence "Compile and run minimal profile
  without OS-specific dependencies."
- Existing anchor text (verbatim):
  - OAIF2-028 — "No mandatory runtime, cloud, vendor or AI"
- Proposed refinement (DRAFT): extend OAIF2-028 so the portability assessment names the runtime
  families evaluated (POSIX, AUTOSAR Classic/Adaptive, RTOS, Linux, QNX, Zephyr, FreeRTOS, bare
  metal) and the minimal profile carries no universal OS dependency.
- Proposed evidence (DRAFT): minimal profile compiles and runs without OS-specific
  dependencies; each assessed family records its evaluated scope.
- Admission: owner-gated.

### GSDV-24 — Memory ownership (memory, P0; tag: PHYSICAL_HARDWARE_REQUIRED)

- CSV row: title "Memory ownership"; proposed obligation "Define allocation, alignment, buffer
  ownership, lifetime, copying/loaning, concurrency and no-heap subset."; anchor
  `OAIF2-021`; acceptance evidence "Exercise buffer lifecycle and capacity across native
  bindings."
- Existing anchor text (verbatim):
  - OAIF2-021 — "Device-aware tensor, buffer ownership and synchronization"
- Proposed refinement (DRAFT): extend OAIF2-021 so a buffer member declares allocation,
  alignment, ownership, lifetime, copy/loan semantics, concurrency rules, and the no-heap
  subset where claimed; a binding refuses a lifecycle it cannot express.
- Proposed evidence (DRAFT): buffer lifecycle and capacity exercised across native bindings.
  **Hardware-dependent (HIL):** capacity/concurrency claims on target are never a simulated
  pass.
- Admission: owner-gated.

### GSDV-25 — Resource capability and budgets (resource, P0)

- CSV row: title "Resource capability and budgets"; proposed obligation "Declare CPU, memory,
  storage, energy, bandwidth, thermal and accelerator limits; distinguish measured from supplied
  evidence."; anchor `OAIF2-012`; acceptance evidence "Verify resource admission and explicit
  refusal under limited budgets."
- Existing anchor text (verbatim):
  - OAIF2-012 — "Finite resource requirements for embedded and high-volume data"
- Proposed refinement (DRAFT): extend OAIF2-012 so a contract declares its resource envelope
  (CPU, memory, storage, energy, bandwidth, thermal, accelerator limits) and each bound is
  labeled measured or supplied-evidence; admission under a limited budget is verified with
  explicit refusal on breach.
- Proposed evidence (DRAFT): resource admission verified and explicit refusal demonstrated under
  limited budgets.
- Admission: owner-gated.

## Heterogeneous computing / AI / calibration cluster

### GSDV-28 — Heterogeneous computing (accelerator, P1; tags: PHYSICAL_HARDWARE_REQUIRED;
### INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Heterogeneous computing"; proposed obligation "Declare accelerator capability,
  tensor shape/precision, memory transfers, version, scheduling and completion semantics.";
  anchors `OAIF2-021;OAIF2-061;OAIF2-062`; acceptance evidence "Compare independent CPU and
  accelerator implementations within declared tolerances."
- Existing anchor text (verbatim):
  - OAIF2-021 — "Device-aware tensor, buffer ownership and synchronization"
  - OAIF2-061 — "Preserve traceability for the accelerator binding-layer reference exercise"
  - OAIF2-062 — "Preserve traceability for the heterogeneous compute binding-layer reference
    exercise"
- Proposed refinement (DRAFT): extend OAIF2-021 so a device member declares accelerator
  capability, tensor shape/precision, memory-transfer semantics, version, scheduling and
  completion behavior. The refinement MUST NOT read past OAIF2-061/062's recorded scope: those
  rows preserve traceability for pinned-layer reference readings only and claim no CUDA/ROCm
  driver, device, kernel-launch, device-memory, stream or accelerator interoperability; any
  stronger claim needs new evidence, not this draft.
- Proposed evidence (DRAFT): independent CPU and accelerator implementations compared within
  declared tolerances. **Hardware-dependent (HIL) and independent-assessment-required:** never
  a simulated pass; agent-authored comparison is not independent assessment.
- Admission: owner-gated; double-blocked (hardware + independent assessment).

### GSDV-39 — AI model lifecycle (ai, P1)

- CSV row: title "AI model lifecycle"; proposed obligation "Define model identity, version,
  input/output schema, calibration, confidence, resource requirements, provenance and fallback
  evidence."; anchor `OAIF2-019`; acceptance evidence "Verify model compatibility and declared
  limits using offline synthetic data."
- Existing anchor text (verbatim):
  - OAIF2-019 — "AI model identity, uncertainty, resource and fallback requirements"
- Proposed refinement (DRAFT): extend OAIF2-019 so an ai-profile contract declares model
  identity and version, input/output schema, calibration basis, confidence representation,
  resource requirements, provenance and fallback evidence; an unbounded or unversioned model
  reference stays unreviewable.
- Proposed evidence (DRAFT): model compatibility and declared limits verified using offline
  synthetic data.
- Admission: owner-gated.

### GSDV-41 — Calibration and parameter management (calibration, P1; tag:
### EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "Calibration and parameter management"; proposed obligation "Map XCP/A2L, typed
  parameter domains, version, validation and controlled change evidence."; anchor
  `OAIF2-056`; acceptance evidence "Test sandbox parameter validation, invalid-value refusal and
  version mismatch."
- Existing anchor text (verbatim):
  - OAIF2-056 — "Preserve traceability for the measurement and calibration transport reference
    exercise"
- Proposed refinement (DRAFT): a refinement anchored at OAIF2-056 must respect its recorded
  scope (pinned-model request framing, checksum dissection and CAN transport filtering only; no
  XCP slave, ECU, link, A2L description or interoperability is claimed). The draft proposal is
  to declare typed parameter domains, parameter version, validation rules and controlled-change
  evidence at the contract layer, with any XCP/A2L mapping recorded as an evaluated external
  reference rather than a claimed interoperability.
- Proposed evidence (DRAFT): sandbox parameter validation, invalid-value refusal and version
  mismatch tested.
- Admission: owner-gated; XCP/A2L mapping remains an external-specification concern.

## Configuration / update / safety / security cluster

### GSDV-43 — Configuration and variants (configuration, P1)

- CSV row: title "Configuration and variants"; proposed obligation "Define immutable config
  identity, schema, hardware/software applicability, dependency and conflict rules."; anchor
  `OAIF2-011`; acceptance evidence "Verify incompatible variant rejection and deterministic
  resolution."
- Existing anchor text (verbatim):
  - OAIF2-011 — "Compose profiles and reject incompatible declarations"
- Proposed refinement (DRAFT): extend OAIF2-011 so a configuration carries an immutable
  identity and schema, declares hardware/software applicability, and states dependency and
  conflict rules; resolution is deterministic and a conflict is refused, not preferred.
- Proposed evidence (DRAFT): incompatible variant rejection and deterministic resolution
  verified.
- Admission: owner-gated.

### GSDV-45 — OTA and software maintenance (update, P0; tag:
### EXTERNAL_SPECIFICATION_REQUIRED)

- CSV row: title "OTA and software maintenance"; proposed obligation "Define update metadata,
  compatibility, staged state, rollback/forward recovery, evidence and software inventory; map
  Uptane/TUF where appropriate."; anchor `OAIF2-030`; acceptance evidence "Exercise interrupted
  update and safe recovery on isolated virtual targets."
- Existing anchor text (verbatim):
  - OAIF2-030 — "No silent release admission, certification or cutover"
- Proposed refinement (DRAFT): extend OAIF2-030 so an update declares its metadata,
  compatibility basis, staged states, rollback/forward recovery, evidence and software
  inventory; an interrupted update resolves to a declared state, and no cutover is silent.
  Uptane/TUF mapping, where evaluated, is recorded as an external reference.
- Proposed evidence (DRAFT): interrupted update and safe recovery exercised on isolated virtual
  targets.
- Admission: owner-gated.

### GSDV-47 — Functional safety interface obligations (safety, P0; tags:
### EXTERNAL_SPECIFICATION_REQUIRED; INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Functional safety interface obligations"; proposed obligation "Declare safety
  assumptions, safety classification context, safe state, fault reaction expectations and
  evidence links; never assign ASIL by interface alone."; anchor `OAIF2-016`; acceptance
  evidence "Independent safety review against applicable ISO 26262 work products."
- Existing anchor text (verbatim):
  - OAIF2-016 — "Physical effects require safety and timing constraints"
- Proposed refinement (DRAFT): extend OAIF2-016 so a physical-effect member declares safety
  assumptions, safety-classification context, safe state, fault-reaction expectations and links
  to evidence; the interface NEVER assigns an ASIL by itself — classification context is
  declared, not concluded.
- Proposed evidence (DRAFT): independent safety review against applicable ISO 26262 work
  products. Independent assessment is required; no agent-authored review can satisfy it.
- Admission: owner-gated; independent-assessment-blocked.

### GSDV-49 — Trust and authorization semantics (security, P0)

- CSV row: title "Trust and authorization semantics"; proposed obligation "Declare identity
  trust, authorization scope, session validity, trust boundary, revocation and protected data
  requirements without prescribing proprietary key stores."; anchor `OAIF2-015`; acceptance
  evidence "Verify access-policy and invalid-credential refusal with synthetic fixtures."
- Existing anchor text (verbatim):
  - OAIF2-015 — "Explicit trust and permission requirements"
- Proposed refinement (DRAFT): extend OAIF2-015 so an effectful member declares identity trust,
  authorization scope, session validity, trust boundary, revocation and protected-data
  requirements, without prescribing proprietary key stores; allowed access is never treated as
  authorization.
- Proposed evidence (DRAFT): access-policy and invalid-credential refusal verified with
  synthetic fixtures.
- Admission: owner-gated.

### GSDV-50 — Security lifecycle evidence (security, P0; tags:
### EXTERNAL_SPECIFICATION_REQUIRED; LICENSING_AUTHORIZATION_REQUIRED;
### INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Security lifecycle evidence"; proposed obligation "Represent vulnerability
  response, software bill of materials, provenance, incident status and update assurance; map
  ISO/SAE 21434 and applicable regulations."; anchor `OAIF2-029`; acceptance evidence "Review
  evidence trace and signed artifact verification in authorized build pipeline."
- Existing anchor text (verbatim):
  - OAIF2-029 — "External standards evaluation, licensing and provenance"
- Proposed refinement (DRAFT): extend OAIF2-029 so a security-lifecycle record represents
  vulnerability response, software bill of materials, provenance, incident status and update
  assurance; ISO/SAE 21434 and regulatory mapping is recorded as evaluated references with
  rights status, never as claimed compliance.
- Proposed evidence (DRAFT): evidence trace reviewed and signed artifact verification exercised
  in an authorized build pipeline. Triple-blocked (external spec + licensing + independent
  assessment); admission is beyond repository-internal means.
- Admission: owner-gated.

## Measurement / cost / conformance / API / observability cluster

### GSDV-58 — Measurement and trace (measurement, P1; tags:
### EXTERNAL_SPECIFICATION_REQUIRED; LICENSING_AUTHORIZATION_REQUIRED)

- CSV row: title "Measurement and trace"; proposed obligation "Map MDF, ODS and tracing formats;
  preserve sample identity, clock, uncertainty, units and provenance."; anchor `OAIF2-056`;
  acceptance evidence "Round-trip metadata and samples with declared loss and trace alignment."
- Existing anchor text (verbatim):
  - OAIF2-056 — "Preserve traceability for the measurement and calibration transport reference
    exercise"
- Proposed refinement (DRAFT): as with GSDV-41, any refinement at OAIF2-056 must respect its
  recorded scope. The draft proposal is to declare, at the contract layer, preservation of
  sample identity, clock, uncertainty, units and provenance, with MDF/ODS/tracing-format
  mapping recorded as evaluated external references subject to licensing.
- Proposed evidence (DRAFT): metadata and samples round-tripped with declared loss and trace
  alignment.
- Admission: owner-gated; licensing-blocked for format mapping.

### GSDV-66 — Affordable deployment and scaling (cost, P0; tag:
### PHYSICAL_HARDWARE_REQUIRED)

- CSV row: title "Affordable deployment and scaling"; proposed obligation "Provide optional
  minimal profiles, static allocation, offline build/test, dependency budgets and no forced paid
  vendor services."; anchors `OAIF2-012;OAIF2-011`; acceptance evidence "Demonstrate minimal
  profile on constrained reference target and document cost/resource trade-offs."
- Existing anchor text (verbatim):
  - OAIF2-012 — "Finite resource requirements for embedded and high-volume data"
  - OAIF2-011 — "Compose profiles and reject incompatible declarations"
- Proposed refinement (DRAFT): extend OAIF2-011/012 so a minimal profile is optional, supports
  static allocation and offline build/test, carries dependency budgets, and no paid vendor
  service is forced to exercise the profile.
- Proposed evidence (DRAFT): minimal profile demonstrated on a constrained reference target;
  cost/resource trade-offs documented. **Hardware-dependent (HIL):** the constrained-target
  demonstration is never a simulated pass.
- Admission: owner-gated.

### GSDV-67 — Independent conformance (conformance, P0; tag:
### INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Independent conformance"; proposed obligation "Define normative assertions,
  profile claim format, evidence tier and independent cross-implementation matrix."; anchors
  `OAIF2-050;OAIF2-040;OAIF2-067`; acceptance evidence "Two organizationally independent
  implementations pass applicable vectors and disclose exceptions."
- Existing anchor text (verbatim):
  - OAIF2-050 — "Specify structural schemas and independently reproduce canonical review payload
    bytes including Unicode key ordering"
  - OAIF2-040 — "Block complete binding admission where independent native conformance, rights
    and evidence are absent"
  - OAIF2-067 — "Join every obligation identifier to a normative clause and require
    obligation-specific evidence, so an identifier is testable rather than descriptive"
- Proposed refinement (DRAFT): extend OAIF2-067 (joined by OAIF2-050's independent reproduction
  and OAIF2-040's admission block) so a conformance claim states its normative assertions, a
  profile-claim format, an evidence tier, and an independent cross-implementation matrix; a
  claim without an organizationally independent implementation stays a claim, never a
  conformance.
- Proposed evidence (DRAFT): two organizationally independent implementations pass applicable
  vectors and disclose exceptions. Independent assessment is required; this repository cannot
  self-certify conformance and makes no conformance claim here.
- Admission: owner-gated; structurally owner/assessor-gated.

### GSDV-75 — Binding and API quality (api, P0; tag:
### INDEPENDENT_ASSESSMENT_REQUIRED)

- CSV row: title "Binding and API quality"; proposed obligation "Specify ownership, error
  mapping, cancellation, threading, ABI, alignment, language exceptions and platform support for
  each binding."; anchors `OAIF2-025;OAIF2-042`; acceptance evidence "Compile independent
  consumers and verify edge cases on declared language/platform matrix."
- Existing anchor text (verbatim):
  - OAIF2-025 — "Optional binding with exact source reference and declared loss"
  - OAIF2-042 — "Produce and assess exact restricted native-syntax model artifacts for eight
    technology families with immutable contract plans and unrepresentable semantics refusal"
- Proposed refinement (DRAFT): extend OAIF2-025 (with OAIF2-042's restricted-artifact
  assessment) so each binding specifies ownership, error mapping, cancellation, threading, ABI,
  alignment, language-exception behavior and platform support; undeclared platform behavior is
  refused, not assumed.
- Proposed evidence (DRAFT): independent consumers compiled; edge cases verified on the declared
  language/platform matrix. Independent assessment required.
- Admission: owner-gated.

### GSDV-76 — Logs, metrics and correlation (observability, P1)

- CSV row: title "Logs, metrics and correlation"; proposed obligation "Define severity, event
  identity, clock, causal correlation, bounded retention, redaction and dropped-event
  accounting."; anchor `OAIF2-024`; acceptance evidence "Verify correlation across providers and
  explicit incomplete trace handling."
- Existing anchor text (verbatim):
  - OAIF2-024 — "Diagnostics correlation and privacy"
- Proposed refinement (DRAFT): extend OAIF2-024 so a diagnostics contract declares severity,
  event identity, clock reference, causal correlation, bounded retention, redaction rules and
  dropped-event accounting; an incomplete trace is reported as incomplete, never silently
  complete.
- Proposed evidence (DRAFT): correlation verified across providers; incomplete-trace handling
  explicit.
- Admission: owner-gated.

---

## Owner hand-back list (issue #360 DoD limb 7)

All 31 rows have a drafted obligation-text delta and drafted evidence language above; each is
ready for an owner admission decision (the decision itself is owner-only and is NOT recorded
here). Structural blockers per row, taken from the CSV bracket tags:

| Blocker tag | Rows | Effect on admission |
| --- | --- | --- |
| (none) | GSDV-02, 07, 08, 09, 10, 12, 13, 14, 15, 25, 39, 43, 49, 76 | Draft ready; admission decision entirely owner-gated. |
| EXTERNAL_SPECIFICATION_REQUIRED | GSDV-01, 11, 16, 22, 41, 45, 47, 50, 58 | External-specification/rights concerns unresolved; drafts scope around them. |
| INDEPENDENT_ASSESSMENT_REQUIRED | GSDV-03, 28, 47, 50, 67, 75 | Independent assessment required; no agent artifact can supply it. |
| LICENSING_AUTHORIZATION_REQUIRED | GSDV-50, 58 | Licensing/rights clearance required before mapping claims. |
| PHYSICAL_HARDWARE_REQUIRED | GSDV-06, 21, 24, 28, 66 | Hardware-dependent; evidence is never a simulated pass. |

(Rows may carry several tags; GSDV-28 and GSDV-47 and GSDV-50 appear in multiple rows above.)

## Non-claims

No admission, conformance, qualification, certification or acceptance is claimed anywhere in
this document. All 105 OAIF2 register rows remain proposed and unadmitted. No
reviewer/approver/signer/review-date identity is recorded. This document edits no
`specification/` file, no `governance/` record and no obligation status; it proposes text and
the owner decides.