"""Native reference slices for exact, read-only uint32 observations.

These are deliberately bounded native API exercises, not a discovery/runtime
framework. Optional SDKs are imported only for the corresponding exercise.

This module is the facade over the technology families, not their implementation. The 50 slices live
in the ``tools/native_<technology>.py`` modules named in ``NATIVE_SLICES``; the plan ceremony they all
run lives in ``tools/native_ceremony.py``; what each measured lives in ``tools/native_evidence.py``.
Every name is still spelled the same way and reached as ``from tools.native import ...``; owner decision
G-3 (2026-12-23) took the lane out of the shipped package, so that import raises ModuleNotFoundError while ``oaif --native-plan`` is unchanged.

Four slices stay here, and each stay is a measured consequence of a gate that reads this file's
source text rather than its behaviour. ``dds_rtps_u32`` is the one leg that crosses the vendor-SDK
quarantine, and tests/test_release_gates.py:390 pins the function-local ``from oaif.dds_types import``
line to this module. ``cuda_host_bindings_u32``, ``rocm_host_bindings_u32`` and ``matter_tlv_u32``
carry the measured runtime-absence refusals that tests/test_binding_catalog.py:89 credits as
ABSENCE_REFUTED only from this module's syntax tree. Moving any of the four needs that gate moved
in the same commit; both reports say so, and neither was weakened to let the split land.
"""

from __future__ import annotations
from oaif.contract import fail
from oaif.wire import PROFILE_VERSION, checked_value

from tools.native_abi import (
    c_abi,
    dlpack_cpu,
    automotive_frame,
    fmi3_cs,
)
from tools.native_accelerator import (
    mpi_local_peer,
    onnx_identity_model,
    onnx_cpu,
)
from tools.native_bus import (
    canopen_sdo_u32,
    _LIN_LDF,
    lin_ldf_signal_u32,
    _J1939_SINGLE,
    _J1939_TP_CM,
    _J1939_TP_DT,
    _J1939_PGN,
    _j1939_node,
    _j1939_settle,
    j1939_tp_bam_u32,
)
from tools.native_ceremony import (
    EXCHANGE_SLICES,
    _FLATBUFFERS_SDK,
    _ONNXRUNTIME_SERIES,
    PROFILES,
    ENVIRONMENT,
    _loader_observation,
    plan,
    check_plan,
    _result,
    _exchange_slice,
    _loopback_port,
    _loopback_rebind,
    _LOOPBACK_REBIND_TRIES,
    _executor,
    BROKEN_PROBE,
    PROBE_REFUSALS,
    _probe_refusal_vocabulary,
    _refused,
    _SCAPY,
    _scapy_pinned,
    _quiet_model_log,
    _dissected_as_message,
)
from tools.native_column import (
    _hdf5,
    _ok,
    hdf5_roundtrip,
    arrow_c_data,
    parquet_column_u32,
    mdf_channel_u32,
)
from tools.native_description import (
    _REQIF_STAMP,
    reqif_attribute_u32,
    _FRANCA,
    _franca_idl_pinned,
    _franca_text,
    _franca_read,
    _franca_open,
    _franca_first,
    _franca_idl_exchange,
    franca_idl_u32,
)
from tools.native_device import (
    _ble_att_exchange,
    ble_att_u32,
)
from tools.native_diagnostics import (
    _UDS_DID,
    _uds_codec,
    _isotp_layer,
    _uds_reply,
    uds_isotp_u32,
    _DOIP_VEHICLE,
    _DOIP_TESTER,
    doip_uds_tcp_u32,
    _ODXTOOLS,
    _odxtools_pinned,
    _odx_document,
    _odx_param,
    _odx_request,
    _odx_exchange,
    odx_dop_u32,
)
from tools.native_evidence import (
    RECORDS,
    MEASURED,
    BLOCKED,
    _scalar,
    measured,
    blocked,
    observation,
    partitions,
    _clear,
)
from tools.native_industrial import (
    _ethercat_exchange,
    ethercat_dlpdu_u32,
    _ptp_exchange,
    ptp_v2_timing_u32,
    _enip_exchange,
    enip_tcp_cip_u32,
    _profinet_exchange,
    profinet_dcp_rtc_u32,
    _tsn_8021q_frame_exchange,
    tsn_8021q_frame_u32,
)
from tools.native_measurement import (
    _XCP,
    _pyxcp_pinned,
    _xcp_exchange,
    xcp_can_u32,
    _A2LMODEL,
    _a2lmodel_pinned,
    _A2L_ELEMENT_NAMES,
    _A2L_DICT_KEYS,
    _a2l_description_text,
    _a2l_description_exchange,
    a2l_description_u32,
)
from tools.native_middleware import (
    zenoh_keyexpr_u32,
    opcua_variable_u32,
    _UAMQP,
    _amqp_bytes,
    _amqp_exchange,
    amqp1_message_u32,
    _someip_message,
    _someip_exchange,
    someip_message_u32,
)
from tools.native_osi import (
    _OSI_TOOLS,
    _OSI_PROTOBUF,
    OSI_MINIMUM_PROTO,
    _osi_models_pinned,
    _osi_sensor_view_exchange,
    osi_sensor_view_u32,
)
from tools.native_pins import (
    ONNXRUNTIME_SDK_INPUT,
)
from tools.native_ros2 import (
    _ROS2,
    _ROS2_OBSERVATION,
    _ROS2_DEFINITIONS,
    _ROS2_WIDTHS,
    _ROS2_LIMITS,
    _ROS2_STORE_COUNTS,
    _ROS2_TIME_HASH,
    _ROS2_MARKER,
    _ROS2_MARKER_BE,
    _rosbags_pinned,
    _ros2_outcome,
    _ros2_cdr_exchange,
    ros2_cdr_u32,
)
from tools.native_rpc import (
    _mcp_server,
    mcp_resource,
    GRPC_PROTO,
    grpc_unary_u32,
    _canonical_decimal_scalar,
    graphql_scalar_u32,
    _A2A_SDK,
    _A2A_CARD_NAME,
    _A2A_RPC,
    _A2A_CARD_PATH,
    _A2A_HOST,
    _a2a_card,
    _a2a_executor,
    _a2a_transport,
    _a2a_artifacts,
    _a2a_exchange,
    _a2a_observation_exchange,
    a2a_jsonrpc_u32,
)
from tools.native_scenario import (
    _SCENARIOGEN,
    _scenariogeneration_pinned,
    _openscenario_exchange,
    openscenario_u32,
)
from tools.native_serialization import (
    flatbuffers_u32,
    CAPNP_SCHEMA,
    _CAPNP,
    _capnp_observations,
    capnp_canonical_u32,
)
from tools.native_transport import (
    _review_certificate,
    quic_datagram_u32,
    ocpp_j_data_u32,
)
from tools.native_v2x import (
    _ETSITS_ASN,
    _ETSITS_VECTORS,
    _J2735_ASN,
    _J2735_VECTORS,
    _asn_compile,
    etsi_its_cam_uper_u32,
    sae_j2735_bsm_uper_u32,
    _AIS140,
    _ais140_pinned,
    _AIS140_FIELDS,
    _AIS140_LABELS,
    _AIS140_HEALTH,
    _AIS140_LOGGING,
    _AIS140_LOGGING_LABELS,
    _AIS140_EXAMPLE,
    _AIS140_LENGTHS,
    _AIS140_CHECKSUMS,
    _ais140_sentence,
    _ais140_exchange,
    ais140_packet_u32,
)


def _release(entity):
    """Dispose one middleware entity, if this release of the binding offers a disposal call.

    The RTPS slice creates a participant, a topic, a writer and a reader per exchange, so the
    entities must not outlive the sample. A release without a disposal method still completed the
    exchange, and reporting that as a native refusal would make the slice measure the binding's
    API surface rather than the interchange, so the absence is tolerated and a raised disposal is
    not.
    """
    dispose=getattr(entity,"close",None)
    if dispose is not None:dispose()

def dds_rtps_u32(contract,p,value):
    """Publish and take one typed sample with a real DDS middleware on the host."""
    import time
    p=check_plan(contract,p,"dds_rtps_u32");n=checked_value(contract,p,value)
    from cyclonedds.domain import DomainParticipant
    from cyclonedds.pub import DataWriter
    from cyclonedds.sub import DataReader
    from cyclonedds.topic import Topic
    from oaif.dds_types import Observation
    created=[]
    try:
        # Each entity is recorded as it is built, so an exchange that fails part-way through
        # construction still releases whatever the middleware actually handed back.
        participant=DomainParticipant(0); created.append(participant)
        topic=Topic(participant,"OAIFObservation",Observation); created.append(topic)
        writer=DataWriter(participant,topic); created.append(writer)
        reader=DataReader(participant,topic); created.append(reader)
        writer.write(Observation(count=n))
        taken=[]
        for _ in range(250):
            # take() answers with a list, empty while the write is still in flight, so only a
            # non-empty result ends the wait; `is not None` would break on the first poll and
            # index nothing.
            taken=reader.take()
            if taken:break
            time.sleep(0.02)
        # The two refusals below keep their exact texts; the ledger records beside them so a reader
        # of measured_report() sees that this slice ran and what the middleware answered, rather than
        # a profile that looks like nobody touched it.
        if not taken:
            blocked("dds_rtps_u32","the CycloneDDS DataReader on the local RTPS loopback",
                    "a sample to take","the writer published and 250 polls over five seconds "
                    "returned nothing, so the interchange never delivered the observation")
            fail("native","DDS delivery did not complete")
        if int(taken[0].count)!=n:fail("native","DDS sample differs from the observation")
        measured("dds_rtps_u32","the CycloneDDS DataReader's own taken sample on the local loopback",n,
                 samples_taken=len(taken),entities_built=len(created),
                 sample_class=type(taken[0]).__name__,round_trip_count=int(taken[0].count))
        return _result(contract,p,int(taken[0].count))
    finally:
        # Reverse creation order: an entity is never released before something built on it.
        for entity in reversed(created):_release(entity)
_MATTER="2025.7.0"

def _chip_clusters_pinned():
    """Refuse any home-assistant-chip-clusters other than the pinned Matter cluster and TLV model."""
    import importlib.metadata as metadata
    found=metadata.version("home-assistant-chip-clusters")
    if found!=_MATTER:
        fail("native",f"home-assistant-chip-clusters {_MATTER} is the pinned Matter cluster and TLV model, found {found}")

def _matter_measured(label,got,want):
    """Pin one measured behaviour of the Matter model against the value observed for it."""
    if got!=want:
        fail("native",f"the pinned Matter model reports {label} as {got!r} rather than the measured {want!r}")

def _matter_outcome(action):
    """Return the refusal text of an action the pinned model was measured to reject."""
    try:
        return f"accepted as {action()!r}"
    except Exception as err:
        return f"{type(err).__name__}: {err}"

def _matter_import(name):
    """Import a module of the pinned distribution, refusing any that it does not ship."""
    import importlib
    return importlib.import_module(name)

def _matter_top_list(value):
    """Encode one anonymous array holding the value through the pinned codec."""
    from chip import tlv as m
    writer=m.TLVWriter();writer.put(None,[value]);return bytes(writer.encoding).hex()

def _matter_nested():
    """Encode a mapping under a context tag so the measured tag ordering is exercised."""
    from chip import tlv as m
    writer=m.TLVWriter();writer.startStructure(None);writer.put(5,{1:m.uint(2),9:m.uint(3)});writer.endContainer()
    return bytes(writer.encoding).hex()

def _matter_exchange(n):
    """Carry one observation through the pinned Matter TLV codec, its generated cluster model and its command and struct framing."""
    _chip_clusters_pinned()
    from chip import tlv as m
    from chip.clusters import Objects as O
    from chip.clusters import ClusterObjects as CO
    from chip.clusters.Types import NullValue
    from chip.ChipUtility import ChipUtility as CU
    def top(value):
        writer=m.TLVWriter();writer.put(None,value);return bytes(writer.encoding)
    def read(buf):
        return m.TLVReader(bytes(buf)).get()["Any"]
    def framed(tag,value):
        writer=m.TLVWriter();writer.startStructure(None);writer.put(tag,value);writer.endContainer()
        return bytes(writer.encoding)
    def loose(tag,value):
        writer=m.TLVWriter();writer.put(tag,value)
        return bytes(writer.encoding)
    def opened(tag,value):
        writer=m.TLVWriter();writer.startStructure(None);writer.put(tag,value)
        return bytes(writer.encoding)
    def arrayed(tag,value):
        writer=m.TLVWriter();writer.startArray(None);writer.put(tag,value)
        return bytes(writer.encoding)
    le=n.to_bytes(4,"little");big=n.to_bytes(4,"big")
    width=1 if n<=m.UINT8_MAX else (2 if n<=m.UINT16_MAX else 4)
    octets=le[:width]
    utype=4+(0 if width==1 else (1 if width==2 else 2))
    anon=bytes([utype])+octets
    swidth=1 if n<=m.INT8_MAX else (2 if n<=m.INT16_MAX else (4 if n<=m.INT32_MAX else 8))
    snibble={1:0,2:1,4:2,8:3}[swidth]
    signed=bytes([snibble])+n.to_bytes(swidth,"little")
    attr=O.GeneralCommissioning.Attributes.Breadcrumb
    cmd_cls=O.GeneralCommissioning.Commands.ArmFailSafe
    struct_cls=O.Descriptor.Structs.DeviceTypeStruct
    list_attr=O.Descriptor.Attributes.DeviceTypeList
    servers=O.Descriptor.Attributes.ServerList
    enum=O.OnOff.Enums.StartUpOnOffEnum
    nullable=O.OnOff.Attributes.StartUpOnOff
    _matter_measured("element type table size",len(m.ElementTypes),25)
    _matter_measured("tag control table size",len(m.TagControls),8)
    _matter_measured("tag control names",[m.TagControls[c] for c in (0,32,64,96,128,160,192,224)],
                     ["Anonymous","Context 1-byte","Common Profile 2-byte","Common Profile 4-byte",
                      "Implicit Profile 2-byte","Implicit Profile 4-byte","Fully Qualified 6-byte","Fully Qualified 8-byte"])
    _matter_measured("widest observation of the plan",m.UINT32_MAX,4294967295)
    _matter_measured("end of collection element",m.TLVEndOfContainer,24)
    _matter_measured("boolean element octets",(m.TLVBoolean_False,m.TLVBoolean_True),(8,9))
    _matter_measured("breadcrumb identity",(attr.cluster_id,attr.attribute_id),(48,0))
    buf=bytes(attr.ToTLV(None,m.uint(n)))
    _matter_measured("breadcrumb wire form",(buf.hex(),len(buf)),(anon.hex(),1+width))
    _matter_measured("breadcrumb control element",m.ElementTypes[buf[0]],f"Unsigned Integer {width}-byte value")
    back=attr.FromTLV(buf)
    _matter_measured("breadcrumb dissection",(int(back),type(back).__name__),(n,"uint"))
    _matter_measured("breadcrumb plain integer form",bytes(attr.ToTLV(None,n)),buf)
    _matter_measured("breadcrumb fractional input truncation",bytes(attr.ToTLV(None,float(n)+0.25)),buf)
    _matter_measured("breadcrumb sixty-four bit form",bytes(attr.ToTLV(None,m.uint(2**63))),b"\x07"+(2**63).to_bytes(8,"little"))
    _matter_measured("breadcrumb text refusal",_matter_outcome(lambda:attr.ToTLV(None,"OAIF")),
                     "ValueError: Field . expected <class 'chip.tlv.uint'>, but got <class 'str'>")
    _matter_measured("breadcrumb negative refusal",_matter_outcome(lambda:attr.ToTLV(None,-1)),
                     "ValueError: Field . expected <class 'chip.tlv.uint'>, but got <class 'int'>")
    _matter_measured("breadcrumb null refusal",_matter_outcome(lambda:attr.ToTLV(None,NullValue)),
                     "ValueError: Field . was not nullable, but got a null")
    _matter_measured("breadcrumb absent refusal",_matter_outcome(lambda:attr.ToTLV(None,None)),
                     "ValueError: Field . was not optional, but encountered None")
    _matter_measured("breadcrumb oversized refusal",_matter_outcome(lambda:attr.ToTLV(None,m.uint(2**64))),
                     "ValueError: Integer value out of range")
    _matter_measured("negative unsigned wrapper refusal",_matter_outcome(lambda:m.uint(-1)),
                     "TypeError: expecting positive value, got negative value of -1 instead")
    _matter_measured("signed wire form of the same observation",(signed.hex(),len(signed)),(f"{snibble:02x}"+n.to_bytes(swidth,"little").hex(),1+swidth))
    _matter_measured("signed control element",m.ElementTypes[signed[0]],f"Signed Integer {swidth}-byte value")
    _matter_measured("signed and unsigned framings differ",signed[0]!=buf[0],True)
    struct=framed(1,m.uint(n))
    _matter_measured("structure framing",(struct.hex(),len(struct)),("15"+f"{0x20+utype:02x}01"+octets.hex()+"18",4+width))
    _matter_measured("structure dissection",read(struct),{1:n})
    _matter_measured("structure control names",[m.TagControls[struct[1]&0xE0],m.ElementTypes[struct[1]&0x1F]],["Context 1-byte",f"Unsigned Integer {width}-byte value"])
    _matter_measured("anonymous tag inside a structure",_matter_outcome(lambda:opened(None,m.uint(n))),
                     "ValueError: Attempt to encode anonymous tag within TLV structure")
    _matter_measured("array framing",_matter_top_list(m.uint(n)),"16"+anon.hex()+"18")
    _matter_measured("array dissection",read(bytes.fromhex("16"+anon.hex()+"18")),[n])
    _matter_measured("array length",len(bytes.fromhex("16"+anon.hex()+"18")),3+width)
    _matter_measured("nested dictionary tag order",_matter_nested(),"1535052401022409031818")
    _matter_measured("context tag outside a container",_matter_outcome(lambda:loose(1,m.uint(n))),
                     "ValueError: Attempt to encode context-specific TLV tag at top level")
    _matter_measured("context tag above one octet",_matter_outcome(lambda:opened(256,m.uint(n))),
                     "ValueError: Context-specific TLV tag number out of range")
    _matter_measured("negative context tag",_matter_outcome(lambda:opened(-1,m.uint(n))),
                     "ValueError: Context-specific TLV tag number out of range")
    _matter_measured("context tag inside an array",_matter_outcome(lambda:arrayed(1,m.uint(n))),
                     "ValueError: Attempt to encode context-specific tag within TLV array")
    _matter_measured("profile tag inside an array",_matter_outcome(lambda:arrayed((0,1),m.uint(n))),
                     "ValueError: Attempt to encode profile-specific tag within TLV array")
    _matter_measured("profile tag beyond one octet",_matter_outcome(lambda:opened((0,2**32),m.uint(n))),
                     "ValueError: TLV tag number out of range")
    _matter_measured("profile identifier beyond one octet",_matter_outcome(lambda:opened((2**32,1),m.uint(n))),
                     "ValueError: TLV profile id value out of range")
    _matter_measured("unsupported container type",_matter_outcome(lambda:m.TLVWriter().startContainer(None,0x04)),
                     "ValueError: Invalid TLV container type")
    _matter_measured("unsupported python value",_matter_outcome(lambda:m.TLVWriter().put(None,object())),
                     "ValueError: Attempt to TLV encode unsupported value")
    _matter_measured("truncated value octets",_matter_outcome(lambda:read(buf[:-1])),
                     f"error: unpack requires a buffer of {width} bytes")
    _matter_measured("empty reader",m.TLVReader(b"").get(),{})
    _matter_measured("sort key of an anonymous tag",m.tlvTagToSortKey(None),-1)
    _matter_measured("sort key of a context tag",m.tlvTagToSortKey(5),5)
    _matter_measured("sort key of a profile pair",m.tlvTagToSortKey((0,5)),8589934597)
    _matter_measured("sort key of an anonymous profile pair",m.tlvTagToSortKey((None,5)),4294967301)
    _matter_measured("sort key of a fully qualified pair",m.tlvTagToSortKey((0x235A0000,5)),2547348547821371397)
    _matter_measured("sort key of a text tag",_matter_outcome(lambda:m.tlvTagToSortKey("x")),"ValueError: Invalid TLV tag")
    _matter_measured("text string framing",top("OAIF").hex(),"0c044f414946")
    _matter_measured("byte string framing",top(b"\xde\xad").hex(),"1002dead")
    _matter_measured("boolean framings",(top(True).hex(),top(False).hex()),("09","08"))
    _matter_measured("null framing",top(None).hex(),"14")
    _matter_measured("single precision loss on the wire",read(top(m.float32(2**24+1))),16777216.0)
    _matter_measured("cluster registry size",len(CO.ALL_CLUSTERS),140)
    _matter_measured("attribute registry size",len(CO.ALL_ATTRIBUTES),140)
    _matter_measured("total qualified attributes",sum(len(a) for a in CO.ALL_ATTRIBUTES.values()),1854)
    _matter_measured("clusters with accepted commands",len(CO.ALL_ACCEPTED_COMMANDS),90)
    _matter_measured("total accepted commands",sum(len(c) for c in CO.ALL_ACCEPTED_COMMANDS.values()),380)
    _matter_measured("total generated commands",sum(len(c) for c in CO.ALL_GENERATED_COMMANDS.values()),113)
    _matter_measured("total events",sum(len(e) for e in CO.ALL_EVENTS.values()),126)
    _matter_measured("reviewed cluster identifiers",{c.__name__:cid for cid,c in CO.ALL_CLUSTERS.items()
                     if c.__name__ in ("OnOff","LevelControl","Descriptor","BasicInformation","GeneralCommissioning",
                                        "NetworkCommissioning","AdministratorCommissioning","OperationalCredentials")},
                     {"OnOff":6,"LevelControl":8,"Descriptor":29,"BasicInformation":40,"GeneralCommissioning":48,
                      "NetworkCommissioning":49,"AdministratorCommissioning":60,"OperationalCredentials":62})
    _matter_measured("general commissioning accepted commands",{i:c.__name__ for i,c in CO.ALL_ACCEPTED_COMMANDS[48].items()},
                     {0:"ArmFailSafe",2:"SetRegulatoryConfig",4:"CommissioningComplete",6:"SetTCAcknowledgements"})
    _matter_measured("general commissioning generated commands",{i:c.__name__ for i,c in CO.ALL_GENERATED_COMMANDS[48].items()},
                     {1:"ArmFailSafeResponse",3:"SetRegulatoryConfigResponse",5:"CommissioningCompleteResponse",7:"SetTCAcknowledgementsResponse"})
    _matter_measured("descriptor attribute identifiers",sorted(CO.ALL_ATTRIBUTES[29]),[0,1,2,3,4,5,65528,65529,65531,65532,65533])
    _matter_measured("on off attribute identifiers",sorted(CO.ALL_ATTRIBUTES[6]),[0,16384,16385,16386,16387,65528,65529,65531,65532,65533])
    cmd=cmd_cls(expiryLengthSeconds=m.uint(60),breadcrumb=m.uint(n))
    cbuf=bytes(cmd.ToTLV())
    _matter_measured("failsafe command framing",(cbuf.hex(),len(cbuf)),("1524003c"+f"{0x20+utype:02x}01"+octets.hex()+"18",7+width))
    _matter_measured("failsafe command dissection",(int(cmd_cls.FromTLV(cbuf).breadcrumb),int(cmd_cls.FromTLV(cbuf).expiryLengthSeconds),
                     cmd.response_type,cmd.cluster_id,cmd.command_id,cmd.is_client),(n,60,"ArmFailSafeResponse",48,0,True))
    _matter_measured("failsafe command defaults",bytes(cmd_cls().ToTLV()),b"\x15\x24\x00\x00\x24\x01\x00\x18")
    _matter_measured("failsafe command mapping",__import__("dataclasses").asdict(cmd),{"expiryLengthSeconds":60,"breadcrumb":n})
    _matter_measured("failsafe command typed mapping",(lambda c:(int(c.breadcrumb),type(c.breadcrumb).__name__))(cmd_cls.FromDict({"expiryLengthSeconds":m.uint(1),"breadcrumb":m.uint(n)})),(n,"uint"))
    _matter_measured("failsafe command plain mapping",_matter_outcome(lambda:cmd_cls.FromDict({"expiryLengthSeconds":1,"breadcrumb":1})),
                     'WrongTypeError: wrong value type for field "expiryLengthSeconds" - should be "uint" instead of value "1" of type "int"')
    _matter_measured("failsafe command unknown field",_matter_outcome(lambda:cmd_cls(nope=1)),
                     "TypeError: GeneralCommissioning.Commands.ArmFailSafe.__init__() got an unexpected keyword argument 'nope'")
    _matter_measured("timed invoke flag of an unsolicited command",cmd_cls.must_use_timed_invoke,False)
    _matter_measured("timed invoke flag of a commissioning window",O.AdministratorCommissioning.Commands.OpenCommissioningWindow.must_use_timed_invoke,True)
    sobj=struct_cls(deviceType=m.uint(n),revision=m.uint(2))
    sbuf=bytes(sobj.ToTLV())
    _matter_measured("device type struct framing",(sbuf.hex(),len(sbuf)),("15"+f"{0x20+utype:02x}00"+octets.hex()+"24010218",7+width))
    _matter_measured("device type struct dissection",(int(struct_cls.FromTLV(sbuf).deviceType),int(struct_cls.FromTLV(sbuf).revision)),(n,2))
    _matter_measured("device type struct field labels",[f.Label for f in struct_cls.descriptor.Fields],["deviceType","revision"])
    _matter_measured("device type struct tag lookup",(struct_cls.descriptor.GetFieldByTag(0).Label,struct_cls.descriptor.GetFieldByTag(99),
                     struct_cls.descriptor.GetFieldByLabel("revision").Tag),("deviceType",None,1))
    _matter_measured("device type struct mapping",dict(struct_cls.descriptor.TLVToDict(sbuf)),{"deviceType":n,"revision":2})
    _matter_measured("device type struct unknown field",_matter_outcome(lambda:struct_cls(deviceType=m.uint(1),revision=m.uint(1),nope=1)),
                     "TypeError: Descriptor.Structs.DeviceTypeStruct.__init__() got an unexpected keyword argument 'nope'")
    _matter_measured("device type struct plain mapping",_matter_outcome(lambda:struct_cls.FromDict({"deviceType":n,"revision":1})),
                     f'WrongTypeError: wrong value type for field "deviceType" - should be "uint" instead of value "{n}" of type "int"')
    lbuf=bytes(list_attr.ToTLV(None,[struct_cls(deviceType=m.uint(n),revision=m.uint(1))]))
    _matter_measured("device type list framing",(lbuf.hex(),len(lbuf)),("1615"+f"{0x20+utype:02x}00"+octets.hex()+"2401011818",9+width))
    _matter_measured("device type list dissection",int(list_attr.FromTLV(lbuf)[0].deviceType),n)
    vbuf=bytes(servers.ToTLV(None,[m.uint(n)]))
    _matter_measured("server list framing",(vbuf.hex(),len(vbuf)),("16"+anon.hex()+"18",3+width))
    _matter_measured("server list dissection",[int(v) for v in servers.FromTLV(vbuf)],[n])
    _matter_measured("start up on off members",{e.name:int(e) for e in enum},{"kOff":0,"kOn":1,"kToggle":2,"kUnknownEnumValue":3})
    _matter_measured("start up on off base classes",[c.__name__ for c in enum.__mro__[:3]],["StartUpOnOffEnum","MatterIntEnum","IntEnum"])
    _matter_measured("out of range enumeration remap",(enum(n).name,int(enum(n))),
                     (({0:"kOff",1:"kOn",2:"kToggle"}.get(n,"kUnknownEnumValue")),{0:0,1:1,2:2}.get(n,3)))
    _matter_measured("enumeration through a nullable attribute",(nullable.ToTLV(None,enum.kToggle).hex(),nullable.ToTLV(None,None).hex(),nullable.ToTLV(None,NullValue).hex()),
                     ("0402","","14"))
    _matter_measured("nullable null dissection",repr(nullable.FromTLV(b"\x14")),"Null")
    _matter_measured("enumeration round trip",(nullable.FromTLV(b"\x04\x02").name,repr(nullable.FromTLV(b"\x04\x02"))),("kToggle","<StartUpOnOffEnum.kToggle: 2>"))
    for cluster in (O.OnOff,O.Descriptor,O.GeneralCommissioning,O.LevelControl):
        _matter_measured(f"whole cluster encoding for {cluster.__name__}",_matter_outcome(lambda c=cluster:c().ToTLV()),
                         "ValueError: Context-specific TLV tag number out of range")
    _matter_measured("widest field tag of a reviewed cluster",max(f.Tag for f in O.OnOff.descriptor.Fields),65533)
    _matter_measured("little endian hex helper",CU.ByteArrayToHex(bytearray(le)),le.hex())
    _matter_measured("big endian hex helper",CU.Hexlify(bytearray(big)),big.hex())
    _matter_measured("all zero helper",(CU.IsByteArrayAllZeros(bytearray(4)),CU.IsByteArrayAllZeros(bytearray(le))),(True,n==0))
    _matter_measured("transport cluster module absent",_matter_outcome(lambda:_matter_import("chip.clusters.CHIPClusters")),
                     "ImportError: cannot import name 'exceptions' from 'chip' (unknown location)")
    _matter_measured("model self test fixtures absent",_matter_outcome(lambda:_matter_import("chip.clusters.TestObjects")),
                     "AttributeError: type object 'Off' has no attribute 'is_client'")
    _matter_measured("attribute path module absent",_matter_outcome(lambda:_matter_import("chip.clusters.Attribute")),
                     "ModuleNotFoundError: No module named 'chip.clusters.Attribute'")
    _matter_measured("interaction module absent",_matter_outcome(lambda:_matter_import("chip.interaction_manager")),
                     "ModuleNotFoundError: No module named 'chip.interaction_manager'")
    measured("matter_tlv_u32","the pinned Matter TLV codec's own framing of the breadcrumb attribute",n,
             element_table=len(m.ElementTypes),tag_controls=len(m.TagControls),
             control_element=buf[0],wire_octets=len(buf),end_of_container=m.TLVEndOfContainer,
             cluster_id=int(attr.cluster_id),attribute_id=int(attr.attribute_id),
             command_wire_octets=len(cbuf),struct_wire_octets=len(sbuf))

def matter_tlv_u32(contract,p,value):
    """Encode and dissect one observation with the pinned Matter TLV codec and its generated cluster model."""
    return _exchange_slice(contract,p,value,"matter_tlv_u32")
_CUDA_BINDINGS="13.5.1"
_CUDA_DRIVER_REFUSAL='DynamicLibNotFoundError: "cuda" is an NVIDIA driver library and can only be found via system search. Ensure the NVIDIA display driver is installed.'
_CUDA_COMPILER_REFUSAL='DynamicLibNotFoundError: Failure finding "libnvrtc.so.13 or libnvrtc.so.12": No such file: libnvrtc.so.13 or libnvrtc.so.12, No such file: libnvrtc.so.13 or libnvrtc.so.12\n'

def _cuda_bindings_pinned():
    """Refuse any cuda-bindings other than the pinned NVIDIA CUDA binding layer."""
    import importlib.metadata as metadata
    found=metadata.version("cuda-bindings")
    if found!=_CUDA_BINDINGS:
        fail("native",f"cuda-bindings {_CUDA_BINDINGS} is the pinned NVIDIA CUDA binding layer, found {found}")

def _cuda_reported(action):
    """Record how the pinned layer answered; fail() is never called from inside this handler."""
    try:
        return f"accepted as {action()!r}"
    except Exception as err:
        return f"{type(err).__name__}: {err}"

def _cuda_host_bindings_exchange(n):
    """Carry one observation through the pinned CUDA binding layer's host-side descriptor, handle, error and version tables and record how every device-facing entry point refuses with no CUDA library loaded."""
    _cuda_bindings_pinned()
    import ctypes as C
    from cuda.bindings import driver as dv,nvrtc as nv,runtime as rt,utils as cu
    eight=n.to_bytes(8,"little")
    loader=_loader_observation("cuda_host_bindings_u32",("cudart","cuda"))
    for label,action in (("cuInit",lambda:dv.cuInit(0)),("cuMemAlloc",lambda:dv.cuMemAlloc(16)),
                         ("cuStreamSynchronize",lambda:dv.cuStreamSynchronize(dv.CUstream(n))),
                         ("cuMemcpyHtoD",lambda:dv.cuMemcpyHtoD(dv.CUdeviceptr(n),0,4)),
                         ("cuLaunchKernel",lambda:dv.cuLaunchKernel(dv.CUfunction(n),1,1,1,1,1,1,0,dv.CUstream(n),0,0)),
                         ("cuGetErrorName",lambda:dv.cuGetErrorName(dv.CUresult.CUDA_ERROR_NO_DEVICE))):
        got=_cuda_reported(action)
        if got!=_CUDA_DRIVER_REFUSAL:
            fail("native",f"the driver entry point {label} now reports {got!r} rather than the reviewed missing-driver refusal, so the measured evidence that no device was reached changed; {loader}")
    compiler=_cuda_reported(nv.nvrtcVersion)
    if compiler!=_CUDA_COMPILER_REFUSAL:
        fail("native",f"the compiler entry point now reports {compiler!r} rather than the reviewed soname search text, whose final clause repeats itself")
    count=rt.cudaGetDeviceCount()
    if int(count[0])!=35 or count[1] is not None:
        fail("native",f"the runtime device count now reports {count!r} rather than error thirty-five with no value, so the layer no longer answers from its own table")
    for label,action in (("cudaMalloc",lambda:rt.cudaMalloc(16)),
                         ("cudaDeviceSynchronize",rt.cudaDeviceSynchronize),("cudaDeviceReset",rt.cudaDeviceReset),
                         ("cudaGetLastError",rt.cudaGetLastError)):
        err=action()[0]
        if int(err)!=35 or err.name!="cudaErrorInsufficientDriver":
            fail("native",f"the runtime entry point {label} now answers {err!r} rather than the reviewed insufficient-driver result")
    if n<2**31:
        ordinal=rt.cudaSetDevice(n)
        if int(ordinal[0])!=35:
            fail("native",f"selecting the observation as a device ordinal now answers {ordinal!r} rather than the reviewed insufficient-driver result")
    else:
        refused=_cuda_reported(lambda:rt.cudaSetDevice(n))
        if refused!="OverflowError: value too large to convert to int":
            fail("native",f"selecting an observation above the signed ceiling as a device ordinal now reports {refused!r}; the reviewed setter takes a signed integer, so it refuses by conversion rather than by table")
    driver_version=rt.cudaDriverGetVersion()
    if int(driver_version[0])!=0 or driver_version[1]!=0:
        fail("native",f"the driver-version query now reports {driver_version!r}; the reviewed answer is success with version zero, which is what the layer gives when no CUDA runtime is present to answer it")
    if int(rt.cudaGetLastError()[0])!=35 or int(rt.cudaGetLastError()[0])!=35:
        fail("native","the last-error accessor no longer repeats the insufficient-driver result on a second read; a real runtime clears the sticky error, so the reviewed no-library behaviour changed")
    m=dv.CUDA_MEMCPY2D()
    ptr=m.getPtr()
    if ptr==0 or ptr!=m.getPtr() or dv.CUDA_MEMCPY2D().getPtr()==ptr:
        fail("native",f"the copy descriptor no longer owns a stable distinct buffer; the measured pointers are {ptr} and {m.getPtr()}")
    if C.string_at(ptr,16)!=bytes(16):
        fail("native",f"a freshly built copy descriptor starts as {C.string_at(ptr,16).hex()!r} rather than sixteen zero octets")
    m.srcXInBytes=n
    if m.srcXInBytes!=n or C.string_at(ptr,8)!=eight:
        fail("native",f"the observation in the source-offset field reads back {m.srcXInBytes} and the first eight octets are {C.string_at(ptr,8).hex()!r}, not the observation as eight little-endian octets")
    m.srcY=n
    if C.string_at(ptr+8,8)!=eight:
        fail("native",f"the observation in the source-line field is not at octets eight to sixteen but {C.string_at(ptr+8,8).hex()!r}")
    fresh=_cuda_reported(lambda:dv.CUDA_MEMCPY2D().srcMemoryType)
    if fresh!="ValueError: 0 is not a valid CUmemorytype":
        fail("native",f"a freshly built descriptor's memory type now reports {fresh!r}; the reviewed model cannot name its own zero default because the enum has no zero member")
    m.srcMemoryType=dv.CUmemorytype.CU_MEMORYTYPE_HOST
    if int(m.srcMemoryType)!=1 or C.string_at(ptr+16,4)!=b"\x01\x00\x00\x00" or C.string_at(ptr+20,4)!=bytes(4):
        fail("native",f"the host memory type is stored as {C.string_at(ptr+16,8).hex()!r} rather than a one value in four octets at sixteen followed by four reserved octets")
    m.dstDevice=n
    if int(m.dstDevice)!=n or repr(m.dstDevice)!=f"<CUdeviceptr {n}>" or C.string_at(ptr+88,8)!=eight:
        fail("native",f"the observation in the destination device field is not at octets eighty-eight to ninety-six but {C.string_at(ptr+88,8).hex()!r}")
    m.WidthInBytes=n
    m.Height=n
    if C.string_at(ptr+112,16)!=eight+eight:
        fail("native",f"the width and height fields hold {C.string_at(ptr+112,16).hex()!r} rather than the observation twice as eight little-endian octets")
    if m.WidthInBytes!=n or m.Height!=n:
        fail("native","the width and height fields no longer read back the observation they were given")
    for field,value,answer in (("WidthInBytes",-5,"OverflowError: can't convert negative value to size_t"),
                               ("WidthInBytes","x","TypeError: an integer is required"),
                               ("WidthInBytes",2**64,"OverflowError: Python int too large to convert to C unsigned long"),
                               ("srcMemoryType","x","ValueError: invalid literal for int() with base 10: 'x'")):
        got=_cuda_reported(lambda field=field,value=value:setattr(m,field,value))
        if got!=answer:
            fail("native",f"assigning {value!r} to the descriptor's {field} field now reports {got!r} rather than the reviewed {answer!r}")
    stored=_cuda_reported(lambda:setattr(m,"srcMemoryType",99))
    named=_cuda_reported(lambda:m.srcMemoryType)
    if stored!="accepted as None" or named!="ValueError: 99 is not a valid CUmemorytype":
        fail("native",f"an unlisted memory-type value is now caught at set time ({stored!r}) or not caught at all ({named!r}); the reviewed layer stores it silently and refuses only when the field is read")
    m.srcMemoryType=dv.CUmemorytype.CU_MEMORYTYPE_HOST
    m.WidthInBytes=2**63
    if m.WidthInBytes!=2**63:
        fail("native",f"a width of two to the sixty-third power is no longer stored as itself; it reads {m.WidthInBytes}")
    stream=dv.CUstream(n)
    context=dv.CUcontext(n)
    pointer=dv.CUdeviceptr(n)
    if n<2**31:
        dev=dv.CUdevice(n)
        if int(dev)!=n or repr(dev)!=f"<CUdevice {n}>":
            fail("native",f"the device wrapper for the observation reports {repr(dev)} with value {int(dev)} rather than the decimal form of the observation")
        if dev==dv.CUdevice(n) or len({dv.CUdevice(n),dv.CUdevice(n)})!=2:
            fail("native","the device wrapper now compares by value; the reviewed layer gives it identity semantics, so two wrappers for the same observation stay distinct")
    else:
        over=_cuda_reported(lambda:dv.CUdevice(n))
        if over!="OverflowError: value too large to convert to int":
            fail("native",f"the signed device wrapper now answers an observation above the signed ceiling with {over!r}; the reviewed refusal is a conversion overflow naming int, not the C long wording the wider values draw")
        dev=None
    for handle,literal in ((stream,"CUstream"),(context,"CUcontext"),(dv.CUevent(n),"CUevent")):
        if int(handle)!=n or repr(handle)!=f"<{literal} {n:#x}>":
            fail("native",f"the {literal} wrapper for the observation reports {repr(handle)} rather than the hexadecimal form of the observation")
        if not handle==getattr(dv,literal)(n) or len({handle,getattr(dv,literal)(n)})!=1:
            fail("native",f"the {literal} wrapper no longer compares and hashes by value, so the reviewed handle value semantics changed")
    if int(pointer)!=n or repr(pointer)!=f"<CUdeviceptr {n}>":
        fail("native",f"the device-pointer wrapper reports {repr(pointer)} rather than the decimal form of the observation, which the reviewed layer keeps for this kind alone")
    small=dv.CUdevice(1) if dev is None else dev
    if stream==context or stream==pointer or stream==small or context==pointer:
        fail("native","wrappers of different handle kinds for the same observation now compare equal; the reviewed layer keeps the kinds apart")
    signed=dv.CUdevice(-1)
    if int(signed)!=-1 or repr(signed)!="<CUdevice -1>" or signed==dv.CUdevice(-1):
        fail("native","the signed device wrapper no longer accepts a negative value as itself; the reviewed layer takes a signed integer where every other handle refuses one")
    for label,action,answer in (
            ("dv.CUdevice(2**64)",lambda:dv.CUdevice(2**64),
            "OverflowError: Python int too large to convert to C long"),
            ("dv.CUstream(-1)",lambda:dv.CUstream(-1),
            "OverflowError: can't convert negative value to unsigned PY_LONG_LONG"),
            ("dv.CUstream(2**64)",lambda:dv.CUstream(2**64),
            "OverflowError: Python int too large to convert to C unsigned long"),
            ("dv.CUdeviceptr(-1)",lambda:dv.CUdeviceptr(-1),
            "OverflowError: can't convert negative value to unsigned PY_LONG_LONG"),
            ("dv.CUdevice(None)",lambda:dv.CUdevice(None),"TypeError: an integer is required"),
            ("dv.CUstream('x')",lambda:dv.CUstream('x'),"TypeError: an integer is required")):
        got=_cuda_reported(action)
        if got!=answer:
            fail("native",f"{label} now reports {got!r} rather than the reviewed {answer!r}")
    for value,literal in ((dv.CUdevice(1.5),"CUdevice"),(dv.CUstream(1.5),"CUstream"),(dv.CUdeviceptr(1.5),"CUdeviceptr")):
        if int(value)!=1:
            fail("native",f"the {literal} wrapper no longer truncates a fractional value to one; it reports {int(value)}")
    if cu.get_cuda_native_handle(stream)!=n or cu.get_cuda_native_handle(rt.cudaStream_t(n))!=n:
        fail("native","the native-handle helper no longer returns the observation from a stream wrapper, so the reviewed unwrapping changed")
    for refused in (small,pointer,n,None,b"x"):
        got=_cuda_reported(lambda refused=refused:cu.get_cuda_native_handle(refused))
        if not got.startswith("TypeError: Unknown type: <class '"):
            fail("native",f"unwrapping {refused!r} now reports {got!r} rather than the reviewed unknown-type refusal")
    if _cuda_reported(lambda:cu.get_cuda_native_handle(small))!="TypeError: Unknown type: <class 'cuda.bindings.driver.CUdevice'>":
        fail("native","the helper no longer names the device wrapper class in its refusal, so the reviewed unknown-type text drifted")
    for code,name,text in ((0,b"cudaSuccess",b"no error"),(1,b"cudaErrorInvalidValue",b"invalid argument"),
                           (35,b"cudaErrorInsufficientDriver",b"CUDA driver version is insufficient for CUDA runtime version"),
                           (100,b"cudaErrorNoDevice",b"no CUDA-capable device is detected"),
                           (101,b"cudaErrorInvalidDevice",b"invalid device ordinal"),
                           (4242,b"unrecognized error code",b"unrecognized error code"),
                           (4294967295,b"unrecognized error code",b"unrecognized error code")):
        named=rt.cudaGetErrorName(code)
        described=rt.cudaGetErrorString(code)
        if int(named[0])!=0 or named[1]!=name or int(described[0])!=0 or described[1]!=text:
            fail("native",f"error code {code} now names {named[1]!r} and describes {described[1]!r} rather than the reviewed {name!r} and {text!r}")
    for label,action,answer in (("rt.cudaGetErrorName(-1)",lambda:rt.cudaGetErrorName(-1),"OverflowError: value too large to convert to enum cudaError"),
            ("rt.cudaGetErrorName('nope')",lambda:rt.cudaGetErrorName('nope'),"ValueError: invalid literal for int() with base 10: 'nope'"),
            ("dv.CUresult(35)",lambda:dv.CUresult(35),"ValueError: 35 is not a valid CUresult"),
            ("dv.CUresult(-1)",lambda:dv.CUresult(-1),"ValueError: -1 is not a valid CUresult"),
            ("rt.cudaError_t(999999)",lambda:rt.cudaError_t(999999),"ValueError: 999999 is not a valid cudaError_t"),
            ("rt.cudaError_t('x')",lambda:rt.cudaError_t('x'),"ValueError: x is not a valid cudaError_t"),
            ("dv.CUmemorytype(9)",lambda:dv.CUmemorytype(9),"ValueError: 9 is not a valid CUmemorytype")):
        got=_cuda_reported(action)
        if got!=answer:
            fail("native",f"{label} now reports {got!r} rather than the reviewed {answer!r}")
    if int(rt.cudaError_t(35))!=35 or rt.cudaError_t(35).name!="cudaErrorInsufficientDriver":
        fail("native","the runtime error table no longer resolves thirty-five to the insufficient-driver member")
    if dv.CUresult(400).name!="CUDA_ERROR_INVALID_HANDLE" or int(dv.CUresult(1))!=1:
        fail("native","the driver result table no longer resolves one and four hundred to the reviewed members")
    if len([a for a in dir(rt.cudaError_t) if a.startswith("cuda")])!=139:
        fail("native",f"the runtime error table now holds {len([a for a in dir(rt.cudaError_t) if a.startswith('cuda')])} named members rather than the reviewed one hundred and thirty-nine")
    if len([a for a in dir(dv.CUresult) if a.startswith("CUDA_")])!=106:
        fail("native",f"the driver result table now holds {len([a for a in dir(dv.CUresult) if a.startswith('CUDA_')])} named members rather than the reviewed one hundred and six")
    if len([a for a in dir(dv) if not a.startswith("_")])!=1078 or len([a for a in dir(rt) if not a.startswith("_")])!=698:
        fail("native",f"the pinned modules now publish {len([a for a in dir(dv) if not a.startswith('_')])} and {len([a for a in dir(rt) if not a.startswith('_')])} public names rather than the reviewed one thousand and seventy-eight and six hundred and ninety-eight")
    if dv.CUDA_VERSION!=13050:
        fail("native",f"the driver module now reports its release as {dv.CUDA_VERSION} rather than the measured thirteen thousand and fifty")
    if _cuda_reported(lambda:rt.CUDA_VERSION)!="AttributeError: module 'cuda.bindings.runtime' has no attribute 'CUDA_VERSION'":
        fail("native","the runtime module now publishes a release constant; the reviewed layer leaves it to the driver module alone")
    if (dv.CU_LAUNCH_PARAM_BUFFER_POINTER,dv.CU_LAUNCH_PARAM_BUFFER_SIZE,dv.CU_LAUNCH_PARAM_END)!=(1,2,0):
        fail("native",f"the launch-parameter sentinels now read {(dv.CU_LAUNCH_PARAM_BUFFER_POINTER,dv.CU_LAUNCH_PARAM_BUFFER_SIZE,dv.CU_LAUNCH_PARAM_END)} rather than one, two and zero")
    if (dv.CU_STREAM_LEGACY,dv.CU_STREAM_PER_THREAD)!=(1,2) or (rt.cudaStreamLegacy,rt.cudaStreamPerThread)!=(1,2):
        fail("native","the two modules no longer agree on the reserved stream identifiers one and two")
    if [int(getattr(rt.cudaMemcpyKind,a)) for a in ("cudaMemcpyHostToHost","cudaMemcpyHostToDevice","cudaMemcpyDeviceToHost","cudaMemcpyDeviceToDevice","cudaMemcpyDefault")]!=[0,1,2,3,4]:
        fail("native","the copy-direction table no longer runs zero to four in the reviewed order")
    if [int(getattr(rt.cudaMemoryType,a)) for a in ("cudaMemoryTypeUnregistered","cudaMemoryTypeHost","cudaMemoryTypeDevice","cudaMemoryTypeManaged")]!=[0,1,2,3]:
        fail("native","the memory-type table no longer runs zero to three in the reviewed order")
    if dv.CUmemorytype(2).name!="CU_MEMORYTYPE_DEVICE" or hasattr(dv.CUmemorytype,"CU_MEMORYTYPE_UNDEFINED"):
        fail("native","the driver memory-type table no longer matches the reviewed members, which carry no zero-valued undefined entry")
    if int(dv.CUdevice_attribute.CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR)!=75 or int(rt.cudaDeviceAttr(75))!=75 or rt.cudaDeviceAttr(75).name!="cudaDevAttrComputeCapabilityMajor":
        fail("native","the two attribute tables no longer place the compute-capability major number at seventy-five under their own names")
    if cu.get_ptx_ver(".version 8.5")!="8.5" or cu.get_ptx_ver("// host comment\n.version 9.0\n.target sm_100\n")!="9.0":
        fail("native","the PTX header reader no longer returns the reviewed version pairs from a directive line and from a directive behind a comment")
    for label,action,answer in (("cu.get_ptx_ver(b'.version 8.5')",lambda:cu.get_ptx_ver(b'.version 8.5'),"TypeError: cannot use a string pattern on a bytes-like object"),
            ("cu.get_ptx_ver('no directive')",lambda:cu.get_ptx_ver('no directive'),"ValueError: No .version directive found in PTX source. Is it a valid PTX?"),
            ("cu.get_minimal_required_cuda_ver_from_ptx_ver('99.9')",lambda:cu.get_minimal_required_cuda_ver_from_ptx_ver('99.9'),"ValueError: Unknown or unsupported PTX ISA version: 99.9"),
            ("cu.get_minimal_required_cuda_ver_from_ptx_ver(b'8.5')",lambda:cu.get_minimal_required_cuda_ver_from_ptx_ver(b'8.5'),"ValueError: Unknown or unsupported PTX ISA version: b'8.5'")):
        got=_cuda_reported(action)
        if got!=answer:
            fail("native",f"{label} now reports {got!r} rather than the reviewed {answer!r}, whose last case interpolates a byte literal into the message text")
    for ptx,want in (("1.0",1000),("4.2",7000),("7.0",11000),("8.5",12050),("9.0",13000)):
        got=cu.get_minimal_required_cuda_ver_from_ptx_ver(ptx)
        if got!=want:
            fail("native",f"PTX {ptx} now maps to release {got} rather than the reviewed {want}, so the pinned version table changed")
    measured("cuda_host_bindings_u32","the pinned CUDA binding layer's own descriptor buffer and release tables",n,
             descriptor_octets=len(eight),descriptor_buffer_stable=ptr==m.getPtr(),
             driver_release_stamp=dv.CUDA_VERSION,device_count_error=int(count[0]),
             driver_version_answer=int(driver_version[1]),host_memory_type=int(dv.CUmemorytype.CU_MEMORYTYPE_HOST),
             runtime_error_members=len([a for a in dir(rt.cudaError_t) if a.startswith("cuda")]),
             driver_result_members=len([a for a in dir(dv.CUresult) if a.startswith("CUDA_")]),
             public_driver_names=len([a for a in dir(dv) if not a.startswith("_")]))

def cuda_host_bindings_u32(contract,p,value):
    """Encode and dissect one observation in the pinned CUDA binding layer's host-side tables, which refuse every device-facing call."""
    return _exchange_slice(contract,p,value,"cuda_host_bindings_u32")
_ROCM_BINDINGS="10.0.0.0.1.2"
_ROCM_HIP_REFUSAL="RuntimeError: failed to dlopen 'b'libamdhip64.so'': b'libamdhip64.so: cannot open shared object file: No such file or directory'"
_ROCM_HIPRTC_REFUSAL="RuntimeError: failed to dlopen 'b'libhiprtc.so'': b'libhiprtc.so: cannot open shared object file: No such file or directory'"

def _rocm_bindings_pinned():
    """Refuse any rocm-bindings other than the pinned AMD HIP binding layer, in either distribution."""
    import importlib.metadata as metadata
    for distribution in ("rocm-bindings-hip","rocm-bindings-core"):
        found=metadata.version(distribution)
        if found!=_ROCM_BINDINGS:
            fail("native",f"{distribution} {_ROCM_BINDINGS} is the pinned AMD HIP binding layer, found {found}")

def _rocm_reported(action):
    """Record how the pinned layer answered; fail() is never called from inside this handler."""
    try:
        return f"accepted as {action()!r}"
    except Exception as err:
        return f"{type(err).__name__}: {err}"

def _rocm_host_bindings_exchange(n):
    """Carry one observation through the pinned HIP binding layer's host-side descriptor, wrapper, result and version tables and record how every runtime-facing entry point refuses with no ROCm installed."""
    _rocm_bindings_pinned()
    import ctypes as C
    from rocm.bindings import hip
    from rocm.bindings import hiprtc
    from rocm import version as rv
    eight=n.to_bytes(8,"little")
    loader=_loader_observation("rocm_host_bindings_u32",("amdhip64","hip"))
    def address(obj):
        """The reviewed wrappers report the null address as no value at all, so read each handle the same way."""
        return obj.as_c_void_p().value or 0
    for label,action in (("hipGetDeviceCount",hip.hipGetDeviceCount),("hipMalloc",lambda:hip.hipMalloc(16)),
                         ("hipSetDevice",lambda:hip.hipSetDevice(0)),("hipFree",lambda:hip.hipFree(hip.hipDeviceptr_t(n))),
                         ("hipDeviceSynchronize",hip.hipDeviceSynchronize),
                         ("hipMemcpyAsync",lambda:hip.hipMemcpyAsync(n,n,4,hip.hipMemcpyKind.hipMemcpyHostToDevice,hip.hipStream_t(n))),
                         ("hipStreamSynchronize",lambda:hip.hipStreamSynchronize(hip.hipStream_t(n))),
                         ("hipDeviceGetName",lambda:hip.hipDeviceGetName(16,0)),
                         ("hipDriverGetVersion",hip.hipDriverGetVersion)):
        got=_rocm_reported(action)
        if got!=_ROCM_HIP_REFUSAL:
            fail("native",f"the runtime entry point {label} now reports {got!r} rather than the reviewed missing-runtime refusal, so the measured evidence that no accelerator was reached changed; {loader}")
    if _rocm_reported(hiprtc.hiprtcVersion)!=_ROCM_HIPRTC_REFUSAL:
        fail("native","the compiler entry point no longer reports the refusal naming the second absent library, so the measured evidence that no kernel was compiled changed")
    for code in (0,1,2,35,100,101):
        named=hip.hipGetErrorName(hip.hipError_t(code))
        if int(named[0])!=0 or named[1] is not None:
            fail("native",f"error code {code} now answers {named!r}; the reviewed layer reports success with no text at all because the library holding the strings is absent")
    for label,action,answer in (("hip.hipGetErrorName(1)",lambda:hip.hipGetErrorName(1),"TypeError: argument 'hip_error' must be of type '_hipError_t__Base'"),
            ("hip.hipGetErrorString('x')",lambda:hip.hipGetErrorString('x'),"TypeError: argument 'hipError' must be of type '_hipError_t__Base'"),
            ("hip.hipDeviceGetAttribute(0,0)",lambda:hip.hipDeviceGetAttribute(0,0),"TypeError: argument 'attr' must be of type '_hipDeviceAttribute_t__Base'"),
            ("hip.hipStreamCreate(0)",lambda:hip.hipStreamCreate(0),"TypeError: hipStreamCreate() takes no arguments (1 given)"),
            ("hip.hipError_t(4242)",lambda:hip.hipError_t(4242),"ValueError: 4242 is not a valid hipError_t"),
            ("hip.hipError_t('x')",lambda:hip.hipError_t('x'),"ValueError: 'x' is not a valid hipError_t"),
            ("hip.hipMemcpyKind(999)",lambda:hip.hipMemcpyKind(999),"ValueError: 999 is not a valid hipMemcpyKind")):
        got=_rocm_reported(action)
        if got!=answer:
            fail("native",f"{label} now reports {got!r} rather than the reviewed {answer!r}")
    if len([a for a in dir(hip.hipError_t) if a.startswith("hip")])!=80:
        fail("native",f"the result table now holds {len([a for a in dir(hip.hipError_t) if a.startswith('hip')])} named members rather than the reviewed eighty")
    if len([a for a in dir(hip) if not a.startswith("_")])!=937:
        fail("native",f"the pinned module now publishes {len([a for a in dir(hip) if not a.startswith('_')])} public names rather than the reviewed nine hundred and thirty-seven")
    if hasattr(hip,"hipDeviceAttr"):
        fail("native","the device-attribute enum is now published under the name the native header uses; the reviewed module leaves it out of the public namespace")
    for name,want in (("hipSuccess",0),("hipErrorInvalidValue",1),("hipErrorOutOfMemory",2),
                      ("hipErrorNotInitialized",3),("hipErrorInsufficientDriver",35),
                      ("hipErrorNoDevice",100),("hipErrorInvalidDevice",101)):
        member=getattr(hip.hipError_t,name)
        if int(member)!=want or member.name!=name:
            fail("native",f"the result table now places {name} at {int(member)} rather than {want}")
    for constant,enum_name in (("HIP_ERROR_NOT_INITIALIZED","hipErrorNotInitialized"),("HIP_ERROR_LAUNCH_OUT_OF_RESOURCES","hipErrorOutOfMemory")):
        if getattr(hip,constant)==int(getattr(hip.hipError_t,enum_name)):
            fail("native",f"the module constant {constant} now agrees with the enum member {enum_name}; the reviewed layer carries two different numbers for the same condition")
    if (hip.HIP_SUCCESS,hip.HIP_ERROR_INVALID_VALUE,hip.HIP_ERROR_NOT_INITIALIZED,hip.HIP_ERROR_LAUNCH_OUT_OF_RESOURCES,hip.HIP_IPC_HANDLE_SIZE)!=(0,1,2,3,64):
        fail("native",f"the published module constants now read {(hip.HIP_SUCCESS,hip.HIP_ERROR_INVALID_VALUE,hip.HIP_ERROR_NOT_INITIALIZED,hip.HIP_ERROR_LAUNCH_OUT_OF_RESOURCES,hip.HIP_IPC_HANDLE_SIZE)} rather than zero, one, two, three and sixty-four")
    if (hip.HIP_LAUNCH_PARAM_BUFFER_POINTER,hip.HIP_LAUNCH_PARAM_BUFFER_SIZE,hip.HIP_LAUNCH_PARAM_END)!=(1,2,3):
        fail("native","the launch-parameter sentinels no longer read one, two and three")
    if [(a,int(getattr(hip.hipMemcpyKind,a))) for a in ("hipMemcpyHostToHost","hipMemcpyHostToDevice","hipMemcpyDeviceToHost","hipMemcpyDeviceToDevice","hipMemcpyDefault","hipMemcpyDeviceToDeviceNoCU")]!=[("hipMemcpyHostToHost",0),("hipMemcpyHostToDevice",1),("hipMemcpyDeviceToHost",2),("hipMemcpyDeviceToDevice",3),("hipMemcpyDefault",4),("hipMemcpyDeviceToDeviceNoCU",1024)]:
        fail("native","the copy-direction table no longer runs zero to four with one extra member at one thousand and twenty-four")
    if [int(getattr(hip.hipMemoryType,a)) for a in ("hipMemoryTypeUnregistered","hipMemoryTypeHost","hipMemoryTypeDevice","hipMemoryTypeManaged","hipMemoryTypeArray","hipMemoryTypeUnified")]!=[0,1,2,3,10,11]:
        fail("native","the memory-type table no longer runs zero to three then ten and eleven")
    if hip.hipMemoryType(10).name!="hipMemoryTypeArray" or hip.hipError_t(35).name!="hipErrorInsufficientDriver":
        fail("native","the enum tables no longer resolve ten and thirty-five to the reviewed members")
    m=hip.HIP_MEMCPY3D()
    if m.c_sizeof()!=184:
        fail("native",f"the copy descriptor now measures {m.c_sizeof()} octets rather than the reviewed one hundred eighty-four")
    if not isinstance(m.as_c_void_p(),C.c_void_p) or m.as_c_void_p().value in (None,0):
        fail("native",f"the descriptor no longer exposes its own buffer as a non-null C void pointer; it reports {m.as_c_void_p()!r}")
    where=m.as_c_void_p().value
    if C.string_at(where,184)!=bytes(184):
        fail("native",f"a freshly built descriptor starts as {C.string_at(where,32).hex()!r} rather than one hundred eighty-four zero octets")
    if hip.HIP_MEMCPY3D().as_c_void_p().value==where or not isinstance(m.is_ptr_null,bool) or m.is_ptr_null:
        fail("native","the descriptor no longer owns a distinct non-null buffer, or its null test stopped being a plain boolean property")
    m.srcXInBytes=n
    m.srcY=n
    if C.string_at(where,16)!=eight+eight:
        fail("native",f"the observation in the source offset and line fields reads back {C.string_at(where,16).hex()!r} rather than two little-endian copies of it")
    m.srcPitch=n
    m.dstDevice=n
    m.WidthInBytes=n
    m.Height=n
    m.Depth=n
    if C.string_at(where+64,8)!=eight or C.string_at(where+128,8)!=eight:
        fail("native",f"the pitch and destination fields hold {C.string_at(where+64,8).hex()!r} and {C.string_at(where+128,8).hex()!r} rather than the observation")
    if C.string_at(where+160,24)!=eight+eight+eight:
        fail("native",f"the extent block holds {C.string_at(where+160,24).hex()!r} rather than the observation three times as eight little-endian octets")
    if (m.WidthInBytes,m.Height,m.Depth,m.srcPitch,int(m.dstDevice))!=(n,n,n,n,n):
        fail("native","the descriptor fields no longer read back the observation they were given")
    m.srcLOD=3
    m.srcMemoryType=hip.hipMemoryType.hipMemoryTypeHost
    if C.string_at(where+24,16)!=b"\x03\x00\x00\x00"+bytes(4)+b"\x01\x00\x00\x00"+bytes(4):
        fail("native",f"the narrow fields hold {C.string_at(where+24,16).hex()!r} rather than three and one each followed by four reserved octets")
    if (m.srcLOD,int(m.srcMemoryType),int(hip.HIP_MEMCPY3D().srcMemoryType),hip.HIP_MEMCPY3D().dstMemoryType.name)!=(3,1,0,"hipMemoryTypeUnregistered"):
        fail("native","the narrow fields no longer read back the reviewed values, or a fresh descriptor stopped naming its own zero memory type")
    for field,value,answer in (("WidthInBytes",-5,"OverflowError: can't convert negative value to size_t"),
                               ("WidthInBytes","x","TypeError: an integer is required"),
                               ("Height",-5,"OverflowError: can't convert negative value to size_t"),
                               ("WidthInBytes",2**64,"OverflowError: Python int too large to convert to C unsigned long"),
                               ("srcMemoryType",1,"TypeError: 'value' must be of type 'hipMemoryType'")):
        got=_rocm_reported(lambda field=field,value=value:setattr(m,field,value))
        if got!=answer:
            fail("native",f"assigning {value!r} to the descriptor's {field} field now reports {got!r} rather than the reviewed {answer!r}")
    if C.string_at(where,16)!=eight+eight:
        fail("native","the refused assignments disturbed the octets the observation already travelled in")
    q=hip.HIP_MEMCPY3D()
    q.srcXInBytes=1.5
    if q.srcXInBytes!=1:
        fail("native",f"a fractional offset now reads back {q.srcXInBytes!r}; the reviewed layer narrows it to the whole number in silence")
    if dict((name,getattr(hip,name)().c_sizeof()) for name in ("hipDeviceProp_t","HIP_ARRAY_DESCRIPTOR","hipPitchedPtr","hipExtent","hipPos","hipChannelFormatDesc","hipMemcpyAttributes"))!={"hipDeviceProp_t":1472,"HIP_ARRAY_DESCRIPTOR":24,"hipPitchedPtr":32,"hipExtent":24,"hipPos":24,"hipChannelFormatDesc":20,"hipMemcpyAttributes":24}:
        fail("native","the companion descriptor sizes no longer match the reviewed octet counts")
    if _rocm_reported(lambda:hip.HIP_ARRAY_DESCRIPTOR().Format)!="ValueError: 0 is not a valid hipArray_Format":
        fail("native","a fresh array descriptor no longer refuses to name its own zero format, which the copy descriptor can do")
    e=hip.hipExtent(); e.width=n
    pos=hip.hipPos(); pos.x=n
    pitch=hip.hipPitchedPtr(); pitch.pitch=n
    prop=hip.hipDeviceProp_t(); prop.sharedMemPerBlock=n
    chan=hip.hipChannelFormatDesc(); chan.x=32; chan.w=8
    if (e.width,e.height,e.depth,pos.x,pos.y,pitch.pitch,pitch.xsize,prop.sharedMemPerBlock,prop.name)!=(n,0,0,n,0,n,0,n,""):
        fail("native",f"the narrow descriptors no longer carry the observation alone: {(e.width,e.height,e.depth,pos.x,pos.y,pitch.pitch,pitch.xsize,prop.sharedMemPerBlock,prop.name)}")
    if (chan.x,chan.w,chan.y,chan.z,int(chan.f),chan.f.name)!=(32,8,0,0,0,"hipChannelFormatKindSigned"):
        fail("native",f"the channel descriptor now reads {(chan.x,chan.w,chan.y,chan.z,int(chan.f))} rather than thirty-two, eight, zero, zero and the signed kind")
    arr=hip.HIP_ARRAY_DESCRIPTOR(); arr.Width=n; arr.Height=2; arr.NumChannels=4
    if (arr.Width,arr.Height,arr.NumChannels)!=(n,2,4):
        fail("native",f"the array descriptor now reads back {(arr.Width,arr.Height,arr.NumChannels)} rather than the observation, two and four")
    pointer=hip.hipDeviceptr_t(n)
    stream=hip.hipStream_t(n)
    if repr(pointer)!=f"<Pointer object, _ptr={n}>" or repr(stream)!=f"<ihipStream_t object, ptr: {n}>":
        fail("native",f"the wrappers for the observation report {repr(pointer)} and {repr(stream)} rather than the reviewed decimal forms")
    if pointer==hip.hipDeviceptr_t(n) or stream==hip.hipStream_t(n) or len({pointer,hip.hipDeviceptr_t(n)})!=2:
        fail("native","the wrappers now compare by value; the reviewed layer gives two wrappers for one address distinct identities")
    if pointer.is_ptr_null!=(n==0) or stream.is_ptr_null!=(n==0):
        fail("native","the null test on the wrappers no longer answers for the observation alone")
    if not hip.hipDeviceptr_t(0).is_ptr_null or not hip.hipDeviceptr_t(None).is_ptr_null or hip.hipDeviceptr_t(1).is_ptr_null:
        fail("native","the null test no longer answers only for zero and none")
    if _rocm_reported(lambda:hip.hipDeviceptr_t(0).as_c_void_p().value)!="accepted as None":
        fail("native","the zero wrapper no longer reports no address at all; it now answers "
             f"{_rocm_reported(lambda:hip.hipDeviceptr_t(0).as_c_void_p().value)!r}")
    if address(pointer)!=n or address(stream)!=n:
        fail("native","a wrapper no longer reports the observation itself as its C address, which is how the reviewed layer carries a handle")
    for label,action,answer in (("hip.hipDeviceptr_t('x')",lambda:hip.hipDeviceptr_t('x'),"TypeError: unsupported input type: '<class 'str'>'"),
            ("hip.hipStream_t(1.5)",lambda:hip.hipStream_t(1.5),"TypeError: unsupported input type: '<class 'float'>'"),
            ("hip.hipDeviceptr_t(2**64)",lambda:hip.hipDeviceptr_t(2**64),"OverflowError: Python int too large to convert to C unsigned long"),
            ("hip.hipEvent_t(2**80)",lambda:hip.hipEvent_t(2**80),"OverflowError: Python int too large to convert to C unsigned long"),
            ("hip.hipStream_t(2**64)",lambda:hip.hipStream_t(2**64),"OverflowError: Python int too large to convert to C unsigned long")):
        got=_rocm_reported(action)
        if got!=answer:
            fail("native",f"{label} now reports {got!r} rather than the reviewed {answer!r}")
    wrapped=hip.hipDeviceptr_t(-1)
    if wrapped.as_c_void_p().value!=2**64-1 or repr(wrapped)!="<Pointer object, _ptr=18446744073709551615>":
        fail("native",f"a negative address now travels as {repr(wrapped)} rather than the reviewed ceiling minus one; the layer no longer accepts it in silence")
    for kind,shape in (("hipEvent_t","<ihipEvent_t object, ptr: {0}>"),("hipGraph_t","<ihipGraph object, ptr: {0}>"),("hipArray_t","<hipArray object, ptr: {0}>")):
        obj=getattr(hip,kind)(n)
        if repr(obj)!=shape.format(n) or obj==getattr(hip,kind)(n) or address(obj)!=n:
            fail("native",f"the {kind} wrapper no longer combines identity comparison with the observation as its address; it reports {repr(obj)}")
    if type(stream.createRef()).__name__!="Pointer" or type(hip.hipStream_t.fromObj(stream.createRef())).__name__!="ihipStream_t":
        fail("native",f"the reference round trip now yields {type(stream.createRef()).__name__} and {type(hip.hipStream_t.fromObj(stream.createRef())).__name__} rather than the reviewed pointer and stream types")
    if _rocm_reported(lambda:stream.is_ptr_null())!="TypeError: 'bool' object is not callable":
        fail("native","the null test is now a method; the reviewed layer publishes it as a plain property")
    if (rv.HIP_VERSION,rv.HIP_VERSION_TUPLE,rv.ROCM_VERSION,rv.ROCM_VERSION_TUPLE)!=(71526333,(7,15,26333,"0000000"),100000000,(10,0,0)):
        fail("native",f"the pinned version tables now read {(rv.HIP_VERSION,rv.HIP_VERSION_TUPLE,rv.ROCM_VERSION,rv.ROCM_VERSION_TUPLE)} rather than the reviewed release stamps")
    if (rv.HIP_VERSION_NAME,rv.HIP_FULL_VERSION,rv.HIP_COMMIT,rv.ROCM_VERSION_NAME,rv.BASE_REV,rv.BASE_VERSION,rv.BASE_BRANCH,rv.INTERFACEGEN_VERSION,rv.__version__)!=("7.15.26333-0000000","7.15.26333-0000000","0000000","10.0.0","183b6a80","0.1.2","amd-integration","0.5",_ROCM_BINDINGS):
        fail("native",f"the pinned version strings now read {(rv.HIP_VERSION_NAME,rv.HIP_FULL_VERSION,rv.HIP_COMMIT,rv.ROCM_VERSION_NAME,rv.BASE_REV,rv.BASE_VERSION,rv.BASE_BRANCH,rv.INTERFACEGEN_VERSION,rv.__version__)} rather than the reviewed stamps")
    if rv.HIP_VERSION==rv.HIP_VERSION_TUPLE[0]*1000000+rv.HIP_VERSION_TUPLE[1]*1000+rv.HIP_VERSION_TUPLE[2]:
        fail("native","the packed release number now agrees with the five-digit arithmetic of its own tuple; the reviewed layer publishes two different numbers for one release")
    if rv.HIP_VERSION!=rv.HIP_VERSION_TUPLE[0]*10**7+rv.HIP_VERSION_TUPLE[1]*10**5+rv.HIP_VERSION_TUPLE[2] or rv.ROCM_VERSION!=rv.ROCM_VERSION_TUPLE[0]*10**7+rv.ROCM_VERSION_TUPLE[1]*10**5+rv.ROCM_VERSION_TUPLE[2]:
        fail("native","the packed release numbers no longer decompose through the seven-digit form the reviewed module uses")
    if len([a for a in dir(rv) if not a.startswith("_")])!=18:
        fail("native",f"the version module now publishes {len([a for a in dir(rv) if not a.startswith('_')])} names rather than the reviewed eighteen")
    for name,answer in (("hip_version_name","TypeError: 'str' object is not callable"),
                        ("rocm_version_tuple","TypeError: 'tuple' object is not callable")):
        got=_rocm_reported(lambda name=name:getattr(rv,name)())
        if got!=answer:
            fail("native",f"the version accessor {name} now reports {got!r}; the reviewed name suggests a call and the module holds a plain value")
    measured("rocm_host_bindings_u32","the pinned HIP binding layer's own descriptor and release tables",n,
             descriptor_octets=len(eight),negative_address_ceiling=wrapped.as_c_void_p().value,
             hip_release=rv.HIP_VERSION,rocm_release=rv.ROCM_VERSION,
             hip_major=rv.HIP_VERSION_TUPLE[0],version_module_names=len([a for a in dir(rv) if not a.startswith("_")]),
             base_revision=rv.BASE_REV,interfacegen_stamp=rv.INTERFACEGEN_VERSION)

def rocm_host_bindings_u32(contract,p,value):
    """Encode and dissect one observation in the pinned HIP binding layer's host-side tables, which refuse every runtime-facing call."""
    return _exchange_slice(contract,p,value,"rocm_host_bindings_u32")
EXCHANGE_SLICES.update(
# One row per native slice whose entire body is the shared ceremony: the profile -> the
# pinned library's own exchange, called with the checked observation. ``tools/native_ceremony.py``
# holds the sequence and this is the only place a folded slice's exchange is stated, so adding a
# slice of this shape is one row plus a three-line signature instead of a further restatement of
# plan checking, value checking and result construction. Each value is a real reference to a
# function the import above resolved, so a renamed exchange is an import-time NameError rather than
# a row that silently dispatches to nothing.
#
# ``update`` on the imported dictionary, never a rebinding of the name: ``native_ceremony`` reads the
# object it created at module scope, so ``EXCHANGE_SLICES = {...}`` here would point this module's
# name at a fresh dict while the dispatcher's stayed empty, and every folded slice would refuse with
# "no pinned exchange is declared" while this file still read as a complete table.
    {
        "a2a_jsonrpc_u32":_a2a_observation_exchange,
        "amqp1_message_u32":_amqp_exchange,
        "someip_message_u32":_someip_exchange,
        "ethercat_dlpdu_u32":_ethercat_exchange,
        "ptp_v2_timing_u32":_ptp_exchange,
        "enip_tcp_cip_u32":_enip_exchange,
        "profinet_dcp_rtc_u32":_profinet_exchange,
        "ble_att_u32":_ble_att_exchange,
        "odx_dop_u32":_odx_exchange,
        "xcp_can_u32":_xcp_exchange,
        "a2l_description_u32":_a2l_description_exchange,
        "ais140_packet_u32":_ais140_exchange,
        "tsn_8021q_frame_u32":_tsn_8021q_frame_exchange,
        "matter_tlv_u32":_matter_exchange,
        "cuda_host_bindings_u32":_cuda_host_bindings_exchange,
        "rocm_host_bindings_u32":_rocm_host_bindings_exchange,
        "ros2_cdr_u32":_ros2_cdr_exchange,
        "franca_idl_u32":_franca_idl_exchange,
        "osi_sensor_view_u32":_osi_sensor_view_exchange,
        "openscenario_u32":_openscenario_exchange,
    })

# One row per native profile: the slice that answers it. The families define these; this is where
# they are collected, so ``tools.native`` keeps the surface it had before the split and a caller can
# go from a profile name to the function that carries an observation, which nothing in the package
# offered before. ``oaif/register.py`` derives a slice's module from a profile; it cannot name an
# entry point, and this map is the authority an integrator can point ``slice_module`` at.
NATIVE_SLICES = {
    "c_abi_u32":c_abi,
    "hdf5_u32":hdf5_roundtrip,
    "dlpack_cpu_u32":dlpack_cpu,
    "mpi_openmpi_u32":mpi_local_peer,
    "mcp_resource_u32":mcp_resource,
    "canfd_linux_abi_u32":automotive_frame,
    "canxl_linux_abi_u32":automotive_frame,
    "ethernet_local_abi_u32":automotive_frame,
    "flatbuffers_table_u32":flatbuffers_u32,
    "arrow_c_data_u32":arrow_c_data,
    "fmi3_cs_u32":fmi3_cs,
    "onnx_cpu_identity_u32":onnx_cpu,
    "parquet_column_u32":parquet_column_u32,
    "grpc_unary_u32":grpc_unary_u32,
    "zenoh_keyexpr_u32":zenoh_keyexpr_u32,
    "opcua_variable_u32":opcua_variable_u32,
    "graphql_scalar_u32":graphql_scalar_u32,
    "mdf_channel_u32":mdf_channel_u32,
    "dds_rtps_u32":dds_rtps_u32,
    "capnp_canonical_u32":capnp_canonical_u32,
    "quic_datagram_u32":quic_datagram_u32,
    "ocpp_j_data_u32":ocpp_j_data_u32,
    "canopen_sdo_u32":canopen_sdo_u32,
    "uds_isotp_u32":uds_isotp_u32,
    "doip_uds_tcp_u32":doip_uds_tcp_u32,
    "lin_ldf_signal_u32":lin_ldf_signal_u32,
    "reqif_attribute_u32":reqif_attribute_u32,
    "etsi_its_cam_uper_u32":etsi_its_cam_uper_u32,
    "sae_j2735_bsm_uper_u32":sae_j2735_bsm_uper_u32,
    "j1939_tp_bam_u32":j1939_tp_bam_u32,
    "a2a_jsonrpc_u32":a2a_jsonrpc_u32,
    "amqp1_message_u32":amqp1_message_u32,
    "someip_message_u32":someip_message_u32,
    "ethercat_dlpdu_u32":ethercat_dlpdu_u32,
    "ptp_v2_timing_u32":ptp_v2_timing_u32,
    "enip_tcp_cip_u32":enip_tcp_cip_u32,
    "profinet_dcp_rtc_u32":profinet_dcp_rtc_u32,
    "ble_att_u32":ble_att_u32,
    "odx_dop_u32":odx_dop_u32,
    "xcp_can_u32":xcp_can_u32,
    "a2l_description_u32":a2l_description_u32,
    "ais140_packet_u32":ais140_packet_u32,
    "tsn_8021q_frame_u32":tsn_8021q_frame_u32,
    "matter_tlv_u32":matter_tlv_u32,
    "cuda_host_bindings_u32":cuda_host_bindings_u32,
    "rocm_host_bindings_u32":rocm_host_bindings_u32,
    "ros2_cdr_u32":ros2_cdr_u32,
    "franca_idl_u32":franca_idl_u32,
    "osi_sensor_view_u32":osi_sensor_view_u32,
    "openscenario_u32":openscenario_u32,
}


def plan_and_slice(contract, member, profile):
    """One profile's exact plan document and the slice that answers it.

    ``oaif --native-plan`` prints the plan and stops. A caller that wants the measured observation
    needs both halves, and a slice refuses a plan that is not the exact one for its own profile, so
    the pair has to come from one place. This adds no outcome vocabulary: the plan, value and result
    refusals stay the slice's own.
    """
    return plan(contract, member, profile), NATIVE_SLICES[profile]


def measured_report():
    """What each native profile measured against what it was given, or why it could not.

    Three states, derived from the ledger the slices write: ``measured`` names the artifact and the
    values read back off it, ``blocked`` names the artifact the environment could not provide, and
    ``unevaluated`` is a profile whose slice has not run in this process. A profile is never reported
    as measured because its slice returned the number it was handed; ``tools/native_evidence.py``
    refuses that at the point the result document is built.

    This is a record of reference-implementation observations made on this host. It is not an
    independent verification, interoperability, hardware or approval result, and a profile listed as
    measured here says nothing about any target device.
    """
    rows = partitions(NATIVE_SLICES)
    return {"format":f"oaif.native-evidence/{PROFILE_VERSION}","profiles":len(NATIVE_SLICES),
            "counts":{key:len(value) for key,value in sorted(rows.items())},"rows":rows}
