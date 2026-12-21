# Eclipse platform-row tracking and mapping drafts — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **draft tracking record**, authored 2026-12-21 in branch `gap/issue-346-368-ecosystem-tracking`
at `6724cbacfdce9e04fba6f257abe58d9b85117a29` (origin/pre-main). Filed as OAIF issue #346
("Track and map Eclipse platform rows: S-CORE 1.0, uProtocol, Automotive API Framework, AGL").
All four catalog rows below are `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` at that revision.
This record changes no catalog state, admits no row, and claims no qualification, conformance,
adoption, runtime integration or deployment. Every mapping note in this file is a **draft**
pending owner admission; none of them is an admission, a mapping decision or a normative act.

## Industry anchor and its limits

The industry facts below come from the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study, which recorded
its own primary-source verification). They are not re-derived here, and the survey's NON-CLAIMS
list items are not asserted anywhere in this record. Anything beyond the survey would be marked
UNVERIFIED; nothing beyond the survey is asserted at all.

Survey-sourced anchors used by this record:

- The Eclipse SDV portfolio consolidated 2024–2026 around **Eclipse S-CORE** (Safe Open Vehicle
  Core): a VDA-initiated MoU in June 2025 by 11 automakers; S-CORE 0.5 alpha/beta in 2025
  (Baselibs, deterministic IPC, orchestration, persistency; ASPICE/ISO 26262/ISO 21434-aligned
  processes); **S-CORE 1.0 released 2026**, with Community Days in Munich and Seoul.
- Current Eclipse SDV WG projects per the survey: S-CORE, **Eclipse OpenSOVD** (open
  implementation of SOVD service-oriented vehicle diagnostics, ISO 17978; launched 2025 with
  Mercedes-Benz Tech Innovation contributors), **Eclipse Kuksa** (vehicle data orchestration),
  **Eclipse Zenoh** (pub/sub 1.9.0 "Longwang", tagged automotive), **Eclipse iceoryx**
  (zero-copy shared-memory IPC), **Eclipse Ankaios** (Kubernetes-inspired vehicle workload
  orchestrator), **Pullpiri** (in-vehicle orchestration), **Open Vehicle API**, **Automotive API
  Framework**, **CANought** (automotive extensions on Eclipse Kanto), **Leda** (vehicle Linux
  distribution), **openDuT**, **Muto** (ROS), **SDV-LVL** (SDV capability taxonomy, incubating),
  SDV Landscape, LMOS (AI), AutoSD integration. Kanto survives under Eclipse IoT with CANought as
  the automotive extension.
- "Eclipse SDS" is **not** on the survey's current project list and its survival is UNVERIFIED;
  this record asserts neither its survival nor its absence.
- Vehicle-OS layer per the survey: verified real are Linux-based in-vehicle distributions
  (**Eclipse Leda**) and **AutoSD** (CentOS automotive SIG) used by Eclipse Automotive
  Integration.
- Issue #346's filed background states that uProtocol and the Automotive API Framework are
  current WG projects. The survey's own project list names the Automotive API Framework and
  Open Vehicle API but carries no separate uProtocol entry; the uProtocol statements below
  therefore rest on the catalog row and the filed issue, not on the survey.

## Measured catalog state at `6724cbac`

`bindings/catalog.json` carries 120 entries; the `automotive_model` family carries 27 rows,
25 `PLANNED_NOT_TESTED` and 2 `EXECUTABLE_SLICE`. Case-insensitive substring probes over the
serialized catalog (positive control: the same probe form finds `zenoh` and the token `kuksa`;
the synthetic token `zzznotatechnology` returns zero hits, so the probe is not vacuous):

| Row id | Catalog anchor | State | Evidence basis |
| --- | --- | --- | --- |
| `SCORE` | `bindings/catalog.json:298` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `UPROTOCOL` | `bindings/catalog.json:281` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `ECLIPSE-AAF` | `bindings/catalog.json:316` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `AGL` | `bindings/catalog.json:370` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |

Absent from the catalog entirely (zero hits; positive controls above): `ankaios`, `iceoryx`,
`leda`, `sdv-lvl`, `pullpiri`, `opensovd`. `kuksa` appears only inside the `VISS` row's
measured-ground prose (a `kuksa-viss-client` version-pin conflict note at
`bindings/catalog.json:247`), not as a row of its own.

## Per-row tracking

### SCORE — Eclipse S-CORE

- Catalog anchor: `bindings/catalog.json:298` — name "Eclipse S-CORE", layer `automotive_model`,
  regions `['global','Europe']`, reference `https://eclipse.dev/score/`. Row prose records the
  wave-4 probe grounds: no bindable python artifact for the S-CORE stack in this environment
  (`eclipse-score`, `score-clang` not found; the live `score` name is a single 0.0.1a0 release
  whose declared licence field reads "not open source"; `score-cli` wraps an external SCORE
  installation; the SOME/IP transport names returned not-found).
- Crosswalk anchor: `specification/references.md:19` — "Eclipse S-CORE … Modular candidate
  integration ecosystem", edition `NOT_VERIFIED`.
- Current industry state (survey): S-CORE 1.0 released 2026 on the strength of the June 2025
  11-automaker VDA MoU; 0.5 line in 2025 carried Baselibs, deterministic IPC, orchestration and
  persistency, with ASPICE/ISO 26262/ISO 21434-aligned processes. The survey ranks S-CORE-adjacent
  consolidation as the strongest current adoption magnet in the vehicle SOA layer.
- Tracking note: the row's probe grounds predate the survey's 2026 consolidation facts; a future
  owner admission would need fresh measured grounds (the row prose is the catalog's own record,
  and this record does not revise it).

### UPROTOCOL — Eclipse uProtocol

- Catalog anchor: `bindings/catalog.json:281` — name "Eclipse uProtocol", layer
  `automotive_model`, regions `['global']`, reference `https://uprotocol.org/`. Row prose records
  seven not-found PyPI names among ten probed and three live lookalikes that are not the
  transport model; no stable uProtocol transport, message or attribute contract was exercised
  in-process and none is claimed.
- Crosswalk anchor: `specification/references.md:20` — "Eclipse uProtocol … Transport-independent
  communication", edition `NOT_VERIFIED`.
- Current industry state: named as a current WG project in issue #346's filed background; the
  survey carries no separate uProtocol entry (see Industry anchor above).
- Tracking note: issue #346's current-state section records the row prose as "Addressing, message
  attributes, transport and RPC/event interoperability" — the scope vocabulary a mapping draft
  would have to cover.

### ECLIPSE-AAF — Eclipse Automotive API Framework

- Catalog anchor: `bindings/catalog.json:316` — name "Eclipse Automotive API Framework", layer
  `automotive_model`, regions `['global','Europe']`, reference
  `https://projects.eclipse.org/projects/automotive.autoapiframework`. Row prose records the
  probe grounds (`eclipse-aaf`, `autoapiframework`, `commonapi-python` not found) and notes that
  the Franca IDL grammar is already exercised by the landed `franca_idl_u32` row, so an AAF row
  would double-count that grammar under the name of the larger framework.
- Crosswalk anchor: `specification/references.md:18` — "Eclipse Automotive API Framework … Lean
  application model and generation workflow", edition `NOT_VERIFIED`.
- Current industry state (survey): Automotive API Framework is a current Eclipse SDV WG project.
- Tracking note: issue #346's current-state section records the row prose as "Model/type
  import/export and generated API checks".

### AGL — Automotive Grade Linux interfaces

- Catalog anchor: `bindings/catalog.json:370` — name "Automotive Grade Linux interfaces", layer
  `automotive_model`, regions `['global','Japan']`, reference `https://www.automotivelinux.org/`.
  Row prose records the probe grounds (`agl`, `pyagl`, `homescreen`, `wayland-ivi`, `layerindex`
  not found; the two live names are unrelated) and that the platform is a Yocto/layer build whose
  APIs are C libraries and JSON manifest files. It also records the rights posture: no
  determination recorded — only the site was fetched (http 200) and no documentation-licence or
  participation page was read in that environment.
- Current industry state (survey): AGL is the Linux-based in-vehicle OS line; the survey verifies
  Eclipse Leda and AutoSD (CentOS automotive SIG) as the distribution layer.
- Tracking note: the row prose already names "rights-cleared APIs" as a prerequisite for the row's
  scope; no rights determination exists in-tree, so no mapping draft is proposed for AGL beyond
  the prerequisite note below.

## Mapping drafts (DRAFT — proposals only, pending owner admission)

Each draft states what an OAIF↔project mapping *would* cover, grounded in OAIF constructs that
exist in this tree at `6724cbac`: the five interaction kinds and contract-scoped facets of
`specification/core.md` §4, the type system of §3, the conformance-separation rules of §5, the
19-entry profile vocabulary of `schemas/profiles.json`
(`embedded`, `realtime`, `safety`, `secure`, `stateful`, `stateless`, `asynchronous`,
`streaming`, `distributed`, `adaptive`, `ai`, `agent`, `robotics`, `hpc`, `accelerated`, `iot`,
`cloud`, `simulation`, `diagnostics`) and the profile groups measured from `oaif.catalog`
(`PROFILE_GROUPS`: WIRE 15, MODEL 8, NATIVE 50). None of these drafts admits a binding, selects
a profile for a contract, or claims any project's semantics.

### S-CORE → OAIF (draft)

- S-CORE's service/API surface would map to OAIF interface members: the five core kinds
  (`property`, `operation`, `action`, `event`, `stream`, `specification/core.md` §4) as the
  candidate vocabulary for describing S-CORE-facing services, with S-CORE's deterministic-IPC and
  realtime angle expressed through contract-scoped `facets` (timing class, `deadline_ns`,
  delivery reliability, payload bound) rather than per-member overrides.
- S-CORE's process alignment (ASPICE / ISO 26262 / ISO 21434, per the survey) would be a mapping
  question at the level of "which OAIF evidence classes and conformance-separation rules
  (`specification/core.md` §5) correspond to which process work products" — explicitly not a
  claim that OAIF is aligned with any of those processes.
- Candidate profile declarations for an S-CORE-facing contract would start from `embedded`,
  `realtime`, `safety` and `distributed` (`schemas/profiles.json`); profile selection is an
  owner act, and this draft selects nothing.
- Open questions for admission: which S-CORE artefacts are stable enough to pin (edition, URI,
  SHA-256, per the `external`-type rules of `specification/core.md` §3); whether any S-CORE
  interface grammar can be carried as an OAIF `external` type or would need an admitted binding;
  and what measured grounds a future campaign would need to replace the row's wave-4 probe prose.

### uProtocol → OAIF (draft)

- uProtocol addressing and message attributes would map to OAIF member identity and scope rules
  (`specification/core.md` §4: member identifiers scoped to the interface and stable in its
  lifetime): a draft mapping would define how uProtocol addressing corresponds to interface and
  member identifiers, and how message attributes correspond to OAIF member fields, availability
  and facets.
- RPC/event interoperability would map to the `operation`, `event` and `stream` kinds, with
  reliable/best-effort and ordering expressed through delivery facets; `specification/core.md` §4
  assigns wire codes, retries, correlation, cancellation races, deadline handling and result
  retrieval to the binding, which is where uProtocol transport semantics would belong.
- Transport independence would map to OAIF's binding layer (the WIRE profile group, 15 profiles
  per `oaif.catalog.PROFILE_GROUPS`); the draft would keep transport-specific semantics inside
  bindings and the semantic surface inside the contract, per the conformance separation of §5.
- Value semantics: uProtocol message payloads would map to OAIF bounded named types
  (`specification/core.md` §3), with no coercion and exact requiredness/nullable distinction.
- Caveat carried from the catalog row: no stable uProtocol transport, message or attribute
  contract was exercised in-process at `6724cbac`; the draft covers the mapping shape only.

### AAF → OAIF (draft, short form)

- The row's scope vocabulary ("Model/type import/export and generated API checks") would map to
  the MODEL profile group (8 profiles) for the model/type side, and to OAIF's conformance
  vectors and review-value checking for the generated-API-check side.
- The row prose already records that the Franca IDL grammar is exercised by the landed
  `franca_idl_u32` row; a mapping draft would have to avoid double-counting that grammar under
  the AAF name.

### AGL → OAIF (prerequisite note only)

- The row prose names "rights-cleared APIs" as a prerequisite and records that no rights
  determination exists in-tree. No mapping draft is proposed: the prerequisite is recorded here
  so the gap is visible, and the rights question is an owner act.

## SDV-LVL profile-comparandum note (draft)

SDV-LVL is an SDV capability taxonomy, incubating (survey), and is absent from the catalog
(zero hits; positive controls above). Issue #346 records it as "a direct comparandum for OAIF's
profile system". Draft comparison axes:

- **Level of description.** SDV-LVL classifies capabilities; OAIF profiles are declarations a
  contract carries, and per `specification/core.md` §5 they only add obligations on top of the
  structural schema, the specification and the contract's own facets.
- **Surface size.** OAIF's profile vocabulary is 19 entries in `schemas/profiles.json` plus the
  WIRE/MODEL/NATIVE binding groups (15/8/50 per `oaif.catalog.PROFILE_GROUPS`); SDV-LVL's
  taxonomy shape is outside this tree and is not characterized here.
- **Governance.** SDV-LVL is incubating; OAIF profiles are schema-pinned in a frozen artifact set.
- **Admission semantics.** An OAIF profile declaration binds a contract through the §5 rule
  order; a taxonomy class does not. Any comparison of coverage would be a future owner-authored
  exercise, not a claim made here.

## Watch-list: absent Eclipse SDV portfolio projects

Zero catalog hits (measured above, positive controls in the same block): `ankaios`
(Kubernetes-inspired vehicle workload orchestrator), `iceoryx` (zero-copy shared-memory IPC),
`leda` (vehicle Linux distribution), `pullpiri` (in-vehicle orchestration), `sdv-lvl` (capability
taxonomy, incubating). `kuksa` (vehicle data orchestration) has no row of its own and appears
only inside the `VISS` row's measured-ground prose. None of these is proposed for admission here;
the watch-list exists so the absence is a recorded measurement and not an oversight.

## What this record does NOT claim

- No runtime integration, deployment or orchestration claim: OAIF is not a runtime or
  orchestrator, and nothing here suggests otherwise.
- No S-CORE, Ankaios, Kuksa, iceoryx, Leda, Pullpiri or SDV-LVL adoption, endorsement or
  alignment claim; no membership or affiliation with any body.
- No conformance, qualification, approval or release-readiness claim for any row, project or
  mapping draft.
- No licence determination for any project; the catalog rows carry their own measured rights
  posture and this record does not revise it.
- No catalog status change: every row above stays `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`,
  and any future change is a freeze-manifest event owned by the catalog owner.
- No reviewer, approver or signer identity is named or implied anywhere in this record.