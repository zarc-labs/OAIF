# Liveness and supervision primitives — DRAFT proposal, drafted 2026-12-21

Provenance: DELEGATED_AGENT_SPEC_GAP_DRAFTS_2026-12-21

> **DRAFT — NOT ADMITTED.** Normative admission is reserved to the owner (core.md:5 "subject to
> normative approval"); the release-gate actor constraint (tests/test_release_gates.py:215)
> structurally prevents agent admission.

Status: **draft proposal**, authored 2026-12-21 in branch `gap/issue-363-spec-gap-drafts` at base
`6724cbacfdce9e04fba6f257abe58d9b85117a29`, answering OAIF issue #363. This file drafts contract-
level primitive vocabulary and proposed obligation text. It commits no schema, edits no
specification, adds no runtime code, and makes no liveness claim of any kind. No conformance,
qualification or approval claim is made.

## 1. The gap as declared

`specification/architecture.md:208-212` ("Resource and liveness non-claims"), measured:

> **Liveness: delegated, not provided.** Liveness is not a primitive of this model. No watchdog,
> heartbeat or monotonic-clock primitive exists anywhere in the reference package or in any
> committed schema. The `monotonic` value at `schemas/interface.schema.json:754` is an ordering
> kind for a value series, not a clock, and the wall-clock reads in `oaif/native.py` and the native
> slices bound a test run only. Liveness, health supervision, watchdog policy, degraded state and
> recovery reporting live in the implementing system and in that system's own assurance case,
> outside this repository. The need is recorded as a P0 discovery row at
> `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:47` (GSDV-46), whose
> `related_candidate_requirements` column reads `UNMAPPED`. … A reader must not infer liveness
> support from OAIF.

GSDV-46, the anchor row (`research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:47`, measured):

> `"GSDV-46","supervision","P0","NEW","Health and fault supervision","Define heartbeat, health,
> fault domain, watchdog policy metadata, degraded state and recovery reporting.","Exercise fault
> injection in isolated simulator and verify state transitions.","UNMAPPED","RECORDED_NEW_REQUIREMENT"`

This draft answers the **specification half** of that row — "Define heartbeat, health, fault
domain, watchdog policy metadata, degraded state and recovery reporting" — as declarative
vocabulary. The acceptance-evidence half ("Exercise fault injection in isolated simulator and
verify state transitions") is an act of an implementing system's own assurance case and stays
unmapped here.

## 2. What already exists in the committed tree (measured)

The draft builds on committed structure rather than inventing parallel vocabulary:

- **A prose health slot already exists.** `schemas/interface.schema.json:1399-1424` defines a
  `diagnostics` facet requiring `health_semantics`, `correlation` and `redaction_policy`, each a
  free-text string (1–4096 characters). `specification/profiles.md:25,44` gives the diagnostics
  profile the meaning "Observable health, redaction and evidence correlation" / "health semantics,
  evidence correlation and redaction policy", and OAIF2-024 (`specification/core.md:126`) obliges
  diagnostics-profile contracts to correlate access and state privacy-relevant data. No closed
  vocabulary governs `health_semantics` today: it is prose.
- **The only time-adjacent vocabulary is an ordering kind.** The `monotonic` value at
  `schemas/interface.schema.json:754` is one of four value-series ordering kinds
  (`monotonic`, `utc`, `simulation`, `external`). Per `specification/architecture.md:212` it is
  "an ordering kind for a value series, not a clock". The draft reuses it only to name the time
  base a *declared interval* is read against, and says so explicitly wherever it appears.
- **A classification vocabulary already exists for mappings.** The binding review record
  (`specification/interoperability.md:32-36`) classifies every source member `exact`,
  `conditional`, `lossy` or `unsupported`, lists degraded optional members explicitly, and makes
  them "not eligible for execution as conforming members". Degraded-state declarations below reuse
  this language instead of inventing a second scale.
- **The boundary is declared.** `README.md:14-16`: the candidate maps Specify · Validate · Bind ·
  Freeze · Evolve onto commands and review records that exist in this tree, and "deliberately does
  not advertise discovery or connection: the candidate defines binding review records, not a
  discovery wire protocol or automatic runtime deployment tool".

## 3. Design boundary — review-record semantics only

Every primitive below is a **declaration inside a contract, profile facet or review record** that
an implementing system makes about the supervision *it* operates. Nothing here is executed,
monitored, emitted or enforced by OAIF or by any tool in this repository. Mapped onto the declared
boundary:

| Verb | What the primitives do at this stage | What they never do |
| --- | --- | --- |
| **Specify** | closed vocabularies and declaration shapes, drafted as text here; admission would place them in a specification section and `$defs` enums | no runtime behavior is specified, because there is none to specify |
| **Validate** | structural and semantic document checks: a declaration is well-formed, its enum members exist, its references resolve — the same offline checks `validate`/`normalize` already perform | no monitoring, no polling, no observation of any running system |
| **Bind** | a binding review record may carry one supervision mapping entry per member, classified with the existing `exact`/`conditional`/`lossy`/`unsupported` vocabulary | no wire protocol, no transport, no discovery |
| **Freeze** | declarations are pinned by the freeze manifest like every tracked artifact | the manifest pins bytes, not supervision |
| **Evolve** | new primitives enter through a compatible version lineage or an extension; never auto-approved because they parse (`specification/future-interoperability.md:48`) | no auto-admission of generated supervision claims |

Explicit non-goals (deliberate, per the declaring text and issue #363): **no runtime claim, no
watchdog, no heartbeat emitter, no monotonic clock, no discovery, no wire protocol, no degraded-state
execution, no recovery automation.** A reader must not infer liveness support from OAIF
(`specification/architecture.md:212`), and nothing in this draft changes that sentence's truth.

## 4. Proposed primitive vocabulary

Six primitives, matching the six nouns of GSDV-46's obligation text. Each is a declaration shape;
proposed enum members are marked as draft and are open to owner revision. All would live beside
the existing `diagnostics` facet (`schemas/interface.schema.json:1397`) or as members of a review
record — owner decision at admission.

### 4.1 Heartbeat observation declaration (`heartbeat`)

What the declaring system states about an observation it expects its counterpart to publish.

| Field | Draft shape | Meaning |
| --- | --- | --- |
| `period` | a bound in the existing bounds grammar | the declared expected observation interval |
| `time_base` | enum, reusing the four ordering kinds at `schemas/interface.schema.json:754` (`monotonic`, `utc`, `simulation`, `external`) | which existing series-ordering semantics the declared interval is read against. **Not a clock primitive**: the ordering kind names the base, and declares nothing about how any clock behaves (`specification/architecture.md:212`) |
| `expected_by` | member or profile reference | which declared member's liveness the observation concerns |

Non-claim: the declaration states an expectation for review. OAIF emits no heartbeat, waits on
none, and fails nothing for a missing one.

### 4.2 Health state vocabulary (`health`)

A closed vocabulary for *classifying* declared health in a record — not a runtime state machine.

Proposed members (draft): `HEALTHY`, `DEGRADED`, `FAULTED`, `UNKNOWN`.

Rules drafted: a record classifying health uses only these members; `UNKNOWN` is the honest default
when no observation is declared; a classification is a statement in a reviewed document, never a
measurement OAIF took. The existing prose slot `diagnostics.health_semantics`
(`schemas/interface.schema.json:1400`) would remain valid; the vocabulary would structure what is
today free text, and admission would decide whether the prose slot is retired, kept, or bound to
the vocabulary — an owner act, not made here.

### 4.3 Fault domain declaration (`fault_domain`)

A named grouping inside a contract or review record declaring which members are expected to fail
together.

| Field | Draft shape | Meaning |
| --- | --- | --- |
| `id` | identifier in the existing grammar | the domain's name within its contract |
| `members` | array of member references | the members declared to share a fault domain |

Non-claim: domains are declarations for review. No isolation, partitioning or failure behavior is
specified or implied; actual fault containment is a property of the implementing system.

### 4.4 Watchdog policy metadata (`watchdog_policy`)

Metadata declaring what the implementing system states it will do when a declared observation is
missed.

Proposed reaction members (draft): `REPORT_ONLY`, `REINITIALIZE_COMPONENT`, `ENTER_DECLARED_STATE`.

Rules drafted: a policy declaration names one reaction per domain; `ENTER_DECLARED_STATE` requires
the entered state to be named by a `health` member or an explicit state declaration in the same
record. Non-claim: OAIF executes no reaction, watches no policy, and a `watchdog_policy` member is
metadata about the implementing system's own declared behavior — the word "watchdog" names a
declaration slot, not a mechanism OAIF provides.

### 4.5 Degraded-state declaration (`degraded_state`)

Which members tolerate degraded operation, and what degradation means for the contract, stated
with the binding record's existing classification language (`specification/interoperability.md:32-36`):

- a degraded member is listed explicitly, as degraded optional members already are;
- a degraded member is "not eligible for execution as conforming members" while degraded — the
  existing rule, reused verbatim in meaning;
- degradation never makes a required contract optional (the composition rule at
  `specification/interoperability.md:73` applies unchanged).

### 4.6 Recovery report shape (`recovery_reporting`)

The shape of a recovery report **record** — a document shape, not a runtime report:

| Field | Draft shape | Meaning |
| --- | --- | --- |
| `domain` | `fault_domain` id | the domain the report concerns |
| `entered` / `exited` | instants, each with a `time_base` | the declared interval of the degraded condition |
| `cause` | class reference or `UNDECLARED` | the declared cause class, honestly `UNDECLARED` when none is declared |
| `affected_members` | array of member references | the members the record declares affected |

Non-claim: the shape describes what a recovery report must state to be reviewable. Producing,
collecting or actuating reports is the implementing system's act.

## 5. Proposed obligation text (proposed, not admitted)

RFC 2119 terms below are proposals "subject to normative approval" (`specification/core.md:5`) and
carry no force until an owner admits them:

1. A contract or review record that declares supervision metadata MUST declare every interval
   against a named `time_base` drawn from the existing ordering-kind set, and MUST NOT present any
   declaration as a clock, a monitor or a runtime provision.
2. A health classification record MUST use only members of the declared health vocabulary, and
   MUST state `UNKNOWN` where no observation is declared.
3. A degraded-member declaration MUST list the member explicitly and MUST NOT render a required
   contract optional.
4. A watchdog-policy declaration MUST name exactly one reaction per fault domain, and any
   declared-state reaction MUST name that state in the same record.
5. The reference tool MUST NOT monitor, emit, wait on or enforce any supervision declaration; a
   declaration's validity is a document property, like every other validated field here.
6. No supervision declaration MAY be read as liveness support, connection permission, qualification
   or deployment eligibility. (`specification/architecture.md:212`: "A reader must not infer
   liveness support from OAIF.")

## 6. GSDV-46 trace analysis

- The draft defines exactly the six nouns of the row's obligation text — heartbeat, health, fault
  domain, watchdog policy metadata, degraded state, recovery reporting — so the row's
  `proposed_coverage_obligation` would be answered by the specification half if admitted.
- The row's `acceptance_evidence` ("Exercise fault injection in isolated simulator and verify state
  transitions") belongs to an implementing system's assurance case, outside this repository
  (`specification/architecture.md:212`). It stays unmapped; no draft here can satisfy it.
- The row's `related_candidate_requirements` stays `UNMAPPED` and its status stays
  `RECORDED_NEW_REQUIREMENT`. `specification/architecture.md:212` states that assigning a
  disposition "is an owner act requiring a named authority, and none has been recorded"; this draft
  creates no disposition and maps the row to no OAIF2 candidate. GSDV-27 (`REJECTED_JUSTIFIED`) is
  untouched.

## 7. Non-goals and what admission would require

Non-goals: everything in §3's non-goal list; any suggestion that OAIF provides supervision; any
discovery, wire or runtime artifact; any edit to oaif/ code.

Admission would require, as owner acts: specification text and `$defs` enums for the six
vocabularies; a decision on the fate of the prose `diagnostics.health_semantics` slot
(`schemas/interface.schema.json:1399-1424`); suite coordination for any schema-affecting change;
and a freeze-manifest republish. Until then `specification/architecture.md:208-212` stands as the
honest record, and this file is a proposal against it — nothing more.