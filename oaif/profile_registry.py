"""The binding-slice profile registry: every executable profile's identity, as data in a leaf.

Why this module exists (OAIF-QA-007). ``oaif/catalog.py`` answers one question -- does the published
register describe exactly the profiles this candidate can execute, and under which exercise category
-- and it answers it from three tables: the wire slice's ``PROFILES``, the model slice's ``PROFILES``
and the native slice's ``PROFILES``, plus the ``PROFILE_VERSION`` those names are published under. It
never called into any of the three. It read name lists and technology strings off module-level dicts,
so importing ``wire``, ``models`` and ``native`` made the reporting layer depend on three execution
layers: an edit to an encoder, a projection or an SDK ceremony re-opened the catalogue's meaning
although the catalogue reads none of that behaviour.

The dependency direction this establishes.

    catalog.py  ------>  profile_registry.py  --+--> oaif.GRAMMAR_IDENTITY (the grammar authority)
    wire.py     -----/                          +--> contract.py      (fail, for the invariants below)
    models.py   -----/                          +--> (nothing else; the ONNX fetched-input record
                                                |     moved out of the package on 2026-12-23)
    native.py   -----/

The arrow reverses for the three execution modules: they bind their historic attribute names to the
tables declared here (``wire.PROFILES is profile_registry.WIRE_PROFILES``), so ``oaif.wire.PROFILES``
stays a valid path for every existing caller, schema cross-check and test while the data itself has
exactly one home. That is the reason a leaf breaks the coupling instead of relocating it: this module
imports no execution module -- not ``catalog``, not ``wire``, not ``models``, not ``native`` -- so an
edge pointing into it cannot close a cycle, and ``catalog`` states the registry invariant while
depending only on the stable abstraction ``oaif.contract`` plus this table.

What is deliberately not here. The identity primitives ``canonical`` and ``digest`` stay in
``oaif.contract``, which is where they were already shared from and where the register's digests are
computed. ``wire`` keeps ``parse_json``, its width model and its encoding derivation from
``schemas/wire-plan.schema.json``; ``models`` keeps ``declared_slices()`` (the per-row kind, family and
identifier shape rule that only the model projection dispatches on) and the family views built from
it; ``native`` keeps every SDK ceremony. This module owns no behaviour beyond the registry invariants
checked at the foot of the file -- the ones ``catalog`` relies on and that no single group table, or
the schema that enumerates one group, can see on its own.

``PROFILE_VERSION`` is derived from ``oaif.GRAMMAR_IDENTITY`` here exactly as ``wire.py`` derives it, so
the profile set keeps the grammar identity a released candidate speaks rather than the release number
itself, and no version literal is restated. The FlatBuffers release
and the ONNX Runtime series are held here for the same reason they were held beside the table: two
profile descriptions name them, and a description must not be able to outlive the record it reads.
"""
from . import GRAMMAR_IDENTITY as PROFILE_VERSION
from .contract import fail

FLATBUFFERS_SDK_VERSION = "25.2.10"
# Cut on 2026-12-23 under owner decision G-3: this leaf may not import the native lane, which
# left the package for tools/, and a load-time edge from the authoring registry into a
# hardware-facing record is the coupling the decision names. The series the description below
# publishes is stated here instead, exactly as it was derived: it was, and stays,
# the first two components of ONNXRUNTIME_SDK_INPUT["version"] in tools/native_pins.py. That is
# now two holders of one release, and the pair is gated here and not only in prose: tests/
# test_spec_claims.py:959 refuses a disagreement between THIS constant and the record's first two
# components, and :966 refuses a disagreement between this constant and the series of the onnxruntime
# row of requirements-verification.txt. tests/test_spec_claims.py:836 already refuses a disagreement
# between that row and ONNXRUNTIME_SDK_INPUT["version"] (1.32.0), and
# tests/test_environment_record.py pins the equivalent FlatBuffers row above. All three holders of the
# release therefore agree or the suite is red.
# Dated record of the open gap, kept because it is what the cut actually shipped: when owner decision
# G-3 landed on 2026-12-23 no test compared THIS constant to the record, and this comment said so
# rather than describing the split as closed -- "NO test yet compares THIS constant to the record,
# which is the gap owner decision G-3 leaves open on purpose rather than describing as closed. A
# reader must not infer from this comment that the series is pinned; adding that assertion is a named
# task in the quarantine brief, not an existing gate." That assertion landed the same day as
# test_onnx_runtime_series_leaf_agrees_with_both_holders, so the sentence above is history, not an
# instruction.
ONNXRUNTIME_SDK_SERIES = "1.32"

# The wire registry: profile -> (the member kind this slice may project, the technology the plan
# names). Moved verbatim out of oaif/wire.py, which re-exports it under its own name PROFILES.
WIRE_PROFILES = {
    "json_u32": ("data", "RFC 8259"),
    "xml_u32": ("data", "XML 1.0 fifth edition"),
    "cbor_u32": ("data", "RFC 8949"),
    "protobuf_u32": ("data", "Protocol Buffers proto2"),
    "msgpack_u32": ("data", "MessagePack specification"),
    "can_payload_u32_le": ("data", "Classical CAN payload; OAIF little-endian signal mapping"),
    "modbus_read_u32": ("read", "Modbus Application Protocol V1.1b3 response PDU"),
    "http_openapi_u32": ("read", "HTTP/1.1 + OpenAPI 3.1.1 + JSON"),
    "cloudevents_u32": ("event", "CloudEvents 1.0 structured JSON"),
    "tcp_u32_be": ("data", "RFC 9293 TCP + OAIF fixed four-octet big-endian framing"),
    "udp_u32_be": ("data", "RFC 768 UDP + OAIF four-octet big-endian datagram"),
    "websocket_json_u32": ("data", "RFC 6455 WebSocket text message + RFC 8259 JSON"),
    "avro_long_u32": ("data", "Apache Avro binary long constrained to uint32"),
    "mqtt_publish_u32": ("event", "MQTT 3.1.1 bounded QoS 0 PUBLISH packet"),
    "coap_read_u32": ("read", "RFC 7252 CoAP fixed synthetic JSON GET response"),
}

# The model slice table: profile -> (member kind, native-syntax family, whether the projected member
# name is written into that language as an identifier, technology prose). Moved verbatim out of
# oaif/models.py, which re-exports SLICES and FAMILIES and keeps declared_slices() as the guard on
# the row shape its own readers depend on. The published projection is the one catalog reads.
MODEL_SLICES={
    "vss_sensor_u32":("property","yaml",False,"COVESA VSS synthetic scalar sensor vspec"),
    "ifex_event_u32":("event","yaml",True,"COVESA IFEX core event IDL documented field subset"),
    "wot_property_u32":("property","json",False,"W3C WoT Thing Description 1.1"),
    "asyncapi_event_u32":("event","json",False,"AsyncAPI 3.0.0"),
    "dbc_signal_u32":("property","text",False,"DBC synthetic unsigned little-endian signal subset"),
    "omg_idl_property_u32":("property","text",True,"OMG IDL readonly unsigned long attribute"),
    "yang_leaf_u32":("property","text",False,"RFC 7950 YANG 1.1 config false unsigned leaf"),
    "wit_property_u32":("property","text",False,"WIT component-model uint32 read function signature"),
}
MODEL_FAMILIES=("yaml","json","text")
MODEL_PROFILES={name:(row[0],row[3]) for name,row in MODEL_SLICES.items()}

# The native registry: profile -> the technology prose the plan carries. Moved verbatim out of
# tools/native.py, which re-exports it as its own PROFILES. The two interpolated releases are the
# constants above, so a description tracks the pin it was measured from.
NATIVE_PROFILES={
    "c_abi_u32": "C ABI uint32_t pure observation transfer",
    "hdf5_u32": "HDF5 native one-element standard little-endian uint32 dataset",
    "dlpack_cpu_u32": "DLPack CPU one-element uint32 borrowed tensor",
    "mpi_openmpi_u32": "MPI uint32 two-rank Open MPI local exchange",
    "mcp_resource_u32": "MCP SDK read-only JSON resource via memory transport",
    "canfd_linux_abi_u32": "Linux SocketCAN native CAN FD fixture ABI (offline)",
    "canxl_linux_abi_u32": "Linux SocketCAN native CAN XL fixture ABI (offline)",
    "ethernet_local_abi_u32": "Linux Ethernet header local experimental offline buffer",
    "flatbuffers_table_u32": f"FlatBuffers {FLATBUFFERS_SDK_VERSION} single-field table SDK",
    "arrow_c_data_u32": "Arrow C data interface one-element non-null uint32",
    "fmi3_cs_u32": "FMI 3.0.2 limited Co-Simulation C ABI lifecycle fixture",
    "onnx_cpu_identity_u32": f"ONNX Runtime {ONNXRUNTIME_SDK_SERIES} CPU Identity opset 13 uint32 tensor",
    "parquet_column_u32": "Apache Parquet one-row uint32 column file roundtrip",
    "grpc_unary_u32": "gRPC unary request/response uint32 over local loopback",
    "zenoh_keyexpr_u32": "Eclipse Zenoh key-expression put with local loopback",
    "opcua_variable_u32": "OPC UA variable read/write over opc.tcp local loopback",
    "graphql_scalar_u32": "GraphQL execution of an OAIF canonical-decimal uint32 scalar",
    "mdf_channel_u32": "ASAM MDF 4 one-sample uint32 measurement channel roundtrip",
    "dds_rtps_u32": "OMG DDS writer/reader uint32 sample over CycloneDDS local RTPS loopback",
    "capnp_canonical_u32": "Cap'n Proto canonical and packed framing of one uint32 field",
    "quic_datagram_u32": "QUIC DATAGRAM frame echo over loopback with the pinned aioquic stack",
    "ocpp_j_data_u32": "OCPP-J DataTransfer call/result over a local WebSocket with schema validation",
    "canopen_sdo_u32": "CANopen SDO upload and download of one unsigned32 object over a local bus",
    "uds_isotp_u32": "ISO 14229 UDS read/write of one data identifier over the pinned can-isotp stack",
    "doip_uds_tcp_u32": "ISO 13400 DoIP diagnostic messages carrying one UDS read/write over loopback TCP",
    "lin_ldf_signal_u32": "LIN 32-bit array signal inside a review LDF parsed and coded by the pinned library",
    "reqif_attribute_u32": "OMG ReqIF document written and re-parsed by the pinned library with one uint32 attribute",
    "etsi_its_cam_uper_u32": "ETSI ITS CAM station identifier encoded by the pinned ASN.1 compiler in UPER and BER",
    "sae_j2735_bsm_uper_u32": "SAE J2735 BSM station identifier inside a CHOICE encoded by the pinned ASN.1 compiler",
    "j1939_tp_bam_u32": "SAE J1939-21 single-frame and broadcast multi-page transport between two in-process ECUs",
    "a2a_jsonrpc_u32": "A2A JSON-RPC agent-card discovery, message/send and tasks/get between the pinned client and server in one process",
    "amqp1_message_u32": "AMQP 1.0 data and AmqpValue message sections encoded and dissected by the pinned codec",
    "someip_message_u32": "AUTOSAR SOME/IP request header and payload encoded and dissected by the pinned message model",
    "ethercat_dlpdu_u32": "EtherCAT logical and physical addressing datagrams and their Ethernet frame encoded and dissected by the pinned message model",
    "ptp_v2_timing_u32": "IEEE 1588 PTPv2 Sync, Follow Up and Announce messages over the event port encoded and dissected by the pinned message model",
    "enip_tcp_cip_u32": "EtherNet/IP Register Session, Unregister Session and Send Unit Data CIP items over TCP encoded and dissected by the pinned encapsulation model",
    "profinet_dcp_rtc_u32": "PROFINET IO real-time cyclic frames and DCP identify, set and network-parameter blocks encoded and dissected by the pinned message model",
    "ble_att_u32": "Bluetooth low-energy attribute-protocol read, write, notification, blob, MTU-exchange and error PDUs inside host-controller acl frames, plus the security-manager pairing request, encoded and dissected by the pinned message model",
    "odx_dop_u32": "AUTOSAR ODX request parameters bound to a uint32 data object property, encoded and dissected by the pinned diagnostic object model through short-name and absolute references, positional layout, byte-order and width behaviour",
    "xcp_can_u32": "ASAM XCP measurement and download request framing, the checksum algorithm table, response dissection and the CAN transport identifier and filtering model, encoded and dissected by the pinned master model",
    "a2l_description_u32": "ASAM MCD-2 MC description parsed into measurement, characteristic, memory-segment and XCP protocol-layer tables by the pinned A2L model, re-serialised and parsed again",
    "ais140_packet_u32": "AIS-140 vehicle-tracking sentence framing, header tables, positional dissection and checksum helper carried by the pinned third-party parser",
    "tsn_8021q_frame_u32": "IEEE 802.1Q, 802.1ad and 802.1ah priority tags and the IEEE 802.1AB LLDP bridge TLVs, encoded and dissected by the pinned frame model",
    "matter_tlv_u32": "Matter cluster attribute TLV encoding, dissection and tag-width behaviour and the pinned cluster data model tables read through the generated model",
    "cuda_host_bindings_u32": "NVIDIA CUDA binding-layer copy descriptor, handle wrappers, error tables and PTX version map, encoded and dissected in-process with no CUDA library present",
    "rocm_host_bindings_u32": "AMD HIP binding-layer copy descriptor, pointer wrappers, result and version tables encoded and dissected in-process with no ROCm runtime installed",
    "ros2_cdr_u32": "ROS 2 interface definition parsed, CDR-encapsulated and dissected by the pinned rosbags typestore, with its sequences, alignment, conversions and RIHS-01 type hashes",
    "franca_idl_u32": "Franca IDL interface, type collection, enumeration and version-block model parsed by the pinned franca-idl parser",
    "osi_sensor_view_u32": "Open Simulation Interface shaped sensor view, ground-truth extensions, headers and detection records encoded, dissected and re-rendered by the pinned protobuf model",
    "openscenario_u32": "ASAM OpenSCENARIO 1.x scenario and its paired OpenDRIVE road authored through the pinned model, schema-validated and re-parsed with the observation carried as a document parameter",
}

# --- the registry views oaif/catalog.py reads --------------------------------------------------
# Insertion order is load-bearing, not cosmetic: oaif/vocabulary.py projects ``list(ALL_PROFILES)``
# and the per-group name lists into published schema blocks, so these are built by the same
# expressions catalog.py used, over the same group order, and yield the same sequences.
PROFILE_GROUPS: dict[str, dict[str, str] | dict[str, tuple[str, str]]] = {"WIRE":WIRE_PROFILES,"MODEL":MODEL_PROFILES,"NATIVE":NATIVE_PROFILES}
ALL_PROFILES={name:kind for kind,group in PROFILE_GROUPS.items() for name in group}
GROUP_SIZES={kind:len(group) for kind,group in PROFILE_GROUPS.items()}


def _registry_invariants():
    """Refuse a registry that is not the closed partition ``catalog`` reports over.

    Each check guards a published number, not a style preference. ``catalog.entries()`` flattens the
    groups into ``ALL_PROFILES`` and compares that against the register's executable rows, so a name
    carried by two groups is counted once in the union but twice in the group lengths, and the
    executable-coverage test would then be run against a set smaller than the register lists.
    ``summary()`` publishes each group's length as ``wire_slices``/``model_slices``/``native_slices``,
    so an empty group or a malformed row moves a published count instead of raising. The row shapes
    are checked because the two data groups project ``(kind, technology)`` pairs while the native
    group names one technology string, and ``entries`` reads the group label -- not the pair -- as a
    row's ``exercise_kind``.
    """
    if not PROFILE_GROUPS:
        fail("profile", "the profile registry declares no exercise group")
    for kind, group in PROFILE_GROUPS.items():
        if not group:
            fail("profile", f"the {kind} profile group declares no executable profile")
        for name, row in group.items():
            if not isinstance(name, str) or not name:
                fail("profile", f"{kind} carries an empty or non-string profile name")
            values = row if isinstance(row, tuple) else (row,)
            for value in values:
                if not isinstance(value, str) or not value:
                    fail("profile", f"{kind} profile {name} carries an empty technology field")
            if kind == "NATIVE":
                if isinstance(row, tuple):
                    fail("profile", f"NATIVE profile {name} names a pair where one technology string is read")
            elif len(row) != 2:
                fail("profile", f"{kind} profile {name} does not project a (kind, technology) pair")
    overlap = ((set(WIRE_PROFILES) & set(MODEL_PROFILES)) | (set(WIRE_PROFILES) & set(NATIVE_PROFILES))
               | (set(MODEL_PROFILES) & set(NATIVE_PROFILES)))
    if overlap:
        fail("profile", "a profile name is carried by two exercise groups: " + ", ".join(sorted(overlap)))
    if len(ALL_PROFILES) != sum(GROUP_SIZES.values()):
        fail("profile", "the flattened registry is not the sum of its three groups")


_registry_invariants()
