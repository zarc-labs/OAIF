# DRAFT ARXML binding designs for the AUTOSAR Classic/Adaptive planned rows — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT design record**, authored 2026-12-21 in branch `gap/issue-345-arxml-drafts`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #345
("Draft ARXML bindings for AUTOSAR Classic/Adaptive planned rows"). This record changes no
catalog state, admits no row, records no reviewer/approver/signer identity, and claims no
qualification, conformance, certification, acceptance, adoption or runtime integration.
Every mapping note below is a **draft** pending owner admission; admission is owner-gated.

## Licence constraint on this record (hard)

AUTOSAR specification content is member-encumbered. This record reproduces **no ARXML schema
text, no XSD element text and no licence-encumbered bytes**. It uses public bibliographic
references only: release names as publicly documented (see Industry anchor), and element
concept names at the level of public summaries (software component, port, service interface,
data type, ECU extraction, system template, manifest). AUTOSAR membership/licence tier is an
**external prerequisite** recorded in the Rights section; nothing here asserts that any
licence has been requested, granted or accepted.

## Measured state at the pinned revision

Issue #345 was filed against revision `6724cbac`; this record is authored at pre-main tip
`9540a15`. The issue's counts were re-measured here by direct read of `bindings/catalog.json`
at that revision (per the 2026-12-21 no-local-build directive, `python -m oaif binding-catalog`
was not run locally; the re-measurement command for any future reader is
`python -m oaif binding-catalog`): 120 entries; 73 `EXECUTABLE_SLICE`; 47 `PLANNED_NOT_TESTED`
— identical to the issue's current-state counts. Both target rows are unchanged:

| Row id | Catalog anchor | State | Profile | Regions |
| --- | --- | --- | --- | --- |
| `AUTOSAR-CLASSIC` | `bindings/catalog.json:159` | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | `null` | `['global','Europe']` |
| `AUTOSAR-ADAPTIVE` | `bindings/catalog.json:177` | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | `null` | `['global','Europe']` |

The executable AUTOSAR row that already exists is the SOME/IP wire leg: `AUTOSAR-FO`
(`bindings/catalog.json:195`, `EXECUTABLE_SLICE`, profile `someip_message_u32`). The ARXML
description layer is the planned part in both target rows. Qualification prose carried by the
rows themselves: Classic — "Rights-cleared ARXML import/export; signal/service types, SWC
ports, deployment, timing and E2E"; Adaptive — "Service instances, methods/events/fields,
manifests, lifecycle and actual stack".

## Industry anchor and its limits

Facts below come from the verified industry survey (`inputs/industry-sdv-stack-survey-2026-12-21.md`
of the 2026-12-21 gap study); they are not re-derived here, and the survey's own NON-CLAIMS
items are not asserted anywhere in this record:

- ARXML is the canonical machine-readable interface and configuration description:
  software-component ports, data types, service interfaces, ECU-extract extraction, and a
  system template for constraints and ECU configuration. Relevance HIGH — "the incumbent
  against which a semantic interface framework is measured"; ARXML is verbose, tool-locked,
  XML-schema-heavy, exactly the portability gap an OAIF-style normalized model targets.
- Release rhythm verified twice yearly: **R23-11 → R24-11 → R25-11** (latest published
  2025-11). Any release newer than R25-11 is out of this record's scope and **UNVERIFIED**.
- **Amendment, 2026-12-23 (review finding RC-037).** The bullet above is superseded on the edition
  and sound on the method. `research/reference-provenance-2026-12-21.md:90` quotes the publisher's
  own Classic and Adaptive pages as "Current Release AUTOSAR Classic Release R26-11" and "Current
  Release … AUTOSAR Adaptive Release R26-11", and
  `research/standards-body-alignment-2026-12-21.md` carries the dated reconciliation of the two
  captures taken the same day, including the measurement that the `/standards` portal itself names no
  edition. Nothing else here moves: the edition a slice pins is still an owner input rather than a
  value this record adopts, the checklist below is still entirely uncleared, and the blocker on these
  drafts is the rights position, not the edition number.
- "OME-T" could not be verified as an AUTOSAR artefact (survey finding); this record asserts
  neither its existence nor anything else the survey refused.
- GAP-REPORT §2 ranks the ARXML rows "the highest-value binding targets" with rights routed
  "External (licence) then Agent".

## OAIF semantic model this mapping targets (measured in-repo)

- `schemas/interface.schema.json`: contract identity (`id`, `version`); `types` as scalar
  named types (base `int8`…`rational`, UCUM-shaped `unit`, exact ordered `range` endpoints);
  `members` of kind **property / operation / action / event / stream** (each with access,
  effect, outcomes, availability where the schema allows); a **closed facet key set** —
  `resource`, `timing`, `delivery`, `state`, `trust`, `safety`, `distribution`, `adaptation`,
  `ai`, `agent`, `compute`, `robotics`, `simulation`, `diagnostics` — with
  `additionalProperties: false`, so an unmodelled ARXML concept cannot be smuggled in as a
  facet key; and `extensions` / `required_extensions` for caller-owned clauses.
- Deployment is a separate artifact class (`schemas/architecture-deployment.schema.json`):
  which architecture classes a deployment places components on, substrates and nesting —
  "assumptions only: nothing here admits a runtime, measures a device or grants an
  authorization".
- Executable-slice design: every implemented reference profile carries exactly one read-only
  uint32 property or event (`bindings/README.md:19`); slices are classified WIRE / MODEL /
  NATIVE, and a model projection is not a native toolchain qualification.

## Draft mapping skeleton — AUTOSAR Classic (ports / types / E2E)

Concept names are at the level of public summaries; exact ARXML element names are deferred to
a member-licensed schema read that has NOT happened (see Rights). Status column: DRAFT
throughout; "open" marks a semantic question the owner/admission campaign must settle.

| ARXML concept (public-summary level) | OAIF contract facet (draft) | Notes / open questions |
| --- | --- | --- |
| Software component; component port carrying an application data element | `member` kind `property` (access `read`) for observation semantics; kind `event` where the port carries notify semantics | Producer/consumer side follows the port direction concept; one uint32 per future slice per `bindings/README.md:19` |
| Application data type (integer, float, array, enumeration concept); implementation data type | `types`: scalar base + `unit` + exact `range` | Open: OAIF's closed named-type set has no enumeration member; an enumeration concept is expressible only as a bounded property today — a modeling loss to record, not hide |
| Service interface operation concept (client/server port) | `member` kind `operation`, execution `sync`, response as output | Error concept maps to the operation `errors` map only if errors are type-expressible |
| Calibration / parameter concept | `property` access `readwrite`, effect `logical_write` | DRAFT; write effects are unimplemented in current slices |
| Timing concept (periodic activation, deadline, timing extension concepts) | `timing` facet: `class`, `clock`, `deadline_ns`, `freshness_ns`, `jitter_ns`, `period_ns`, `on_miss` | Facet keys exist; which AUTOSAR timing concept populates which key is an admission decision |
| E2E communication-supreme protection / timing-protection concept | Nearest carrier: `safety` facet (`context`, `assumptions`, `failure_response`, `evidence_ref`) plus `extensions` | **Not directly expressible** at OAIF semantic level; no first-class integrity/protection facet exists — flagged, not faked |
| Mode / operating-mode concept | `state` facet (`stateless`/`stateful` with a `states` list and `initial`) | Open: mode-switch logic and transition semantics have no OAIF counterpart |
| Deployment concepts: ECU-extract output, ECU configuration, system-template placement | Not an interface-contract facet — maps to the architecture-deployment artifact class (components, substrates, nesting; assumptions only) | System-template constraint concepts are open; OAIF's deployment artifact deliberately describes assumptions only |
| Not expressible (Classic) | — | Runnable-entity internals, scheduling and MCAL concepts, bus frame layout (already the CAN/DBC slice domain), memory/stack configuration, mode logic transitions |

## Draft mapping skeleton — AUTOSAR Adaptive (services / fields / methods / manifests)

| ARXML concept (public-summary level) | OAIF contract facet (draft) | Notes / open questions |
| --- | --- | --- |
| Service interface method concept | `member` kind `operation`; request/response concept → execution `sync`; fire-and-forget concept → execution `async` | DRAFT |
| Service interface field concept | Decomposed draft: `property` (read) for the getter concept + `event` member for the notify concept; setter concept → `property` write | Open: OAIF has no single field-member kind; the decomposition is a draft modeling decision requiring admission |
| Service interface event concept | `member` kind `event`; QoS concepts onto `delivery` facet (`reliability`, `ordering`, `queue_depth`, `history`, `overflow`, `deduplication`) | DRAFT |
| Service instance / service discovery concept | `distribution` facet (`scope`, `connectivity`, `discovery`, `partition`) | Runtime discovery is not a contract facet; the facet carries placement assumptions only |
| Execution lifecycle of a service instance | Not expressible as a contract facet; deployment artifact class carries placement assumptions | Open |
| Manifest concept | Not a contract; deployment artifact class | Open: manifest content beyond placement (launch/config concepts) has no OAIF carrier identified |
| SOME/IP binding layer beneath the service description | Already exercised by `AUTOSAR-FO` (`someip_message_u32`, `bindings/catalog.json:195`) | The ARXML row is the description layer above the wire leg; a future mapping must NOT double-count the wire slice |
| Not expressible (Adaptive) | — | ARA runtime and POSIX specifics, network management, OTA update concepts, IPC flavor, machine/cluster topology beyond deployment assumptions |

## Rights prerequisite checklist (external, per row)

Both rows carry the same measured rights position (recorded in the rows' own scope prose at
`bindings/catalog.json:171` and `:189`, from the reference audit of 2026-12-20,
`research/reference-audit-2026-12-20.md:99-101`): the publisher pages returned http 200 and
state that files are released "for the purpose of INFORMATION ONLY", that the material is
copyright-protected, and that commercial exploitation requires a licence, with an AUTOSAR
partnership named as the route. Rights holder: AUTOSAR e.V. The checklist below is the
prerequisite list a future admission campaign must clear; **none of it is cleared**:

1. AUTOSAR membership, partnership or licence tier sufficient to read the ARXML schemas of
   the edition a slice pins (the capture this draft was written from said R25-11; the provenance
   survey of the same date quotes the publisher at R26-11, so the edition is re-read from the
   publisher rather than inherited from either record — corrected 2026-12-23 under RC-037).
   **EXTERNAL PREREQUISITE — not obtained; no request recorded.**
2. A rights determination covering publication of any derived mapping material. Open per the
   rows' own prose: no partnership or licence position was ever requested, so nothing is
   recorded on what it would permit.
3. The governance rights-clearance gate: `rights_clearance: NOT_RECORDED` (rights census G8)
   and the `LICENSING_AUTHORIZATION_REQUIRED` family status. This record changes neither.
4. Toolchain/authoring environment and target (ECU, board or authorised simulation) — each
   row's prose records three separate missing inputs: the licensed specification copy, the
   toolchain, and the target.
5. Licence-text discipline: no licence text is reproduced in this record; the only rights
   statements carried here are the publisher-page notices already recorded verbatim in the
   catalog rows themselves.

## Slice-plan research note (draft)

- Shape a future slice would take: a **MODEL** slice (like `vss_sensor_u32`, `dbc_signal_u32`,
  `a2l_description_u32`) carrying exactly one uint32 through a repository-authored ARXML-shaped
  document, with the plan/assess refusal pattern of the existing model profiles. No WIRE claim:
  ARXML is a description format, not a transport.
- **Structural blocker**: unlike the A2L, ODX and LIN/LDF slices — whose document grammars are
  publicly readable — authoring even a synthetic valid ARXML document requires the
  member-encumbered XML schema. Step 1 of the ARXML slice plan is therefore the licence
  prerequisite above. There is **no licence-free path** to an ARXML slice with the in-tree
  tooling; this is the load-bearing finding of this record.
- A description-layer mapping without a parser (concept-level contract projection, à la the
  Franca slice's parse-only scope) would also require reading the licensed schema. Either way,
  the external prerequisite gates the row.
- No ARXML parser or import surface exists in-tree beyond the SOME/IP wire slice (issue
  non-goal; measured here as: no ARXML-named module or profile exists in the catalog's
  executable rows). Nothing else about parsers is claimed either way.

## If the owner later admits this design

Per issue #345's DoD: relevant OAIF tests green on the pre-main PR CI; a catalog status change
is an owner act; the frozen byte surface means a freeze-manifest republish as the LAST commit
of that tranche. This record deliberately performs none of those acts.

## DoD status (issue #345)

| DoD limb | Status | Evidence |
| --- | --- | --- |
| Draft mapping skeletons for Classic (ports/types/E2E) and Adaptive (services/fields/methods/manifests) filed as research records | delivered | This record, `research/arxml-binding-drafts-2026-12-21.md` |
| Rights prerequisite (AUTOSAR licence tier) recorded per row; no licence text reproduced | delivered | Rights checklist above; rows' own scope prose cited by line, not reproduced beyond it |
| DELEGATED_AGENT provenance token used; drafts marked DRAFT, not admitted | delivered | Token in header and commit trailers; DRAFT labels throughout |
| Catalog later edited by owner → tests green + freeze republish LAST | not-done by design | Owner-gated; this tranche edits no catalog file |
| No conformance/qualification claim in drafts | delivered | Non-claims section below; no claim appears anywhere in this record |

## Non-claims

No ARXML parser, importer or export surface is claimed (none exists in-tree beyond slices).
No runtime, IDL-replacement or middleware claim — OAIF is Specify·Validate·Bind·Freeze·Evolve.
No AUTOSAR conformance, qualification, certification or acceptance claim. No licence is
accepted, requested or implied. No hardware/HIL obligation is simulated as a pass; every
target-dependent statement above is flagged as requiring real hardware or an authorised
simulation environment. No reviewer/approver/signer identities are recorded. AUTOSAR and
ARXML remain the marks and specification rights of AUTOSAR e.V.; this record references them
bibliographically only.