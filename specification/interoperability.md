# Interoperability, evolution and integration

## Contracts, capabilities and deployment

The contract declares meaning. A binding declares exactly how a target technology represents that meaning and how observable behavior is preserved. A provider offer identifies the exact contract digest/version, binding, supported optional capability subset, operating bounds, identity, qualification evidence and validity interval. A consumer requirement identifies the expected contract, compatible mappings, mandatory capabilities, security policy and target-specific performance/availability needs. These are engineering inputs, not automatically trusted advertisements. The candidate defines binding review records, not a discovery wire protocol or automatic runtime deployment tool.

A deployment chooses a verified provider/binding and records that choice, source digest, configuration, policy and observed evidence. Static deployments may resolve entirely at build time. For discovery, a separately authorized implementation uses policy-constrained matching; it refuses unavailable or incompatible mandatory capabilities. A dynamic configuration is a new bounded decision inside the approved envelope, not a modification of the immutable interface. Handle state ownership, interruptions, stale data and rollback before switching providers.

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

