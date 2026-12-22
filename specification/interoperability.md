# Interoperability, evolution and integration

## Contracts, capabilities and deployment

The contract declares meaning. A binding declares exactly how a target technology represents that meaning and how observable behavior is preserved. A provider offer identifies the exact contract digest/version, binding, supported optional capability subset, operating bounds, identity, qualification evidence and validity interval. A consumer requirement identifies the expected contract, compatible mappings, mandatory capabilities, security policy and target-specific performance/availability needs. These are engineering inputs, not automatically trusted advertisements. The candidate defines binding review records, not a discovery wire protocol or automatic runtime deployment tool.

A deployment chooses a verified provider/binding and records that choice, source digest, configuration, policy and observed evidence. Static deployments may resolve entirely at build time. For discovery, a separately authorized implementation uses policy-constrained matching; it refuses unavailable or incompatible mandatory capabilities. A dynamic configuration is a new bounded decision inside the approved envelope, not a modification of the immutable interface. Handle state ownership, interruptions, stale data and rollback before switching providers.

### Review pipeline view

The path from an authored contract to a recorded verdict, drawn from what `oaif/contract.py` and `oaif/interop.py` actually do. Every stage refuses rather than degrades: a refusal produces no verdict, and no stage downstream re-admits a document an earlier stage refused.

```mermaid
flowchart TD
    A["authored contract — controlled YAML or JSON (load, parse_yaml)"] --> B["bounded-input and depth guards (check_tree, scan_json_depth)"]
    B -->|refusal| X["InvalidContract — the document is refused; no verdict is recorded"]
    B --> C["structural validation against the published schema (structural)"]
    C -->|refusal| X
    C --> D["semantic validation — identity, type references, exact bounds, units, profile registry, facet rules (validate)"]
    D -->|refusal| X
    D --> E["canonical bytes — sorted-key compact UTF-8 JSON (canonical)"]
    E --> F["SHA-256 of the canonical bytes (digest)"]
    F --> G["contract pin — id, version, sha256"]
    G --> H["binding review record pins the pin (binding.schema.json)"]
    G --> I["provider offer / consumer requirement pin the pin (provider-offer.schema.json, consumer-requirement.schema.json)"]
    H --> J["validate_binding verdict: REQUIRED_MAPPING_BLOCKED or REVIEW_REQUIRED — a pin mismatch or an incoherent record is refused instead"]
    I --> K["match_offers verdict: per candidate MATCHED or REFUSED; result MATCH_REVIEW_REQUIRED or NO_OFFER_MATCHED"]
```

The digest binds bytes, not identity: a re-derivation that agrees proves the bytes and the digest match, and proves nothing about the contract's fitness, the binding's behavior or the honesty of whoever produced the artifact (`specification/assurance.md`).

## Binding review record

`schemas/binding.schema.json` defines a review artifact. Its contract reference includes ID, version and exact normalized SHA-256. Every source member has one mapping entry including a target identifier (a reference to one or more endpoints/fields in the pinned binding design, not necessarily a simple name), status (exact, conditional, lossy, unsupported), assumptions and evidence references. A mapping with no target is unsupported. Exact and conditional classifications are proposals until independently tested; conditional mappings identify assumptions; lossy mappings enumerate lost semantics. Implementation admission MUST reject unsupported or lossy required semantics; an optional feature can be omitted only if the approved contract explicitly permits it. The draft checker verifies correspondence, digest, member coverage and classification fields, not wire equivalence. It reports `REQUIRED_MAPPING_BLOCKED` when a required member is unsupported or lossy, and otherwise `REVIEW_REQUIRED`; degraded optional members are listed explicitly and not eligible for execution as conforming members. The record's validity is distinct from mapping eligibility; the binding command exits successfully for a structurally valid negative review record. Consumers MUST read the disposition, never infer connection permission from an exit code or presence of evidence references.

A real binding specification defines representation for primitive values, overflow and rounding, optional vs nullable, type identifiers, enum/union evolution, bounded lengths, endianness, layout/alignment/ABI when applicable, timestamp domain, reference frame, status and error codes, correlation, sequence, delivery/QoS, deadlines, cancellation, recovery, identity and authorization, supported versions and limitations. Native buffers specify lifetime, ownership, synchronization, alignment, memory domain, accessibility, transfer and explicit fallback; a shared pointer is never a universal wire address. Timing and actual resource limits are verified on the implementation, not derived solely from the mapping.

## Technology targets (see global evaluation register and limited executable slices)

| Domain | Existing approach | OAIF role |
| --- | --- | --- |
| Automotive services | AUTOSAR Classic/Adaptive ARXML, SOME/IP, Franca, CommonAPI, COVESA IFEX/uServices, Eclipse uProtocol, Eclipse S-CORE | Import/export and binding research |
| Vehicle data | COVESA VSS/VISS, Android Automotive VHAL, Android AIDL | Semantic vocabulary and mapping |
| Embedded networks | CAN/CAN FD/CAN XL, LIN, FlexRay, DBC, LDF, FIBEX | Explicit encoding/network mapping |
| Real-time distributed | OMG IDL, DDS/XTypes/RTPS, Zenoh, TSN | QoS, data and transport bindings |
| Diagnostics | ASAM ODX/OTX/SOVD, UDS/DoIP, XCP/A2L/MDF | Existing domain contracts and data exchange |
| Cloud/IoT | OpenAPI, AsyncAPI, MQTT, CoAP, CloudEvents, W3C WoT | Remote/event discovery and payload mappings |
| Industrial and robotics | ROS 2, OPC UA companion models, ASAM OSI | Action, stream, frame, sensor semantics |
| Data/AI | ONNX, DLPack, Apache Arrow | Artifact/tensor/buffer and data mappings |
| Acceleration | SYCL, OpenCL, NVIDIA CUDA, AMD ROCm | Compute/device bindings, no mandatory backend |
| Components | C ABI, POSIX where applicable, Rust, WIT/WASI | Native or portable component bindings |
| Simulation | FMI, SSP, ASAM OpenSCENARIO/OpenDRIVE | Virtual time, replay, model interfaces |
| Requirements | OMG ReqIF | Trace and requirement exchange |
| AI tools | MCP | Explicitly authorized read-only/approved operation projection, not a trust boundary |
| Other vehicle domains | ISO 15118/OCPP, SAE J1939/FMS, V2X standards, regional OEM profiles | Domain-specific evaluation |

The [global binding program](../bindings/README.md) defines the executable slices, scope and qualification gate. The core binding review records remain distinct from versioned single-member wire plans. A tested slice does not establish full native-stack compatibility.

Imported specifications are untrusted content until checked; no automatic execution of embedded code or supplied generators. Referencing external standards does not grant reproduction rights or compliance. Pin exact external standards/versions and licenses during actual binding admission; use clean-room independent mappings when permitted. Do not copy restricted OEM contracts into the public catalog.

## Evolution

Contract ID and member/type identifiers remain stable within a compatible version lineage. A new major version may introduce incompatible change; minor/patch numbers do not by themselves prove compatibility. Changes in type or field meaning, unit, bounds, optionality, ordering, outcome semantics, timing, access, permission, state, resource or ABI are separately assessed in both directions. Existing deployed contracts are immutable; publish a new version, document change and accept or reject a specific provider/consumer pair. No automatic conversion of unknown enum values or null/absent/default. Do not reuse removed IDs/codes.

The candidate compare command only reports identical contract or identical model excluding root version and description as equivalent declaration; all other changes are NOT_PROVEN, including metadata/order changes that could be benign. It reports identity mismatch for distinct IDs. A structural similarity is not behavioral equivalence, ABI compatibility or release qualification. Future compatibility automation must prove directional substitution under declared assumptions, including mapping loss and resource bounds; a conservative false negative is preferable to a false positive.

## Supplier acceptance

Exchange canonical contract, applicable bindings, dependency/rights information, source digest, test plan/results and release status. A supplier's test pass is specific to its target/configuration. OEM evaluates acceptance criteria and independently reruns applicable tests. Change and withdrawal propagate through controlled versioning and evidence, not silently replacing an artifact at its previous address.

## Heterogeneous composition review

Keep contracts focused on independently verifiable guarantees. Compose an embedded hard real-time contract, a stateless cloud contract, a stateful service and a device-specific accelerator contract without intersecting their unrelated profile requirements. A graph is a review-only manifest, not an additional interface language. Its `contracts` map pins exact validated contract IDs, versions, and canonical SHA-256 by local aliases; `components` declares each component's provided and required contracts; `connections` names the provider, consumer and contract alias. Connection endpoints MUST explicitly provide and require the same exact contract, not just similar names. Same ID/version with different content is rejected, and unknown roles and unreferenced pins are rejected. All requirements must have at least one potential provider; multiple providers do not prove redundancy or authorize failover. Each component may keep distinct internal state, resources and policies; contract roles neither imply an authorization grant nor a deployment decision. Optional members do not make a whole required contract optional.

`oaif composition` verifies an exact offline set of supplied contract documents against the graph, never fetches a URI or runs a connector. Missing required connections report `REQUIRED_CONNECTION_BLOCKED`; ambiguous routing, instance cardinality, cycle feasibility, multi-provider selection, interface equivalence across IDs, latency budgets, resources, state interactions and end-to-end safety remain engineering evidence obligations. The topology can contain cycles: actual scheduling/deadlock analysis is separate. The check is not a bundle deployment or proof of interoperability. Use separately qualified mappings for distinct source and target contracts.

Read the [existing/future coverage review](future-interoperability.md) for a crosswalk and admission process.

## Provider offer matching review and its closed vocabulary

### Profile and facet view

Every profile the registry declares, and the facets it requires, derived from `schemas/profiles.json` — the registry the checker reads rather than restates, and the source `oaif/interop.py` derives its trust-bearing set from by facet, never by profile name.

```mermaid
flowchart LR
    f_adaptation[adaptation] --> p_adaptive[adaptive]
    f_agent[agent] --> p_agent[agent]
    f_ai[ai] --> p_ai[ai]
    f_compute[compute] --> p_accelerated[accelerated]
    f_compute --> p_hpc[hpc]
    f_delivery[delivery] --> p_asynchronous[asynchronous]
    f_delivery --> p_cloud[cloud]
    f_delivery --> p_distributed[distributed]
    f_delivery --> p_iot[iot]
    f_delivery --> p_streaming[streaming]
    f_diagnostics[diagnostics] --> p_diagnostics[diagnostics]
    f_distribution[distribution] --> p_adaptive
    f_distribution --> p_cloud
    f_distribution --> p_distributed
    f_distribution --> p_iot
    f_resource[resource] --> p_accelerated
    f_resource --> p_ai
    f_resource --> p_embedded[embedded]
    f_resource --> p_hpc
    f_resource --> p_iot
    f_resource --> p_realtime[realtime]
    f_robotics[robotics] --> p_robotics[robotics]
    f_safety[safety] --> p_safety[safety]
    f_simulation[simulation] --> p_simulation[simulation]
    f_state[state] --> p_stateful[stateful]
    f_state --> p_stateless[stateless]
    f_timing[timing] --> p_realtime
    f_timing --> p_robotics
    f_timing --> p_safety
    f_timing --> p_simulation
    f_trust[trust] --> p_adaptive
    f_trust --> p_agent
    f_trust --> p_cloud
    f_trust --> p_distributed
    f_trust --> p_safety
    f_trust --> p_secure[secure]
    classDef trustBearing stroke:#b91c1c,stroke-width:2px
    class p_adaptive,p_agent,p_cloud,p_distributed,p_safety,p_secure trustBearing
```

Three facts the edges do not carry, all read from the same registry: `realtime` and `safety` are the only profiles flagged `critical_path`; `stateful` and `stateless` each declare `conflicts_with` the other; and `streaming` additionally requires a `stream` member. The profiles outlined above are the trust-bearing set — a contract or requirement declaring any of them turns the offer's qualification evidence into a mandatory matching condition in the flow below.

`oaif.interop.match_offers` is the offline review half of the discovery sentence above. The caller
supplies the requirement, the candidate offers, the pinned contract, the binding review records and
the evaluation instant; the checker reads no clock, resolves no URI, registers nothing and selects
nothing. Every value it emits is an engineering disposition, never connection permission, an
authorization or a qualification result. The vocabulary below is closed: a value outside it is not a
matching result this candidate can produce.

### Security and qualification policy

A consumer requirement's `security` block is a policy that constrains which offers may be reported
as matched, not only an input coherence-checked against the contract. A declared profile is
*trust-bearing* when `schemas/profiles.json` gives it the `trust` required facet, and the checker
derives that set from the registry instead of restating it. The set that imposes the condition is the
union of the profiles declared by the pinned contract and the profiles declared by the requirement, so
a requirement cannot defeat its own contract's trust posture by staying silent about profiles the
contract already selects. When that union holds at least one trust-bearing profile, the offer's
`qualification` evidence becomes a mandatory matching condition, and only a positive
`security.trust_posture` of `WAIVED` suspends it:

- `qualification.state` = `NOT_RECORDED`: the candidate is `REFUSED` for reason
  `QUALIFICATION_UNRECORDED`, and `detail` names the trust-bearing profiles that imposed the
  condition. `REFUSED` is the deliberate choice over `MATCH_REVIEW_REQUIRED`: such an offer carries
  no report digest and no reference, so there is nothing for a reviewer to resolve, and a
  review-pending disposition would advertise a promotion path the record does not have.
- `qualification.state` = `REFERENCED`: the candidate may be `MATCHED`, because identifiers exist for
  a separately authorized review to resolve. A match is still not evidence: the checker resolves
  nothing, reports `qualification_evidence` as `NOT_VERIFIED`, and returns the result status
  `MATCH_REVIEW_REQUIRED` for any match. Nothing here claims the referenced report was reviewed.
- The derived set names no trust-bearing profile, or the requirement positively declares
  `security.trust_posture` = `WAIVED`: no qualification condition is imposed, so a
  `NOT_RECORDED` offer can still be `MATCHED`. Omitting `security` is not that opt-out; only the
  stated value waives, so a silent requirement stays under its contract's posture. A waiver is the
  consumer's declared posture rather than a silent exemption, and the result records
  `trust_policy_posture` and `trust_policy_declared` so the disposition is attributable to a
  decision instead of to an absence. The residual this leaves open is that the exemption is
  unreviewed: a `WAIVED` requirement matched against a `NOT_RECORDED` offer is a recorded consumer
  choice, not evidence about the offer.

Checks run in one fixed order and a contract identity mismatch short-circuits the remaining checks
for that candidate: `CONTRACT_*` then `VALIDITY_*`, `IDENTITY_MISMATCH`, `QUALIFICATION_UNRECORDED`,
`BINDING_UNVERIFIED`, `MAPPING_BLOCKED`, `MAPPING_INCOMPATIBLE`, `CAPABILITY_UNSUPPORTED`,
`OPERATING_BOUNDS_EXCEEDED`, `BOUND_UNIT_MISMATCH`.

The same order drawn as the decision flow `oaif/interop.py` implements. Two details the prose above
implies but a reader can miss: only the contract-pin check short-circuits — every later check runs
and its reason accumulates, so one candidate can carry several reasons — and a binding record that
is structurally present but semantically refused counts as `BINDING_UNVERIFIED` for that candidate
alone, never as a refusal of the whole report.

```mermaid
flowchart TD
    S["match_offers — requirement, offers, contract, bindings, as_of"] --> G["whole-report gates: tree-depth guards, consumer-requirement schema, requirement pin equals the pinned contract, capability, effect, profile and bounds coherence"]
    G -->|any gate refuses| X["InvalidContract — the whole report is refused; no candidate disposition is produced"]
    G -->|passes| O["per offer, sorted by id, version, digest: structural check, one record per id and version, binding pool keyed by id, version, digest"]
    O --> C{"offer.contract pin equals the pinned contract on id, version and sha256?"}
    C -->|no| RC["REFUSED with CONTRACT_ID_MISMATCH, CONTRACT_VERSION_MISMATCH or CONTRACT_DIGEST_MISMATCH — remaining checks skipped for this candidate"]
    C -->|yes| V{"is as_of within the offer validity interval, valid_from to valid_to?"}
    V -->|before valid_from| VP["accumulate VALIDITY_PENDING"]
    V -->|after valid_to| VE["accumulate VALIDITY_EXPIRED"]
    V -->|inside| I
    VP --> I{"requirement.providers non-empty, and offer provider listed?"}
    VE --> I
    I -->|policy set but provider absent| IM["accumulate IDENTITY_MISMATCH, detail names the offered provider"]
    I -->|listed, or no policy| Q{"trust-bearing profiles in contract-union-requirement set (posture DERIVED), and offer.qualification.state not REFERENCED?"}
    IM --> Q
    Q -->|condition imposed and unmet| QU["accumulate QUALIFICATION_UNRECORDED, detail names the imposing profiles"]
    Q -->|no condition, or evidence REFERENCED| B{"binding pool holds the offered binding pin, and validate_binding accepts the record?"}
    QU --> B
    B -->|absent or refused| BU["accumulate BINDING_UNVERIFIED"]
    B -->|accepted| MB{"disposition REQUIRED_MAPPING_BLOCKED?"}
    MB -->|yes| MBL["accumulate MAPPING_BLOCKED, detail names the unsupported or lossy required members"]
    MB -->|no| MI{"every relied member classified within requirement.mappings?"}
    MBL --> MI
    MI -->|no| MIN["accumulate MAPPING_INCOMPATIBLE, detail names the members"]
    MI -->|yes| CAP
    BU --> CAP{"mandatory capabilities advertised, and no advertised capability classified unsupported or lossy in the accepted binding record?"}
    MIN --> CAP
    CAP -->|unmet names exist| CAPR["accumulate CAPABILITY_UNSUPPORTED, detail names them"]
    CAP -->|all met| BO
    CAPR --> BO{"per requested bound key, in sorted order: key offered, unit identical, and interval satisfying the declared relation — covers, within or equal?"}
    BO -->|key missing or direction unmet| BOR["accumulate OPERATING_BOUNDS_EXCEEDED, detail names the keys"]
    BO -->|unit differs| BOM["accumulate BOUND_UNIT_MISMATCH, detail names the keys"]
    BOR --> D{"no accumulated reasons?"}
    BOM --> D
    BO -->|all met| D
    D -->|yes| M["candidate disposition MATCHED — never connection permission, never proof of redundancy or failover readiness"]
    D -->|no| R["candidate disposition REFUSED with every accumulated reason"]
    M --> ST{"any candidate MATCHED?"}
    R --> ST
    ST -->|yes| SR["result status MATCH_REVIEW_REQUIRED — evidence resolution, runtime conformance and deployment eligibility remain open"]
    ST -->|no| SN["result status NO_OFFER_MATCHED — proves nothing about offers that were not supplied"]
```

The result always reports `qualification_evidence` `NOT_VERIFIED`, `selection` `NOT_PERFORMED`,
`runtime_conformance` `NOT_ASSESSED` and `deployment_eligibility` `NOT_ASSESSED`, whatever the
candidates did: the checker resolves nothing and selects nothing.

### Declared matching vocabularies

Two record fields carry a closed vocabulary each, so a bound and a trust posture state their meaning
instead of leaving it to a reader's assumption about which interval is the need. A value outside the
set is a refusal of the record, not a matching result.

| Field | Declared on | Values | Default and meaning |
| --- | --- | --- | --- |
| `bounds.<key>.relation` | consumer requirement only | `covers`, `within`, `equal` | `covers`: the offer's interval must contain the requested interval, so the consumer states a need it may exceed. `within`: the offer's interval must sit inside the requested one, for a bound that is an envelope rather than a floor. `equal`: identical endpoints |
| `security.trust_posture` | consumer requirement only | `DERIVED`, `WAIVED` | `DERIVED`: the qualification condition follows the contract-union set above. `WAIVED`: the consumer positively records that it is suspending that condition, and the waiver appears in the result |

A provider offer declares no direction: `offer.bounds` states only the interval the provider has, and
the schema refuses a `relation` key there. This keeps the asymmetry normative — a provider cannot
relabel what it offers as what the consumer needed.

`tests/test_interop_matching_semantics.py` asserts that these two sets are one set across this
document, the constants in `oaif/interop.py` and the `$defs` enums of both record schemas.

### Result statuses and candidate dispositions

| State | Where it appears | Meaning and limit |
| --- | --- | --- |
| `MATCHED` | candidate `disposition` | This offer met every declared condition at the supplied instant; never connection permission, never proof of redundancy or failover readiness |
| `REFUSED` | candidate `disposition` | A mandatory condition is unmet; every reason in `reasons` is a refusal and the candidate is absent from `matched` |
| `MATCH_REVIEW_REQUIRED` | result `status` | At least one candidate matched and the review obligations (evidence resolution, runtime conformance, deployment eligibility) remain open |
| `NO_OFFER_MATCHED` | result `status` | No supplied candidate matched, counting only refusals and review-pending exclusions; proves nothing about offers that were not supplied |

### Refusal reason codes

| Reason code | Fields compared | Candidate disposition | Field-level explanation recorded in `detail` |
| --- | --- | --- | --- |
| `CONTRACT_ID_MISMATCH` | `offer.contract.id` against the requirement's pinned contract | `REFUSED` | none; the compared pin is in the candidate's own `contract` field |
| `CONTRACT_VERSION_MISMATCH` | `offer.contract.version` against the pinned version | `REFUSED` | none; the compared pin is in the candidate's own `contract` field |
| `CONTRACT_DIGEST_MISMATCH` | `offer.contract.sha256` against the digest of the exact source contract | `REFUSED` | none; the compared pin is in the candidate's own `contract` field |
| `CAPABILITY_UNSUPPORTED` | `requirement.capabilities` against `offer.capabilities` and degraded mapping classifications | `REFUSED` | the member names that are unadvertised or classified `unsupported`/`lossy` |
| `OPERATING_BOUNDS_EXCEEDED` | each `requirement.bounds` key against `offer.bounds`, in the direction that key's `relation` declares | `REFUSED` | the bound keys the offer omits or that fail the declared direction (`covers`, `within` or `equal`) |
| `BOUND_UNIT_MISMATCH` | the `unit` string of each requested bound key | `REFUSED` | the bound keys whose declared unit differs |
| `VALIDITY_PENDING` | `offer.valid_from` against the supplied evaluation instant | `REFUSED` | none; the interval is in the offer record |
| `VALIDITY_EXPIRED` | `offer.valid_to` against the supplied evaluation instant | `REFUSED` | none; the interval is in the offer record |
| `IDENTITY_MISMATCH` | `offer.identity.provider` against `requirement.providers` | `REFUSED` | the offered provider name that the policy does not list |
| `BINDING_UNVERIFIED` | the `offer.binding` pin against the supplied binding review records | `REFUSED` | none; the compared pin is in the candidate's own `binding` field |
| `MAPPING_BLOCKED` | the binding record's classification of required contract members | `REFUSED` | the required members that are `unsupported` or `lossy` |
| `MAPPING_INCOMPATIBLE` | each relied member's classification against `requirement.mappings` | `REFUSED` | the members whose classification the requirement does not accept |
| `QUALIFICATION_UNRECORDED` | `offer.qualification.state` against the trust-bearing profiles of the pinned contract unioned with `requirement.security.profiles`, absent a positive `WAIVED` posture | `REFUSED` | the trust-bearing profile names that made qualification evidence mandatory |

The three sets above are declared as `$defs` enums (`match_reason`, `match_disposition`,
`match_status`) in both `schemas/provider-offer.schema.json` and
`schemas/consumer-requirement.schema.json`, and `tests/test_interop_matching_semantics.py` asserts
that each schema enum, the tables above and the constants in `oaif/interop.py` are one and the same
set. No offer or requirement record carries a match result field, so the enums are vocabulary
declarations inside the two record schemas rather than constraints on a record's own properties: the
candidate publishes no separate match-result schema, and that gap is recorded here instead of being
papered over by inventing a record field. Structural validation of a verdict against these enums is
therefore possible from the published schema, while an offer or requirement document remains
validated exactly as before.

## Terminology

The corpus leans on a set of terms of art that no glossary defined. They are defined here as this
repository uses them, each against the artifact that fixes its meaning. Where a word carries more
than one distinct sense in the tree, both senses are named rather than merged into a comfortable
single meaning. The root README references this section.

- **binding** — a declaration of exactly how a target technology represents the meaning of a
  contract and how observable behavior is preserved (`specification/interoperability.md`, first
  section). In the catalog a binding is one of the technology targets, classified WIRE, MODEL or
  NATIVE (`bindings/README.md`). In this candidate a binding is expressed as a binding review
  record — a review artifact, never a runtime plugin — and its validity is distinct from mapping
  eligibility.
- **binding review record** — the artifact `schemas/binding.schema.json` defines: one mapping entry
  per source member with a classification (`exact`, `conditional`, `lossy`, `unsupported`),
  assumptions and evidence references. `validate_binding` answers `REQUIRED_MAPPING_BLOCKED` or
  `REVIEW_REQUIRED`; neither answer is connection permission, and a structurally valid negative
  review record still exits successfully.
- **campaign** — the tree uses this word in two distinct senses and it has no single meaning.
  (1) One of the nine qualification campaigns per catalog target declared by
  `oaif/qualification.py` (`edition_and_rights`, `native_implementations`, `data_semantics`,
  `interaction_behavior`, `negative_and_evolution`, `timing_and_resources`, `trust_and_safety`,
  `deployment_and_devices`, `independent_review`), each in state `PASS`, `FAIL`, `NOT_RUN` or
  `PLANNED`. (2) Informally, a consolidated verification test run recorded with its date and
  revision in `governance/verification.md` ("expanded campaign", "authoring-campaign record").
  Which sense is meant is decided by context; the qualification sense is the normative one.
- **candidate** — the status of this repository's baseline: `FROZEN_REVIEW_CANDIDATE`, published as
  `candidate_state` (`governance/design-freeze.md`, `governance/verification.md`). A proposed
  OAIF 4.0.0 baseline under review, not an approved normative standard or production release; a
  candidate asserts nothing about itself as qualified.
- **freeze** — two linked artifacts: the owner-directed freeze decision of 2026-12-19 that makes
  the tree a fixed engineering reference point (`governance/design-freeze.md`), and the freeze
  manifest `governance/baseline-4.0.0.json`, which pins one `(path, size, sha256)` row per tracked
  file. Changes travel through freeze change control with a regenerated manifest; the manifest
  attests tracked files only, and a freeze grants no release authorization.
- **model artifact** — the tree uses this phrase in three distinct senses and it has no single
  meaning. (1) The eight restricted native-syntax model projection documents catalogued in
  `examples/README.md` (obligation OAIF2-042). (2) An AI model's
  artifact referenced from the `ai` facet — "model artifact reference, digest, version, intended
  use, uncertainty and fallback" (`oaif/models.py`, `specification/profiles.md`). (3) Any evidence
  artifact supplied to qualification intake (`bindings/README.md`). Context decides which is meant.
- **observation** — the informal name of the synthetic, non-actuating uint32 review value the
  executable binding slices exchange (`examples/bindings/observation.yaml`; the slice records in
  `governance/verification.md` describe each exchange as carrying "the observation"). Several
  contract examples carry the same name for the same reason. The specification never defines the
  word; it is example vocabulary, not a normative term.
- **obligation** — (1) primarily, a normative requirement row `OAIF2-nnn` in
  `specification/requirements.md` ("Proposed obligation"), traced to named test evidence; that
  register is the record for verification obligations. (2) A MUST/SHOULD statement of the
  specification in the RFC 2119 sense (`specification/core.md`). (3) A facet-level duty, such as
  the adaptation facet's state transfer, interruption, isolation and revalidation obligations
  (`specification/architecture.md`) accumulated across a composition graph.
- **profile** — a named specialization declared in `schemas/profiles.json`: required facets, a
  `critical_path` flag and optional conflict or member-kind constraints. Contracts declare
  profiles; specialized requirements are additive profiles, not new languages; the checker reads
  the registry instead of restating it; and a profile the registry gives the `trust` facet turns
  the offer's qualification evidence into a mandatory matching condition (above).
- **qualified** — a binding or catalog target is qualified only when independently approved
  qualification evidence exists for its stated scope. This repository records `fully_qualified: 0`
  with all catalogued targets in the qualification backlog; qualification intake answers at best
  `EVIDENCE_PRESENT_REVIEW_REQUIRED` and never "qualified"; and changing a status string is not
  approval (`bindings/README.md`).
- **settled verdict** — a hosted CI run that completed with a conclusion (`success` or `failure`),
  as opposed to a queued or in-flight run, which is never one. The freeze record's
  `last_settled_verdict_run`, `last_settled_verdict_tests` and `last_settled_verdict_revision`
  fields each name one, and every ledger row in `governance/verification.md` records one run, one
  revision and one trigger (`CONTRIBUTING.md`, `oaif/baseline.py`).
- **slice** — the `EXECUTABLE_SLICE` state of a catalog entry: a limited reference profile that is
  implemented and for which the repository includes mandatory executable tests, classified WIRE,
  MODEL or NATIVE. The label is not a test result or full protocol conformance: a slice proves an
  exercise ran, not that a binding is qualified (`bindings/README.md`).

