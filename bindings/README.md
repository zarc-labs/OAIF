# Global binding program — OAIF 2.0.0 candidate

**Goal:** every admitted binding is implemented, exercised against independent native peers, verified in both directions where meaningful, and qualified for its stated scope. A technology name in a catalog is not a working binding. No unrestricted remote endpoints, control of vehicles, proprietary artifacts or approval are implied.

## Single global register

[Catalog](catalog.json) is a versioned, machine-readable evaluation backlog. Its 103 entries cover global standards, regional automotive initiatives and deployment domains. It is intentionally open-ended. Region tags describe evaluation scope, not market share, legal applicability or an exhaustive map of countries. Links are publisher/evaluation entry points; confirm exact current editions, native implementations, licenses and rights before a qualification campaign. No proprietary mappings are asserted.

States:

- **EXECUTABLE_SLICE** — a limited reference profile is implemented and the repository includes mandatory executable tests. The label is not a test result or full protocol conformance.
- **PLANNED_NOT_TESTED** — a technology target still needs an implementation and test campaign; no executable compatibility is claimed.
- Full qualification is separate evidence and approval. The candidate does not admit a fully qualified binding yet. The gate refuses unsupported future catalog states rather than trusting a label.

`python -m oaif binding-catalog` returns the coverage summary. `python -m oaif binding-catalog --require-complete` intentionally exits 2 while any entry lacks independently approved qualification. This is a release-readiness gate, not a way to bypass normal candidate CI. A future admitted qualification model must verify signed/pinned evidence against exact target stacks and licenses; changing a status string is not approval.

## Executable binding slices (version 1.0.0)

Each profile admits **one read-only uint32 property or event**, in a validated, exact-pinned OAIF contract, WITHOUT specialized profiles or facets. HTTP and Modbus read profiles strictly require a read property; CloudEvents strictly requires an event. Data-only profiles may carry a property value or event payload, but cannot prove delivery. The choice of uint32 is deliberate: it gives a common exact semantic domain across a broad initial technology set with no loss of precision. The other types, multi-member operations, actions, write effects, streaming behavior, errors, state, trust and real-time guarantees are unimplemented in these wire exercises.

| Profile ID | Implemented representation | Executable scope |
| --- | --- | --- |
| json_u32 | RFC 8259 canonical unsigned decimal token | Python/Node data |
| xml_u32 | XML 1.0 exact value element (no attributes, DTD, external entities) | Python/Node data |
| cbor_u32 | RFC 8949 unsigned major type 0, shortest encoding | Python/Node data |
| protobuf_u32 | Proto2 required uint32 field 1, varint; [schema](../examples/bindings/observation.proto) | Python/Node data; not a protoc or generated SDK check |
| msgpack_u32 | MessagePack positive fixint/uint8/uint16/uint32 minimal encoding | Python/Node data |
| can_payload_u32_le | Four-byte low-to-high unsigned signal payload | Python/Node data; no DBC importer, actual frame, network ID, bus or timing |
| modbus_read_u32 | Modbus V1.1b3 function 03 two-register response PDU; each word big-endian, high word first by explicit OAIF profile choice | Python/Node data and fixed synthetic localhost TCP request/response |
| http_openapi_u32 | HTTP/1.1 GET with application/json and generated OpenAPI 3.1.1 exact integer response schema | Python/Node data plus actual localhost GET |
| cloudevents_u32 | CloudEvents 1.0 structured JSON, explicit occurrence ID/source/type/schema pin and data | Python/Node data and actual localhost HTTP POST |

These narrow profiles specify strict producer/consumer representations. Binary and simple text decoders reject noncanonical encodings, unknown/trailing data and out-of-domain values even if a general standard reader could accept them. CloudEvents JSON object ordering and whitespace are not semantic; unknown context attributes are outside this subset. The event source is the synthetic contract context; the producer must ensure unique source/id pairs for distinct occurrences. The source pin is NOT an authentication mechanism. No codec is a product-grade runtime or a complete native protocol implementation.

CAN bytes are not a CAN frame or an imported DBC; Modbus word order across registers is the explicitly selected profile, not a universally specified 32-bit register order. The Modbus test fixture contains a single fixed read request at address zero and an exact response from a local synthetic server. There is no remote target, scanning, writing, or transport deployment feature. HTTP/OpenAPI validates the generated payload schema and an actual GET, not independent OpenAPI generator/importer certification. CloudEvents exchanges actual structured JSON through a local HTTP receiver, not an actual broker or deduplication guarantee.

## Start with an exact plan

From the repository root:

```sh
python -m oaif wire-plan examples/bindings/observation.yaml count protobuf_u32
python -m oaif wire-encode examples/bindings/observation.yaml examples/bindings/observation.protobuf.plan.json 150
python -m oaif wire-decode examples/bindings/observation.yaml examples/bindings/observation.protobuf.plan.json 089601
python -m oaif binding-catalog
python -m unittest discover -s tests -p test_wire_interop.py -v
```

The plan is an OAIF document, not a native IDL. It contains the contract ID/version/canonical digest, member ID, profile version, technology and review scope; the checker recomputes all fields and refuses any mismatch. Copy the generated plan into a local JSON file before use. To generate an OpenAPI document, create a plan for `http_openapi_u32`, then use `python -m oaif wire-openapi CONTRACT PLAN`. For an event plan use `wire-encode ... VALUE --event-id ID`; decoding preserves occurrence ID and source separately from the review value. Hex is CLI transfer notation only. A deployment needs separately approved mapping and configuration; this CLI cannot connect to a vehicle or server.

## Mandatory verification and evidence

Required repository campaign (Python 3.12 and Node.js available on PATH):

- 9 profiles × 25 deterministic boundary/random uint32 values × 2 directions = **450** cross-language exchanges, using separately written Python and Node.js codecs. Both implementations are project-authored; this is not independent organizational review or complete native SDK certification.
- 8 property-compatible profiles × 8 profiles × 5 values = **320** ordered pairwise value projections. This verifies identical data for the exact same member, NOT transport, QoS, authorization or behavioral substitution.
- Known byte vectors, canonical parsing, malformed/trailing data, overflow, coverage, contract pin, range, context and unsupported-member refusal.
- Three actual synthetic localhost exchanges: HTTP GET, CloudEvents structured HTTP POST, Modbus TCP fixed read.
- Catalog/profile/schema alignment and intentionally blocked complete-qualification gate.
- No skips for missing Node.js; the suite fails if the independent-language peer cannot be run.

All criteria must be rerun against the exact release candidate. Native vendor stack, official certification suite, real bus and hardware tests are **NOT RUN**. The project can use external libraries and vendor simulators in additional qualification jobs without adding runtime dependencies to OAIF core.

## Complete-binding acceptance gate (future admitted evidence)

For **each** catalog entry, expand the profile and record evidence with exact versions and immutable artifact identities. Complete means complete for an explicitly versioned binding scope, not every firmware, device, OEM or conceivable use case. Required (or justified not applicable by independent review):

| Campaign | Acceptance evidence |
| --- | --- |
| Specification and rights | Exact target specification edition/options, public or approved artifacts and legal/rights review; separate versioned mapping document |
| Coverage | All in-scope member kinds, type and resource limits, units, errors, access, mandatory extensions, profiles; explicit noncoverage and optionality |
| Native implementation | Real supported importer/exporter/codec, independent/native producer and consumer, documented build and version pins; prove native artifacts are usable |
| Bidirectional equivalence | Positive vectors, boundaries, random/property tests, semantic round-trip, approved conversions, no silent required loss; directional coverage |
| Failure and evolution | Malformed/truncated/duplicate/stale/unknown values, unsupported optional and mandatory semantics, version changes, replay/ordering/correlation, failure recovery |
| Timing and resources | Actual target worst-case/observed performance, bounded allocation/queues, concurrency and backpressure, clock/accuracy, ownership and device interoperability |
| Safety and trust | Applicable independently verified access/security/privacy, credentials/identity/policy, revocation/fallback, hazard assumptions; no implicit control authority |
| Deployment | Native integration, multi-vendor/target matrix, relevant real hardware/network tests, build/test artifacts, versioned qualification report and independent review |
| Release | Approved exact digest-versioned evidence, no outstanding mandatory gaps, downstream cutover separately approved |

No runtime or transport has blanket authorization. Commercial and proprietary families need publisher rights and native tooling. Regional standards require local expertise, edition and jurisdiction checks. The registry must evolve as new standards appear, rather than inventing unsupported coverage. A failed, missing or unverified requirement blocks admission.

## Priority for expanding beyond the reference slices

1. Automotive semantic catalogs and model exchange: VSS, IFEX, ARXML, Yoriito; import/export with exact model equivalence.
2. Native automotive transport and measurement: SOME/IP, CAN/DBC, CAN FD, LIN, diagnostic and ASAM data; authorized simulator or hardware.
3. Independent DDS/ROS 2/Zenoh, MQTT/CoAP, gRPC and industrial protocol stacks; complete async, event/stream and QoS cases.
4. HPC/AI: ONNX, Arrow, DLPack and device-specific buffer/compute interoperability; actual accelerators.
5. Native components/ABI, WIT/WASI; charging, regional V2X, fleet/ITS profiles; license-cleared domain conformance.
6. Cross-family compositions, performance, safety and zero-trust campaigns; approved independent implementations and release.

A successful data exchange is a prerequisite — never a substitute — for full binding qualification.
