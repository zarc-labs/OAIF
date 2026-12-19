# Global binding program — OAIF 2.0.0 candidate

**Goal:** every admitted binding is implemented, exercised against independent native peers, verified in both directions where meaningful, and qualified for its stated scope. A technology name in a catalog is not a working binding. No unrestricted remote endpoints, control of vehicles, proprietary artifacts or approval are implied.

## Single global register

[Catalog](catalog.json) is a versioned, machine-readable evaluation backlog. Its 103 technology targets are 73 executable reference slices and 30 planned/not-tested targets, covering global standards, regional automotive initiatives and deployment domains. It is intentionally open-ended. Region tags describe evaluation scope, not market share, legal applicability or an exhaustive map of countries. Links are publisher/evaluation entry points; confirm exact current editions, native implementations, licenses and rights before a qualification campaign. No proprietary mappings are asserted.

States:

- **EXECUTABLE_SLICE** — a limited reference profile is implemented and the repository includes mandatory executable tests. The label is not a test result or full protocol conformance.
- **PLANNED_NOT_TESTED** — a technology target still needs an implementation and test campaign; no executable compatibility is claimed.
- Full qualification is separate evidence and approval. The candidate does not admit a fully qualified binding yet. The gate refuses unsupported future catalog states rather than trusting a label.

`python -m oaif binding-catalog` returns the coverage summary. `python -m oaif binding-catalog --require-complete` intentionally exits 2 while any entry lacks independently approved qualification. This is a release-readiness gate, not a way to bypass normal candidate CI. Use `python -m oaif binding-catalog --remaining` to retrieve the target-specific actions in two explicit partitions rather than a generic placeholder: `implementation_backlog` lists the 30 planned targets that have no executable slice yet, and `qualification_backlog` lists the 103 catalogued targets whose evidence still needs approval — every one of them, including all 73 executable slices, because a reference slice proves an exercise ran and not that a binding is qualified. The offline evidence intake below verifies artifact identities and completeness, but independent approval must still verify claims, signatures, applicable editions, exact target stacks and rights. Changing a status string is not approval.

## Executable wire slices (version 2.0.0)

Each implemented candidate reference profile carries **exactly one read-only uint32 property or event**, in a validated, exact-pinned OAIF contract, WITHOUT specialized profiles or facets. Carrying a value here is not admission, approval or qualification; the candidate records no admitted binding. HTTP, Modbus and CoAP read profiles strictly require a read property; CloudEvents and MQTT strictly require an event. Data-only profiles may carry a property value or event payload, but cannot prove delivery. The choice of uint32 is deliberate: it gives a common exact semantic domain across a broad initial technology set with no loss of precision. The other types, multi-member operations, actions, write effects, streaming behavior, errors, state, trust and real-time guarantees are unimplemented in these wire exercises.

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
| tcp_u32_be | Four-byte big-endian scalar OAIF frame | Actual fragmented local TCP stream exchange; no application session semantics |
| udp_u32_be | Four-byte big-endian scalar OAIF datagram | Actual local UDP exchange; no delivery guarantee |
| websocket_json_u32 | Canonical uint32 JSON text message | Actual Python websockets / Node native WebSocket local exchange |
| avro_long_u32 | Avro signed-long binary zig-zag, restricted to uint32; [schema](../examples/bindings/observation.avsc) | Cross-language data; no native Avro SDK or schema-evolution claim |
| mqtt_publish_u32 | MQTT 3.1.1 one QoS 0 PUBLISH with synthetic topic and canonical integer data | Python/Node packet only; no broker/session or delivery |
| coap_read_u32 | RFC 7252 fixed synthetic confirmable GET / piggybacked 2.05 JSON response | Actual fixed local UDP request/response; not a native CoAP stack |

These narrow profiles specify strict producer/consumer representations. Binary and simple text decoders reject noncanonical encodings, unknown/trailing data and out-of-domain values even if a general standard reader could accept them. CloudEvents JSON object ordering and whitespace are not semantic; unknown context attributes are outside this subset. The event source is the synthetic contract context; the producer must ensure unique source/id pairs for distinct occurrences. The source pin is NOT an authentication mechanism. No codec is a product-grade runtime or a complete native protocol implementation.

CAN bytes are not a CAN frame or an imported DBC; Modbus word order across registers is the explicitly selected profile, not a universally specified 32-bit register order. The Modbus test fixture contains a single fixed read request at address zero and an exact response from a local synthetic server. There is no remote target, scanning, writing, or transport deployment feature. HTTP/OpenAPI validates the generated payload schema and an actual GET, not independent OpenAPI generator/importer certification. CloudEvents exchanges actual structured JSON through a local HTTP receiver, not an actual broker or deduplication guarantee.

## Restricted model and native API slices

The catalog classifies each executable slice as WIRE, MODEL or NATIVE. **An exact model projection is not a native toolchain qualification**, and a native API exercise is not comprehensive behavioral conformance.

| Model profile | Tested model scope |
| --- | --- |
| vss_sensor_u32 | VSS synthetic read-only scalar signal / vspec |
| ifex_event_u32 | IFEX event with single uint32 input |
| wot_property_u32 | W3C TD 1.1 read-only bounded property and synthetic non-routable form |
| asyncapi_event_u32 | AsyncAPI 3.0 single outbound event channel and message |
| dbc_signal_u32 | Synthetic DBC frame/signal definition, exact bit layout/range |
| omg_idl_property_u32 | OMG IDL readonly unsigned long attribute |
| yang_leaf_u32 | YANG 1.1 config false bounded leaf |
| wit_property_u32 | WIT interface + world read function; no Wasm execution |

The original native model files and matching pinned plans are in [examples/bindings/models](../examples/bindings/models). The exporter and restricted assessor check exact projection, type and domain. Arbitrary foreign model imports, units, optional availability, complex types and required specialized semantics are refused. The published native schema/compilers are **not run** for these model targets; native tooling must be part of the future qualification. WoT nosec and the non-routable example address are synthetic model placeholders, not approved zero-trust configuration.

| Native profile | Actual native API exercised |
| --- | --- |
| c_abi_u32 | Compiled C fixture via ctypes, exact uint32_t call/return |
| hdf5_u32 | Native HDF5 C library create/write/reopen/read, one U32LE file dataset with shape/type checks |
| dlpack_cpu_u32 | Actual NumPy DLPack provider and consumer, shared non-writeable one-element CPU view |
| mpi_openmpi_u32 | Native Open MPI two local ranks, typed uint32 send and return; exact version-specific Open MPI C ABI |
| mcp_resource_u32 | MCP SDK client/server memory transport, initialize, list and read a typed synthetic resource; no tools exposed |
| onnx_cpu_identity_u32 | ONNX Runtime 1.21 CPU C API inference of original fixed IR 8 / opset 13 Identity graph, one uint32 input/output with rank/type checks |
| canfd_linux_abi_u32 | Native Linux CAN FD structure with a synthetic local payload; offline bytes only |
| canxl_linux_abi_u32 | Native Linux CAN XL variable payload structure; offline bytes only |
| ethernet_local_abi_u32 | Native Linux Ethernet header structure and synthetic padded observation; no raw socket or physical link |
| flatbuffers_table_u32 | Pinned FlatBuffers Python SDK, table builder and view, with independent bounded layout check |
| arrow_c_data_u32 | Compiled upstream Arrow C Data Interface 18.1 header with C producer and Python consumer; release ownership checked |
| fmi3_cs_u32 | FMI 3.0.2 upstream header, compiled synthetic Co-Simulation lifecycle; no packaged FMU or external simulator |
| parquet_column_u32 | pyarrow 26.0.1 Parquet writer/reader, one-row uint32 column with logical type, row count and null refusal |
| mdf_channel_u32 | asammdf 8.8.35 MDF 4.10 file, one-sample uint32 channel appended, saved, reopened and read back |
| graphql_scalar_u32 | graphql-core 3.3.2 execution against a schema carrying an OAIF canonical-decimal uint32 scalar, with out-of-domain variable refusal |
| grpc_unary_u32 | grpcio 1.86.1 protoc-generated stub, unary call over an insecure loopback channel through the real transport |
| zenoh_keyexpr_u32 | eclipse-zenoh 1.10.2 session, declared publisher/subscriber on a key expression, single local delivery |
| dds_rtps_u32 | CycloneDDS 11.1.1 DomainParticipant, Topic, DataWriter and DataReader typed sample on the local host |
| opcua_variable_u32 | asyncua 2.2.0 server and client over `opc.tcp` loopback, namespaced variable written by the client and read by the server and reverse |
| capnp_canonical_u32 | pycapnp 2.3.0 compiling the review schema with the shipped Cap'n Proto library, one uint32 field in canonical and packed framing, plus the library's own out-of-domain refusal |
| quic_datagram_u32 | aioquic 1.9.3 DATAGRAM frames each way over a real IPv4 loopback connection with ALPN, certificate validation against a single-use review certificate, and the stack's own over-capacity refusal |
| ocpp_j_data_u32 | ocpp 2.2.0 DataTransfer call and result over a local WebSocket, validated against the OCPP 2.0.1 JSON schemas shipped by that library |
| canopen_sdo_u32 | canopen 2.4.1 master and slave over a python-can 4.6.1 virtual bus, one unsigned32 object uploaded and downloaded through two independent object dictionaries |
| uds_isotp_u32 | udsoncan 1.26.1 read and write of one data identifier over can-isotp 2.0.7 on a python-can 4.6.1 virtual bus, with the library's own negative-response and identifier-range refusals |
| doip_uds_tcp_u32 | doipclient 1.3.0 routing activation, diagnostic positive acknowledgement and diagnostic messages over loopback TCP, each carrying the same udsoncan UDS request and response payloads |
| lin_ldf_signal_u32 | ldfparser 0.26.0 parsing of a review LIN 2.2 descriptor and its own frame codec encoding and decoding one 32-bit array signal, with the parsed version, baud rate, frame identity, signal binding and schedule entry read back from the network and the codec refusing an out-of-range byte, a negative byte and a short signal list |
| reqif_attribute_u32 | pyreqif 0.9 serializing a review ReqIF document that carries the canonical decimal text of the observation as one embedded attribute value, then re-parsing those bytes, with a byte-identical re-serialization and the declared datatype and specification-type identities checked |
| etsi_its_cam_uper_u32 | asn1tools 0.169.0 encoding and decoding one ETSI ITS cooperative-awareness message authored for this review, carrying the observation as the station identifier, under both unpacked and basic encoding rules, with the pinned UPER byte vectors, the OPTIONAL sub-cause distinction, the cross-framing refusal, the truncated-buffer refusal and the negative-identifier refusal checked |
| sae_j2735_bsm_uper_u32 | the same pinned compiler encoding and decoding a SAE J2735 basic safety message selected through a message CHOICE, carrying the observation as the station identifier beside a 22-bit route identifier and a two-point path, with the pinned UPER byte vectors, the alternative choice identity, the cross-framing refusal and the truncated-buffer refusal checked |
| j1939_tp_bam_u32 | two in-process SAE J1939 controller applications on can-j1939 2.0.12 over the pinned python-can virtual network exchanging one proprietary broadcast PGN whose payload begins with the four big-endian bytes of the observation, with the single-frame identifier, the TP.CM and TP.DT frame census, the byte-for-byte reassembly at the peer, the repeat determinism, the broadcast destination-filter behaviour and the oversized-payload refusal checked |
| a2a_jsonrpc_u32 | the pinned a2a-sdk 1.4.1 serving and consuming one Agent2Agent exchange inside a single process over Starlette's in-process ASGI transport, carrying the observation as text content, with the published agent card and its advertised JSONRPC binding, the JSON-RPC 2.0 `message/send` envelope, the task lifecycle to `completed`, the byte-for-byte artifact roundtrip, `tasks/get` of the same task, a distinct task for a repeated exchange and the refusal of an unknown method, a truncated body, an empty message and an unserved transport checked |
| amqp1_message_u32 | uamqp 1.6.11 encoding and dissecting one observation entirely inside the pinned codec, carrying the value in an AMQP 1.0 Data section beside the review application properties, with the Data and AmqpValue section descriptors, the body and property roundtrip, a second data section in the same message, byte-identical re-encoding, the encoded-size dependence on the widest and narrowest uint32 and the refusal of an empty buffer, a garbage buffer and a plain dictionary header checked; no TCP socket, broker, connection open, attach, flow, transfer framing, settlement, disposition or message session is exercised |
| someip_message_u32 | scapy 2.8.0 encoding and dissecting one AUTOSAR SOME/IP request whose four-byte payload carries the big-endian observation, with the reviewed service and method identifier pair, the length field covering the eight-byte tail plus the payload, the client and session identifiers, the protocol and interface versions, the message type and return code, byte-identical re-encoding, the sixteen-byte header-only vector, the four-byte conditional offset block a non-zero message type adds, one sixteen-byte service-discovery entry and the refusal of over-width header fields and of a buffer shorter than the header checked; no socket, service offer, find, subscribe or event lifecycle, interface serialization, routing manager, transport binding or target ECU is exercised |
| ethercat_dlpdu_u32 | the same pinned library encoding and dissecting one EtherCAT datagram whose four data bytes carry the big-endian observation, with the command bytes for logical read, logical write and logical read-write and for a physical node-and-offset read, the datagram index, the little-endian address, the length field tracking the data count, the working counter and the recovered field tuple, the Ethernet II frame under ethertype 0x88A4 with its datagram list header covering sixteen bytes and two chained datagrams covering thirty-two, byte-identical re-encoding, the empty and full datagram sizes and the refusal of an over-width address, data byte, index, interrupt request and working counter, of a datagram list header with no Ethernet layer and of a datagram truncated inside its declared length checked; no network interface, master or slave, process-data mapping, distributed clocks, FMMU or ESC configuration, cycle timing or hardware is exercised |
| profinet_dcp_rtc_u32 | the same pinned library again carrying one observation through PROFINET IO: a twenty-four-octet real-time class 3 cyclic frame under ethertype 0x8892 with frame identifier 0x082E, the big-endian observation as the four cyclic data octets recovered through a per-host data layout registered for the review and removed afterwards, the cycle counter, the data status flags dissecting as primary, validData, run and no_problem, the transfer status and empty padding, the naming of the discovery and real-time frame identifiers with a class-3 identifier outside every range receiving no cyclic payload, a DCP Identify request padded to the library's forty-four-octet minimum, an Identify response whose block list dissects into the station-name block followed by a raw tail, a Set request that keeps its station name and block qualifier while the bare request path records a zero data length, an IP-parameter Set whose address, mask and gateway round-trip while the media access address is not recovered, a full network Suite Set whose four name-server entries round-trip, byte-identical re-encoding and the refusal of an over-width or negative frame identifier, a nine-bit service identifier, a thirty-three-bit transaction identifier and a seventeen-bit cycle counter checked, with the accepted forty-octet station name recorded as a divergence of the pinned model; no controller, device, GSDML model, shared device, alarm or RPC channel, IRT, DCP server state machine, frame circulation on a wire or cycle timing is exercised |
| ble_att_u32 | scapy 2.8.0 encoding and dissecting one Bluetooth low-energy attribute-protocol read response whose four little-endian value octets carry the observation inside a host-controller acl frame, with the write, notification, blob, MTU-exchange and error framings and the security-manager pairing request measured alongside |
| odx_dop_u32 | odxtools 11.8.0 parsing a minimal repository-authored ODX 2.2 document in memory and encoding one 32-bit unsigned data-object-property request parameter most-significant-byte-first, with the byte-order attribute, the two-parameter positional layout, the narrower and wider property widths, the discarded trailing octet, the accepted boolean and the advisory-only refusal under a cleared strict flag measured alongside |
| xcp_can_u32 | pyxcp 0.31.0 framing one XCP download request whose payload octets carry the observation, computing and validating the request's checksum through the pinned algorithm table, dissecting the checksum and status responses and the pinned acquisition-element and debug-width structures under both byte orders, and deriving the CAN frame padding, data-length code, identifier filter pair and software-filter state from the same pinned transport model |
| ptp_v2_timing_u32 | the same pinned library carrying one observation as a timestamp field of an IEEE 1588 PTPv2 message: a forty-four-octet Sync whose header opens with transportSpecific, the Sync type, version two and an auto-filled message length, with the reviewed clock identity, port number and sequence identifier and the origin timestamp split into forty-eight-bit seconds and the observation nanoseconds; a Follow Up of the same width carrying the observation in its precise origin timestamp; a sixty-four-octet Announce carrying a current UTC offset and grandmaster identity; survival of the observation through the pinned binding to the event port 319; byte-identical re-encoding and the refusal of a thirty-three-bit nanosecond field, a sixty-five-bit clock identity, a seventeen-bit sequence identifier and a negative domain number, with a message truncated to twenty, thirty-four or forty octets never reporting the observation and an out-of-range four-bit message type recorded as masked rather than refused; no clock domain, grandmaster election, servo behaviour, hardware or software timestamping on a real interface, peer delay exchange, 802.1AS profile or boundary and transparent clock forwarding is exercised |
| enip_tcp_cip_u32 | the same pinned library again carrying one observation through the EtherNet/IP encapsulation: a twenty-eight-octet Register Session request declaring command 0x0065 with an auto-filled four-octet command payload whose protocol version dissects back as one; a twenty-four-octet Unregister Session request declaring a zero command length; a forty-eight-octet Send Unit Data frame whose twenty-four-octet header carries the reviewed session handle and sender context, whose item count is derived from the two chained items, and whose connected address item 0x00A1 and connected data item 0x00B1 place the observation on the wire in little-endian octet order through the pinned item field that reverses what it is handed; recovery of the encapsulation from a TCP segment on port 44818; byte-identical re-encoding and the refusal of a seventeen-bit command identifier, a thirty-three-bit session handle and a thirty-three-bit status, with a frame truncated to four or twenty octets never reporting its command length and an item declaring a longer length than its payload recorded as a divergence of the pinned model; no CIP object model, class, instance or attribute service, implicit or explicit messaging to an adapter, safety connection or ListIdentity and ListServices discovery exchange is exercised |
| openscenario_u32 | scenariogeneration 0.16.7 authoring an OpenSCENARIO scenario whose double parameter carries the observation, written by the package's own file writer and re-parsed; enum tables, cardinalities and refusals pinned from the model; no simulator executes the scenario |
| osi_sensor_view_u32 | protobuf 7.37.1 runtime with the grpcio-tools 1.86.1 protoc compiler over a repository-authored schema that is **not** the published ASAM OSI schema: compile, sensor-view cycle count and ground-truth extension roundtrip, packed/unpacked and determinism checks; no OSI consumer or simulator |
| franca_idl_u32 | franca-idl 0.1.11 parsing a FIDL source that carries the observation in interface and type-collection version blocks and in enumeration member spellings, with the pinned grammar refusals and two recorded parser anomalies; no CommonAPI runtime, generator or transport |
| ros2_cdr_u32 | rosbags 0.11.11 CDR codec and ROS 2 interface model: encapsulation marker read from the leading octets, one uint32 field encoded and decoded, width and marker refusals; no ROS graph, executor, QoS policy or DDS discovery |
| rocm_host_bindings_u32 | rocm-bindings-hip 10.0.0.0.1.2 with rocm-bindings-core on a runner with no ROCm installation, AMD runtime or accelerator: the pinned library-load refusals, error-name lookups and version-tuple arithmetic are the measurement; no device is reached |
| cuda_host_bindings_u32 | cuda-bindings 13.5.1 with cuda-pathfinder on a runner with no NVIDIA driver, CUDA runtime or accelerator: the pinned library-load refusals, enumerated result codes and driver-version map are the measurement; no device is reached |
| matter_tlv_u32 | home-assistant-chip-clusters 2025.7.0 Matter TLV codec: one unsigned attribute encoded in its two-, three- and five-octet forms and dissected back, with the pinned out-of-range, null and truncation refusals; no fabric, commissioning, session or over-the-air exchange |
| tsn_8021q_frame_u32 | scapy 2.8.0 IEEE 802.1Q/802.1ad priority-tag and 802.1AB bridge-discovery frame models: tag control information split into priority, drop-preferred and identifier and reassembled field for field; no switch, queue, gating, preemption or timing |
| ais140_packet_u32 | ais140-parser 1.0.0 dissecting a 35-field AIS-140 tracking sentence that carries the observation as the cell-identity text, with the checksum helper and table cardinalities; no device, backend server or conformity test |
| a2l_description_u32 | a2lmodel 0.0.2 parsing and re-serialising a repository-authored 142-line ASAM MCD-2 MC description that carries the observation in every address slot, with the pinned block-tree and keyword behaviours; no ECU, master request or measurement session |
These test-only components have no mandatory role in authoring or consumer runtime. Real technology implementations are used for their specified local API calls, not for generalized OEM, accelerator, distributed or hardware interoperability.

## Start with an exact plan

From the repository root:

```sh
python -m oaif wire-plan examples/bindings/observation.yaml count protobuf_u32
python -m oaif wire-encode examples/bindings/observation.yaml examples/bindings/observation.protobuf.plan.json 150
python -m oaif wire-decode examples/bindings/observation.yaml examples/bindings/observation.protobuf.plan.json 089601
python -m oaif binding-catalog
python -m oaif binding-catalog --remaining
python -m oaif model-plan examples/bindings/observation.yaml count vss_sensor_u32
python -m oaif model-export examples/bindings/observation.yaml examples/bindings/models/vss_sensor_u32.plan.json
python -m oaif model-assess examples/bindings/observation.yaml examples/bindings/models/vss_sensor_u32.plan.json examples/bindings/models/vss_sensor_u32.vspec
python -m oaif native-plan examples/bindings/observation.yaml count onnx_cpu_identity_u32
python -m unittest discover -s tests -p test_wire_interop.py -v
```

The plan is an OAIF document, not a native IDL. It contains the contract ID/version/canonical digest, member ID, profile version, technology and review scope; the checker recomputes all fields and refuses any mismatch. Copy the generated plan into a local JSON file before use. To generate an OpenAPI document, create a plan for `http_openapi_u32`, then use `python -m oaif wire-openapi CONTRACT PLAN`. For an event plan use `wire-encode ... VALUE --event-id ID`; decoding preserves occurrence ID and source separately from the review value. Hex is CLI transfer notation only. A deployment needs separately approved mapping and configuration; this CLI cannot connect to a vehicle or server.

## Mandatory verification and evidence

Required repository campaign (Python 3.12 and Node.js including native WebSocket available on PATH, native SDKs and local tools; see setup below):

- 15 wire profiles × 25 deterministic boundary/random uint32 values × 2 directions = **750** cross-language exchanges, using separately written Python and Node.js codecs. Both implementations are project-authored; this is not independent organizational review or complete native SDK certification.
- 13 property-compatible wire profiles × 13 profiles × 5 values = **845** ordered pairwise value projections. This verifies identical data for the exact same member, NOT transport, QoS, authorization or behavioral substitution.
- Known byte vectors, canonical parsing, malformed/trailing data, overflow, coverage, contract pin, range, context and unsupported-member refusal.
- Seven actual synthetic localhost exchanges: HTTP GET, CloudEvents structured HTTP POST, Modbus TCP fixed read, TCP fragmented frame, UDP datagram, native WebSocket, and fixed CoAP GET.
- Eight model projections including checked-in native-syntax artifacts; exact model plan and refusal cases.
- Fifty native API/ABI profiles are listed above. The method census in this bullet is the dated wave-3i record for the first forty of them at that revision: eight test methods in the first native module cover the six compiled and structure profiles over boundary values together with the pinned-plan and refusal-reporting cases, four cover the remaining compiled and structure fixtures, and twenty-eight cover the pinned software-stack profiles: seven for the first batch (Parquet, MDF, GraphQL, gRPC, Zenoh, DDS and Cap'n Proto), four for the second batch (QUIC, OCPP-J, CANopen and OPC UA), two for the diagnostic stacks (ISO 14229 UDS over the pinned ISO-TP stack, and the same UDS services carried inside ISO 13400 DoIP messages), two for the LIN descriptor and ReqIF document libraries, two for the V2X ASN.1 message grammars through the pinned compiler, one each for the J1939-21 transport between two in-process controller applications, the Agent2Agent JSON-RPC exchange between the pinned client and the pinned server in one process and the AMQP 1.0 message codec in the same in-process manner, six that carry the observation through the pinned scapy 2.8.0 message models (the AUTOSAR SOME/IP request header and service-discovery entry, the EtherCAT datagram inside its Ethernet frame, the IEEE 1588 PTPv2 timestamp fields, the EtherNet/IP encapsulation and CIP items, the PROFINET real-time and DCP frames and the Bluetooth low-energy attribute and security-manager protocol data units), one for the ODX diagnostic data-object-property document and one for the XCP request, checksum and CAN transport model. Ten further native slices were recorded after that wave, each exercised in its own test module and each against the pinned package named in its table row: OpenSCENARIO authoring, the repository-authored OSI sensor-view schema compiled with the pinned protoc, the Franca IDL parser, the rosbags CDR codec, the ROCm host bindings, the CUDA host bindings, the Matter TLV codec, the a2lmodel description, the scapy 802.1Q priority-tag model and the ais140-parser tracking sentence. Those ten modules are separate from the wave-3i method census above and are not added to it here; the hosted CI run recorded in [verification](../governance/verification.md) reports the consolidated method count for the revision it ran.
- Exact portable review-payload preservation across the Python validator and Node JSON parser for structured, tensor and exact numeric data. This is not a native transport binding.
- All 103 qualification templates, artifact digest and size checks, stale-catalog and tampered-artifact refusal; no approval inferred.
- Catalog/profile/schema alignment and intentionally blocked complete-qualification gate.
- No skips for missing Node.js or native prerequisites; verification fails if required peer/runtime/header is unavailable. The consolidated CI setup provisions test-only dependencies.

All criteria must be rerun against the exact release candidate. Comprehensive native vendor conformance, official certification suites, real vehicle bus and accelerator/device tests are **NOT RUN**. The project can use external libraries and vendor simulators in additional qualification jobs without adding runtime dependencies to OAIF core.

## Offline evidence intake for every catalog entry

Generate a report for any catalog ID, including planned targets:

```sh
python -m oaif qualification-template CAN-FD > report.json
python -m oaif qualification-assess report.json
# After completing the report, supply each actual local evidence artifact explicitly:
python -m oaif qualification-assess report.json --artifact result=local-test-result.txt
```

The [qualification report schema](../schemas/qualification.schema.json) requires the exact canonical catalog hash, target ID and catalog action. Provide a precise target edition/version, scope, contract identity/version/digest, implementation name/version/source digest and test environment. Nine campaigns cover editions/rights, native implementation, data, interaction, negative/evolution behavior, timing/resources, trust/safety, deployment/devices and independent review. An unresolved campaign stays NOT_RUN; a claimed PASS or FAIL must refer to at least one declared artifact. Record precise applicability in each campaign description; merely writing PASS is not a verified test. Report paths are never followed: artifact files must be explicitly supplied by the caller, regular files, bounded to 64 MiB per artifact and 256 MiB total, and match their declared size and SHA-256. No report executes code, contacts a target or grants access.

A new report returns BLOCKED (exit 2). All supplied artifact bytes and declarations can be checked locally; an apparently complete report returns EVIDENCE_PRESENT_REVIEW_REQUIRED (exit 0), **not qualified**. The report's claimed provenance, applicability, artifact relevance, reviewer independence, signatures and real-world results still need an authorized reviewer. A qualification assessment always reports release_eligibility BLOCKED. No catalog status or release gate is automatically changed.

## Verification environment and prerequisites

The core CLI requires only `requirements.txt`; the expanded campaign requires `requirements-verification.txt`, C compiler, Node.js with native WebSocket, Open MPI runtime, HDF5 serial C library, ONNX Runtime 1.21 CPU native library, and its exact public header, pinned FlatBuffers 25.2.10, Linux CAN FD/XL and Ethernet UAPI headers, the Arrow C Data Interface 18.1.0 header, and the FMI 3.0.2 public headers. The SDK-stack profiles listed in the table above are exercised through wheels pinned in `requirements-verification.txt`, not through a system service: pyarrow 26.0.1, asammdf 8.8.35 with NumPy, grpcio and grpcio-tools 1.86.1 (the same grpcio-tools compiler and protobuf 7.37.1 runtime the OSI slice uses), graphql-core 3.3.2, eclipse-zenoh 1.10.2, CycloneDDS 11.1.1, asyncua 2.2.0, pycapnp 2.3.0, aioquic 1.9.3 with the cryptography 50.0.0 bundled TLS library, ocpp 2.2.0, canopen 2.4.1 and udsoncan 1.26.1, can-isotp 2.0.7 and doipclient 1.3.0 over python-can 4.6.1, plus ldfparser 0.26.0, pyreqif 0.9, asn1tools 0.169.0 with its own pyparsing and bitstruct dependencies and can-j1939 2.0.12 over the already-pinned python-can 4.6.1 virtual backend and a2a-sdk 1.4.1 with its own protobuf, httpx and Starlette dependencies, plus uamqp 1.6.11 for the AMQP 1.0 message codec, odxtools 11.8.0 for the ODX document model, pyxcp 0.31.0 for the XCP request and CAN transport model, a2lmodel 0.0.2 for the A2L description, ais140-parser 1.0.0 for the AIS-140 sentence, home-assistant-chip-clusters 2025.7.0 for the Matter TLV codec, cuda-bindings 13.5.1 (whose `cuda-pathfinder` helper pip resolves at install time and is deliberately not pinned in this file, as recorded there), rocm-bindings-hip and rocm-bindings-core 10.0.0.0.1.2 for the two accelerator host-binding slices, rosbags 0.11.11 for the ROS 2 CDR codec, franca-idl 0.1.11 for the Franca IDL parser and scenariogeneration 0.16.7 for the OpenSCENARIO authoring slice, and scapy 2.8.0, which now carries seven profiles rather than the first two (SOME/IP, EtherCAT, PTPv2, EtherNet/IP, PROFINET, Bluetooth LE and the 802.1Q priority-tag model), a GPL-2.0 library confined to this test-only pin file and imported only inside the slice functions that need it so that no OAIF artifact is distributed with or linked against it; none of them needs a system service, broker, directory, router, gateway, accelerator or hardware, every exchange is bound to `127.0.0.1` on an ephemeral port, an in-process virtual bus or an in-process ASGI transport, and the document slices (ReqIF, LIN LDF, ODX, A2L, OpenSCENARIO and the Franca IDL source) only parse text held in this repository or read and write a temporary local file, while the two ASN.1 slices compile a grammar held as text in this repository and open no socket, device or service, the J1939 slice keeps every CAN frame inside one process on the virtual backend and the A2A slice keeps every JSON-RPC request inside one process on the ASGI transport with no socket. Linux Ubuntu CI installs native tools and verifies the downloaded headers against SHA-256 pins. No requirement for these packages is imposed on an OAIF consumer.

Install local test prerequisites on a supported Linux test machine using the repository workflow as the reference. For ONNX, provide an existing native runtime 1.21 (or the pinned `onnxruntime==1.21.0` wheel containing its native library), set `OAIF_ORT_INCLUDE` to the verified header directory, and optionally `OAIF_ORT_LIB` to the exact native library path. The test verifies SHA-256 `7783e9664bdb0b1b36145b5c8587dd1bc9a399aa000edf2e3dd03003cafc6882` of the upstream [MIT-licensed v1.21.0 header](https://github.com/microsoft/onnxruntime/blob/v1.21.0/include/onnxruntime/core/session/onnxruntime_c_api.h) (Git blob b2f3d95e00a88a348b4590fb16ff153cdfa10a29). It is downloaded for the test environment, not incorporated into OAIF. The source-authored fixed graph is constructed offline and never loads an arbitrary external model in this test. The complete CI's external package installation and runtime availability need actual CI confirmation.

```sh
python -m pip install -r requirements-verification.txt
# After provisioning the native libraries, Node.js and verified headers:
OAIF_ORT_INCLUDE=/your/verified/onnx-header-directory \
OAIF_ARROW_INCLUDE=/your/verified/arrow-header-root \
OAIF_FMI_INCLUDE=/your/verified/fmi-header-directory \
python -m unittest discover -s tests -v
```

The additional exact public [Arrow C header](https://github.com/apache/arrow/blob/apache-arrow-18.1.0/cpp/src/arrow/c/abi.h) and [FMI 3.0.2 headers](https://github.com/modelica/fmi-standard/tree/v3.0.2/headers) are downloaded only for tests; pins are recorded in the workflow and checked again by the tests. The official FlatBuffers Python SDK is pinned to 25.2.10; this campaign uses original OAIF schema text but does not invoke flatc. Linux frame fixtures use the platform's installed UAPI headers, not a physical bus. The example FMI modelDescription is illustrative and has not been XSD-validated.

Local test environment: Python 3.12.16; Node.js 24.24.0; GCC 14.2; Open MPI 5.0.7 (local two ranks; hwloc warned that sysfs topology is unavailable); NumPy 2.3.5; websockets 16.0; MCP 1.29.0 (the SDK emitted a field-definition warning, but resource requests passed); ONNX Runtime native 1.21 C API. Dev headers and SDKs for many other targets, real vehicle bus, qualified devices and full accelerator toolchains were not available. The OpenCL loader returned no platform in the local probe; that is not an accelerator qualification. The ONNX CPU test specifically does not demonstrate GPU inference.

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
