# GSDV NEW_REQUIREMENT — new-obligation DRAFTS for owner admission (issue #361)

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT — non-normative**. Authored 2026-12-21 in branch
`gap/issue-361-new-requirement-drafts` of zarc-labs/OAIF under the owner delegation of 2026-12-21, registered
in the delegation record DELEGATED-DECISIONS-2026-12-21.md — an out-of-tree working file that was never
pushed or carried into this repository, so neither the branch nor that record is resolvable from committed
bytes as measured on 2026-12-23 (`git ls-remote --heads https://github.com/zarc-labs/OAIF.git | grep -c
"refs/heads/gap"` → 0 lines). No human
reviewer, approver, signer or decision-maker is named or implied anywhere in this record.

This file drafts proposed obligation text for the 21 global-SDV rows whose recorded disposition
is `RECORDED_NEW_REQUIREMENT`. It creates **no** `OAIF2-nnn` row, edits **no** specification
file, touches **no** governance record, and claims **no** admission, conformance, qualification,
certification or acceptance. Admission is owner-gated by construction (see the structural
ceiling below); the owner decides, the agent drafts.

Base revision pin: `9540a15524f90bdb5ca38d59b2279185bed06eec` (`origin/pre-main` at the time of
drafting). All measurements in this file were taken at that revision unless stated otherwise.

## 1. Published count, with its re-measurement command

Measured: the source CSV holds **80** rows, of which **21** carry a `status` containing
`RECORDED_NEW_REQUIREMENT`.

Re-measurement command (from the repository root at the pinned revision):

```
python -c "import csv; rows=list(csv.DictReader(open('research/global-sdv-coverage-2026-12-18/coverage-obligations.csv',encoding='utf-8'))); nr=[r for r in rows if 'NEW_REQUIREMENT' in r['status']]; print(len(rows), len(nr)); print(','.join(r['id'] for r in nr))"
```

Output at the pinned revision:

```
80 21
GSDV-05,GSDV-20,GSDV-23,GSDV-26,GSDV-30,GSDV-33,GSDV-37,GSDV-42,GSDV-44,GSDV-46,GSDV-51,GSDV-52,GSDV-60,GSDV-62,GSDV-63,GSDV-64,GSDV-65,GSDV-70,GSDV-72,GSDV-77,GSDV-78
```

This matches the 21 IDs listed in issue #361 exactly; the issue premise was verified, not
assumed. The `RECORDED_NEW_REQUIREMENT` vocabulary is defined at
`research/global-sdv-coverage-2026-12-18/dispositions.md` §3: "Relevance confirmed; no current
`OAIF2-nnn` row carries the subject, so a new requirement is needed." The per-row "why no
existing row carries the subject" statements in §4 below are condensed from the measured
"Basis examined" column of that file's §9 per-row record.

## 2. The structural ceiling — admission is owner-only, and this record does not weaken it

Three measured facts make admission structurally owner-gated in this repository:

1. `tests/test_release_gates.py:215` — every granted-gate decision record must satisfy
   `assertNotIn("agent", record["actor"].lower(), "an agent-authored record is not an
   independent human approval")`. A decision record whose actor contains "agent" fails the
   release-gate test by construction. No agent-authored artifact can pass an admission gate,
   and this record does not attempt to, nor does it alter the gate.
2. `governance/release-gates.json:13` — `"normative_admission": "NOT_APPROVED"` (measured).
   No normative state is changed anywhere in this tranche.
3. `specification/core.md` §1 — RFC 2119 terms (MUST/MUST NOT/SHOULD/MAY) express proposed
   obligations "subject to normative approval". The obligation sentences drafted below inherit
   that subordination: as drafted here they are proposals, not obligations.

Therefore: creating any `OAIF2-nnn` row, editing `specification/requirements.md` or
`specification/core.md`, and recording any admission decision are **owner acts**. Every entry
below is a DRAFT proposal handed to the owner (§6). The gate is stated as a ceiling, never
weakened, routed around, or simulated.

## 3. Proposed namespace placement (placeholder only)

Measured at the pinned revision: `specification/requirements.md` is a single flat table holding
exactly **105** rows, `OAIF2-001` … `OAIF2-105`, none normatively admitted
(command: `grep -c "^| OAIF2-" specification/requirements.md` → `105`).

Proposal (draft, owner decides): the 21 drafts below carry placeholder slots
**OAIF2-106 … OAIF2-126**, assigned in ascending GSDV-id order. The placeholders:

- carry no normative force and name no admission;
- are sequential continuation of the measured register, not a new namespace — the register has
  no sub-namespace convention today;
- may be renumbered, merged, split or rejected wholesale by the owner at admission, and may
  collide with placeholder ranges proposed by concurrent Wave II draft packages (e.g. the
  REFINE_EXISTING epic, issue #359-adjacent P-F drafts); final ID assignment is set by the
  owner at integration/admission time, never here.

No row was created in `specification/requirements.md`; that file is untouched by this tranche.

## 4. Per-row DRAFT proposals (21 of 21)

Reading each entry: **Draft obligation (DRAFT)** is the proposed RFC 2119-sense obligation
sentence, subject to normative approval per `specification/core.md` §1. **Proposed acceptance
evidence (DRAFT)** is drawn from the CSV `acceptance_evidence` column plus the CSV blocker tags.
**Why no existing OAIF2 row carries the subject** is condensed from
`dispositions.md` §9 "Basis examined" (measured in-tree at the pinned revision). **Evidence
status** uses: `LOCAL-SIMULABLE` = the evidence class is authorable and runnable in this
repository (by CI, not by this record — no test was run locally per the 2026-12-21 no-local-build
directive); plus CSV blocker tags `EXTERNAL_SPECIFICATION_REQUIRED` (an external specification
edition/content is needed and is not in this tree) and `INDEPENDENT_ASSESSMENT_REQUIRED` (a
second organisation must review/implement/approve), verbatim from the mission section 20
vocabulary at `dispositions.md` §3. **Admission** on every row: owner-gated, per §2; no row
below is admitted.

Hardware honesty rule applied throughout: no simulated exercise is a hardware pass. Where a
subject has a physical referent, the draft says so and the local evidence class is labelled as
simulation only.

### GSDV-05 — Coordinate and orientation semantics

- CSV: domain `spatial`, priority P0, proposed disposition NEW,
  status `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]`, nearest trace lead
  `OAIF2-022` (a trace lead, not a verified equivalence).
- Draft obligation (DRAFT, placeholder OAIF2-106): A contract that names a spatial or
  temporal frame SHOULD declare frame identity, handedness, axis order, units, time reference,
  rotation representation and transform-validity metadata, and MUST refuse a reference to a
  frame it does not declare.
- Proposed acceptance evidence (DRAFT): verify transforms across vehicle, sensor, map and world
  frames; refuse unknown frames. Transform and covariance validity require domain evidence
  (`specification/profiles.md`: "Unit conversions, transforms, calibration, uncertainty and
  physical safety require domain evidence") — physical qualification is hardware-dependent and
  is never a simulated pass.
- Why no existing OAIF2 row carries the subject: the robotics facet of
  `schemas/interface.schema.json` declares frames/reference_frame/convention/time_semantics and
  OAIF2-022 refuses undeclared reference frames, but handedness, axis order, rotation
  representation, covariance and transform validity are measured absent from the tree
  (`dispositions.md` §9, GSDV-05 row).
- Evidence status: LOCAL-SIMULABLE (frame-refusal vectors) + EXTERNAL_SPECIFICATION_REQUIRED
  (an external frame-convention authority for any transform claim).
- Admission: owner-gated (§2).

### GSDV-20 — Distributed, domain and zonal topology

- CSV: domain `architecture`, P0, NEW, status `RECORDED_NEW_REQUIREMENT`, nearest trace lead
  `OAIF2-017`.
- Draft obligation (DRAFT, placeholder OAIF2-107): An architecture declaration SHOULD represent
  nodes, zones, gateways, capabilities, dependencies and failure domains independently of
  physical layout, and one service graph SHOULD be composable over both a distributed and a
  central/zonal reference layout without redeclaring the graph.
- Proposed acceptance evidence (DRAFT): map an equivalent service graph on distributed and
  central/zonal reference layouts; both layouts are repository-authored fixtures.
- Why no existing OAIF2 row carries the subject: OAIF2-017, OAIF2-011/035 cover discovery,
  exact pins and blocked state, but no node/zone/gateway/failure-domain vocabulary exists in
  the tree (`dispositions.md` §9, GSDV-20 row).
- Evidence status: LOCAL-SIMULABLE. Survey prioritization hint (draft only, issue #361):
  cloud-native vehicle development elevates this row.
- Admission: owner-gated (§2).

### GSDV-23 — Mixed-criticality partition contracts

- CSV: domain `isolation`, P0, NEW, status `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-108): A mixed-criticality contract SHOULD declare
  temporal and spatial resource boundaries, isolation assumptions, inter-partition communication
  channels and degraded behaviour, and MUST NOT present an interface declaration as safety
  evidence.
- Proposed acceptance evidence (DRAFT): verify declared boundaries with approved test evidence.
  The "approved test evidence" belongs to an assessor: boundary approval is
  INDEPENDENT_ASSESSMENT_REQUIRED, and no safety claim may be made from the interface alone.
- Why no existing OAIF2 row carries the subject: the adaptation facet carries isolation
  {none,shared,process,partition} and a safety facet exists, but no requirement names partition
  boundaries or inter-partition contracts (`dispositions.md` §9, GSDV-23 row).
- Evidence status: declaration drafting is local; boundary approval is
  INDEPENDENT_ASSESSMENT_REQUIRED. Safety-critical referents are hardware/system-dependent and
  are never a simulated pass.
- Admission: owner-gated (§2).

### GSDV-26 — Power and energy lifecycle

- CSV: domain `power`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-109): A contract SHOULD declare power-domain
  metadata: wake, sleep, shutdown, brownout, thermal-derating states and per-domain availability.
- Proposed acceptance evidence (DRAFT): test state transitions and recovery under **simulated**
  power changes. Simulation of power behaviour is not a hardware verification; brownout and
  thermal behaviour on real power domains is hardware-dependent and no simulated transition is
  a pass for a hardware claim.
- Why no existing OAIF2 row carries the subject: no power-domain, wake/sleep or derating
  vocabulary exists anywhere in `oaif/*.py`, `schemas/*.json` or `specification/*.md` (measured:
  `power.domain` ABSENT; the state facet can carry a mode graph once a requirement asks)
  (`dispositions.md` §9, GSDV-26 row).
- Evidence status: LOCAL-SIMULABLE (state-transition vectors only; hardware-dependent claims
  flagged).
- Admission: owner-gated (§2).

### GSDV-30 — Abstract command intent

- CSV: domain `vehicle-control`, P0, EXTEND (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-110): The contract model SHOULD separate
  observation from command intent: a command declaration SHOULD carry authority, preconditions,
  arbitration, validity interval, confirmation and safe-refusal metadata, and observation data
  MUST NOT carry actuation authority.
- Proposed acceptance evidence (DRAFT): verify abstract authorization, conflict and expiry in
  simulation. The row itself excludes any real-vehicle actuation procedure; simulated
  authorization checks are not actuation evidence and no real-vehicle procedure is drafted here.
- Why no existing OAIF2 row carries the subject: members carry `access`/`effect` and OAIF2-015/016
  refuse unrestricted agent authority and require concrete bounds for physical effects, but no
  authority, arbitration, validity-interval or confirmation field exists
  (`dispositions.md` §9, GSDV-30 row; `specification/profiles.md`: "AI output is data, not
  authority to execute physical actions").
- Evidence status: LOCAL-SIMULABLE (authorization/conflict/expiry vectors; real-vehicle
  actuation is out of scope by the row's own text).
- Admission: owner-gated (§2).

### GSDV-33 — EV battery and propulsion

- CSV: domain `battery`, P1, MAP (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-111): A battery/propulsion domain vocabulary SHOULD
  represent state-of-charge, state-of-health, power and energy limits, charging state,
  temperature and contactor status, each with explicit uncertainty where the source is measured
  rather than nominal.
- Proposed acceptance evidence (DRAFT): test incompatible units, range limits and unavailable
  battery status. Any correspondence claim to a real battery-management system needs the external
  catalogue (EXTERNAL_SPECIFICATION_REQUIRED).
- Why no existing OAIF2 row carries the subject: the absence/range/unit machinery exists (typeRef,
  exact endpoints, nullable/optional distinction, `unavailable`/`stale` outcomes, OAIF2-004
  refusals), but the battery vocabulary itself (SOC/SOH/contactor) appears nowhere in the tree
  (`dispositions.md` §9, GSDV-33 row).
- Evidence status: LOCAL-SIMULABLE (unit/refusal vectors) + EXTERNAL_SPECIFICATION_REQUIRED.
- Admission: owner-gated (§2).

### GSDV-37 — Driving assistance status

- CSV: domain `adas`, P1, MAP (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-112): A driving-assistance contract SHOULD represent
  assistance mode, availability, operational design domain, degradation, driver interaction and
  system limitations, and MUST NOT let a declaration be read as a capability claim.
- Proposed acceptance evidence (DRAFT): verify transitions and explicit uncertainty using
  simulated observations. An ODD authority is needed for any correspondence claim
  (EXTERNAL_SPECIFICATION_REQUIRED).
- Why no existing OAIF2 row carries the subject: no ODD/degradation vocabulary exists; the state
  facet plus the outcome enum can carry mode and availability transitions once a requirement
  names them, and `specification/profiles.md` forbids reading a declaration as a capability
  (`dispositions.md` §9, GSDV-37 row).
- Evidence status: LOCAL-SIMULABLE (simulated transitions) + EXTERNAL_SPECIFICATION_REQUIRED.
- Admission: owner-gated (§2).

### GSDV-42 — Persistence and storage

- CSV: domain `persistence`, P1, EXTEND (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-113): A contract SHOULD declare durability,
  consistency, transaction, recovery, schema-migration and storage-limit semantics for the state
  it exposes.
- Proposed acceptance evidence (DRAFT): test power-loss simulation, interrupted write and
  recovery semantics; simulation classes are local fixtures.
- Why no existing OAIF2 row carries the subject: the state facet carries persistence
  {volatile,durable} and recovery {reset,restore,reconcile}, with
  `specification/profiles.md`'s own limit "Persistence means contract-visible state retention,
  not automatic durable storage"; no transaction, consistency or migration vocabulary exists
  (`dispositions.md` §9, GSDV-42 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-44 — Application packaging and deployment

- CSV: domain `deployment`, P0, EXTEND (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-114): A deployment declaration SHOULD state software
  identity, dependencies, target capabilities, installation state, compatibility and health
  outcomes, and MUST describe deployment intent without performing deployment.
- Proposed acceptance evidence (DRAFT): test deployment on independent virtual and embedded
  profiles. The ceiling is structural: an interface describes deployment intent and never
  performs it.
- Why no existing OAIF2 row carries the subject: `schemas/consumer-requirement.schema.json`
  excludes deployment decisions, composition and the `embedded` profile exist, but no requirement
  names software identity, dependency, installation-state or health semantics
  (`dispositions.md` §9, GSDV-44 row).
- Evidence status: LOCAL-SIMULABLE. Survey prioritization hint (draft only): cloud-native
  vehicle development elevates this row.
- Admission: owner-gated (§2).

### GSDV-46 — Health and fault supervision

- CSV: domain `supervision`, P0, NEW, status `RECORDED_NEW_REQUIREMENT`,
  `related_candidate_requirements` = `UNMAPPED` (measured).
- Draft obligation (DRAFT, placeholder OAIF2-115): A supervision contract SHOULD define heartbeat,
  health reporting, fault domain, watchdog-policy metadata, degraded state and recovery reporting
  as declaration vocabulary, without the framework itself providing any liveness primitive.
- Proposed acceptance evidence (DRAFT): exercise fault injection in an isolated simulator and
  verify state transitions. Fault injection in a simulator is a local evidence class; real
  watchdog behaviour in a target system is hardware/system-dependent and is never a simulated
  pass.
- Why no existing OAIF2 row carries the subject: the diagnostics facet's health_semantics /
  correlation / redaction_policy are free text; `watchdog`, heartbeat, fault-domain and
  degraded-state vocabulary are measured absent, and `specification/architecture.md`
  "Resource and liveness non-claims" records that no watchdog, heartbeat or monotonic-clock
  primitive exists anywhere in the reference package or committed schemas, delegating liveness to
  the implementing system. That document also records that the GSDV-46 row's
  `proposed_disposition` was a 2026-12-18 discovery-pass proposal, "not an owner decision".
- Evidence status: LOCAL-SIMULABLE (isolated fault-injection vectors; hardware-dependent
  supervision flagged).
- Admission: owner-gated (§2).

### GSDV-51 — Privacy and data governance

- CSV: domain `privacy`, P0, NEW, status `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-116): A data-bearing contract SHOULD declare data
  category, permitted purposes, consent where required, retention, access, minimization, locality
  and deletion obligations, and MUST NOT permit a compliance or legality inference from the
  declaration.
- Proposed acceptance evidence (DRAFT): verify policy decisions and a redacted synthetic export.
  Jurisdiction-specific review is required and belongs to an independent reviewer
  (INDEPENDENT_ASSESSMENT_REQUIRED); no legal determination is made in this record.
- Why no existing OAIF2 row carries the subject: the diagnostics facet carries redaction_policy
  and OAIF2-024 covers diagnostics correlation and privacy as a named gap; `consent` and
  `jurisdiction` are measured absent and no data-category, purpose, minimization, locality or
  deletion field exists (`dispositions.md` §9, GSDV-51 row).
- Evidence status: LOCAL-SIMULABLE (synthetic policy vectors) +
  INDEPENDENT_ASSESSMENT_REQUIRED (jurisdiction-specific review).
- Admission: owner-gated (§2). Survey prioritization hint (draft only): type-approval
  traceability elevates this row.

### GSDV-52 — Vehicle-to-cloud and fleet

- CSV: domain `cloud`, P1, EXTEND (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-117): A vehicle-to-cloud contract SHOULD define
  connectivity state, offline queueing, reconciliation semantics, remote-telemetry scope and
  tenant boundaries.
- Proposed acceptance evidence (DRAFT): simulate disconnect, reconnect, duplicate delivery and
  eventual reconciliation; local simulation classes.
- Why no existing OAIF2 row carries the subject: the distribution facet already models
  connectivity {connected,intermittent,offline} and partition {reject,local_fallback,store_forward}
  (offline queueing), and OAIF2-041 covers real local protocol exchanges, but no tenant-boundary
  or reconciliation semantics exists (`dispositions.md` §9, GSDV-52 row).
- Evidence status: LOCAL-SIMULABLE. Survey prioritization hint (draft only): cloud-native
  vehicle development elevates this row.
- Admission: owner-gated (§2).

### GSDV-60 — Tool and generator contracts

- CSV: domain `engineering`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-118): A tool or generator contract SHOULD declare
  tool capability, input/output artifacts, reproducibility, dependencies and execution
  provenance.
- Proposed acceptance evidence (DRAFT): regenerate identical artifacts from pinned inputs in two
  environments; two-environment regeneration is a local reproducibility class.
- Why no existing OAIF2 row carries the subject: OAIF2-052 freezes exact candidate artifacts and
  detects drift, OAIF2-068 covers the standalone derivation corpus, and `oaif/baseline.py` /
  `oaif/digest_index.py` exist, but no requirement names tool capability, artifact I/O or
  execution provenance (`dispositions.md` §9, GSDV-60 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-62 — Service, repair and replacement

- CSV: domain `maintenance`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-119): A maintenance contract SHOULD define component
  substitution identity, compatibility, service history, lifecycle evidence and repair-data
  access scope.
- Proposed acceptance evidence (DRAFT): simulate component replacement and incompatible-firmware
  refusal; local simulation classes.
- Why no existing OAIF2 row carries the subject: OAIF2-026 gives conservative change
  classification, OAIF2-034 explicit member availability and blocked required mapping, and
  `schemas/binding.schema.json` carries unsupported/lossy classification, but no
  component-substitution identity, service history or repair-data scope exists
  (`dispositions.md` §9, GSDV-62 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-63 — Decommissioning and reuse

- CSV: domain `end-of-life`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-120): An end-of-life contract SHOULD declare data
  removal, ownership transfer, credential retirement, component reuse and battery lifecycle
  evidence.
- Proposed acceptance evidence (DRAFT): verify synthetic ownership transfer and recorded
  disposal/erasure outcomes; synthetic records are local.
- Why no existing OAIF2 row carries the subject: the trust facet's revocation {required,
  not_applicable} is the only carrier; nothing names ownership transfer, erasure or component
  reuse (`dispositions.md` §9, GSDV-63 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-64 — Internationalization and accessibility

- CSV: domain `localization`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-121): The framework SHOULD support language,
  Unicode, regional units, locale, accessibility metadata and market-specific capabilities
  independently of wire identity, and a display locale MUST NOT alter a machine identifier.
- Proposed acceptance evidence (DRAFT): test multilingual and regional variant records with
  stable machine identifiers; local fixtures.
- Why no existing OAIF2 row carries the subject: canonical UTF-8 key ordering (OAIF2-003) and
  stable machine identity (OAIF2-005) exist, but no language/locale/regional-unit/accessibility
  field exists, and `specification/core.md` §3 makes a regional-unit difference a mapping
  decision rather than a conversion (`dispositions.md` §9, GSDV-64 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-65 — Regulatory applicability

- CSV: domain `regional`, P0, MAP (recorded as NEW_REQUIREMENT), status
  `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-122): A contract SHOULD be able to declare
  jurisdiction, vehicle category, market and effective revision for regulatory applicability
  (including UNECE, ISO, EU, US, China, India and Japan obligations), and the declaration MUST
  NOT assert compliance.
- Proposed acceptance evidence (DRAFT): independent jurisdiction-specific review with
  source/version evidence. The regulation set itself and the jurisdiction-specific legal review
  are outside this repository; no legal determination is made in this record.
- Why no existing OAIF2 row carries the subject: OAIF2-030 and `governance/release-gates.json`
  already forbid inferring certification from metadata; the only jurisdiction-shaped vocabulary
  is `bindings/catalog.json` `regions` (99 of 103 entries say `global`); no requirement lets a
  contract declare jurisdiction, vehicle category, market or effective revision; `jurisdiction`
  is measured absent (`dispositions.md` §9, GSDV-65 row).
- Evidence status: declaration drafting is local; EXTERNAL_SPECIFICATION_REQUIRED (regulation
  editions) + INDEPENDENT_ASSESSMENT_REQUIRED (jurisdiction review).
- Admission: owner-gated (§2).

### GSDV-70 — Supplier interface delivery

- CSV: domain `supply-chain`, P0, NEW, status `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]`.
- Draft obligation (DRAFT, placeholder OAIF2-123): A supplier interface handoff SHOULD declare
  component/interface versions, integration assumptions, dependency and assurance evidence, and
  maintenance and replacement obligations, and a handoff missing mandatory evidence MUST be
  rejected.
- Proposed acceptance evidence (DRAFT): validate a synthetic supplier handoff with an
  organizationally independent consumer. Independent-consumer validation is
  INDEPENDENT_ASSESSMENT_REQUIRED and outside this repository. Rights clearance is out of scope:
  supplier-delivery subjects touch licensed surfaces and no legal determination is made here.
- Why no existing OAIF2 row carries the subject: `schemas/provider-offer.schema.json` and
  `schemas/consumer-requirement.schema.json` are exactly a handoff pair and `oaif/interop.py`
  refuses to read a match as permission; OAIF2-035 resolved required roles and OAIF2-047 evidence
  intake exist, but no requirement mandates the handoff record's version, assumption, assurance,
  maintenance and replacement fields (`dispositions.md` §9, GSDV-70 row).
- Evidence status: synthetic-handoff drafting is local; INDEPENDENT_ASSESSMENT_REQUIRED.
- Admission: owner-gated (§2).

### GSDV-72 — Energy efficiency and sustainability

- CSV: domain `energy`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-124): A contract SHOULD declare energy measurement
  scope, thermal/power budget, resource usage and lifecycle provenance, and MUST NOT claim
  physical accuracy from metadata alone.
- Proposed acceptance evidence (DRAFT): compare measured and supplied evidence and refuse invalid
  equivalence; the comparison classes are local.
- Why no existing OAIF2 row carries the subject: the resource facet has no energy or thermal
  dimension; OAIF2-012 budgets exist and `specification/profiles.md` refuses reading limits as
  guarantees; the measured-vs-supplied distinction the row wants exists as provenance in
  `oaif/qualification.py` but not as a resource claim class (`dispositions.md` §9, GSDV-72 row).
- Evidence status: LOCAL-SIMULABLE. Physical energy behaviour is hardware-dependent and no
  simulated measurement is a hardware pass.
- Admission: owner-gated (§2).

### GSDV-77 — Availability and failover

- CSV: domain `resilience`, P0, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-125): An availability contract SHOULD declare
  redundancy roles, failover state, continuity scope, service degraded behaviour and recovery
  evidence, and continuity MUST stay distinct from safety certification.
- Proposed acceptance evidence (DRAFT): verify simulated provider loss and recovery; the row
  itself requires continuity to remain distinct from safety certification.
- Why no existing OAIF2 row carries the subject: `specification/interoperability.md:123` states a
  match is "never proof of redundancy"; the distribution facet partition and adaptation isolation
  and OAIF2-017 partition behaviour exist, but no redundancy role, failover state, continuity
  scope or degraded-service reporting exists (`dispositions.md` §9, GSDV-77 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

### GSDV-78 — Vehicle product line and feature capability

- CSV: domain `variant`, P1, NEW, status `RECORDED_NEW_REQUIREMENT`.
- Draft obligation (DRAFT, placeholder OAIF2-126): A product-line declaration SHOULD define
  market/trim/hardware/software capability variants, feature applicability and incompatibility,
  and entitlement MUST stay distinct from availability.
- Proposed acceptance evidence (DRAFT): test profile composition across base and premium synthetic
  vehicle variants; local composition fixtures.
- Why no existing OAIF2 row carries the subject: OAIF2-034 gives explicit member availability and
  blocked required mapping and OAIF2-011/035 profile composition refuses incompatible
  declarations, but no market/trim/hardware/software variant identity and no
  entitlement-vs-availability separation exists (`dispositions.md` §9, GSDV-78 row).
- Evidence status: LOCAL-SIMULABLE.
- Admission: owner-gated (§2).

## 5. Prioritization hints (draft only — no priority is imposed on the owner)

From the industry survey leg of issue #361: cloud-native vehicle development elevates GSDV-52,
GSDV-44 and GSDV-20; type-approval traceability elevates the safety/security/privacy leg
(GSDV-51 here; GSDV-47/-49/-50 are tracked under the REFINE epic). These are hints for the
owner's admission ordering, not decisions.

## 6. Owner hand-back list (admission decisions)

The following are owner acts. None was performed by this record; the structural ceiling of §2
applies to each:

1. Decide, per row above, whether to admit a requirement; admitted rows get real `OAIF2-nnn` IDs
   (placeholders OAIF2-106…126 are proposals only) and land in `specification/requirements.md` —
   an owner-side edit this tranche deliberately did not make.
2. Ratify or rewrite each drafted obligation sentence (RFC 2119 terms remain "subject to
   normative approval", `specification/core.md` §1).
3. Set the evidence bar per row: which rows are admissible on local simulation alone, which
   carry EXTERNAL_SPECIFICATION_REQUIRED (GSDV-05, -33, -37, -65) and which carry
   INDEPENDENT_ASSESSMENT_REQUIRED (GSDV-23, -51, -65, -70) blockers before evidence can be
   recorded.
4. Note for the admission wave: the completion register sits 2,091 bytes (0.27%) under its
   publication bound (per issue #361), so any owner-side row-adding wave must re-measure it —
   an owner-side concern, recorded here so it is not lost.
5. Rights/licensing: GSDV-70 (supplier delivery) and adjacent data-space subjects touch licensed
   surfaces; no legal determination was made in this record (issue #361 non-goals).

## 7. Non-claims

- No `OAIF2-nnn` row was created; `specification/requirements.md` and `specification/core.md`
  are untouched by this tranche (measured: the register still holds exactly 105 rows at the
  pinned revision).
- No governance record, release-gate state or baseline state was changed;
  `governance/release-gates.json` still reads `normative_admission: NOT_APPROVED`.
- Nothing in this file is an admission, conformance, qualification, certification or acceptance
  claim. The framework remains a frozen review candidate ("not an approved normative standard or
  production release", `governance/design-freeze.md`).
- No test was run for this record (2026-12-21 no-local-build directive); evidence classes named
  above are proposals whose runs belong to CI and, where flagged, to independent assessors or
  hardware rigs.
- No reviewer, approver, signer or review-date identity is recorded anywhere in this file.