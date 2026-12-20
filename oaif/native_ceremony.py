"""The plan ceremony every native slice runs, held in one module.

A native slice carries one observation through a pinned library and returns it as an oaif.value
document. The steps of that ceremony -- plan, value, exchange, result -- are shared by all 50
profiles, so they are stated here once and every technology module imports them. Nothing in this
module touches a vendor library, and no exchange body lives here either: the profile -> exchange
rows are registered by ``oaif/native.py`` beside the slice entry points they name, so a renamed
exchange is an import-time NameError rather than a row that silently dispatches to nothing.

A pass here is a reference-implementation observation made on the host. It is not an independent,
interoperability, hardware or approval claim.
"""

from __future__ import annotations
import ctypes as C
from .contract import canonical, digest, fail, structural, validate
from .wire import PROFILE_VERSION, checked_value
from .native_pins import ONNXRUNTIME_SDK_INPUT
from .native_evidence import blocked, observation

# One row per folded native profile: the pinned library's own exchange it dispatches to. It is
# declared empty here and filled by ``oaif/native.py``, where the slice entry points and the profile
# table live, so the module that owns the sequence never has to know a technology's name. The
# dictionary object is the one ``oaif.native.EXCHANGE_SLICES`` reads, so a caller that replaces a row
# is dispatching through this module.
EXCHANGE_SLICES={}


# The two SDK releases a profile description names, held as the one literal each is written as.
# FlatBuffers stays at 25.2.10 because that release is the recorded evidence of this slice, not a
# dependency choice; the ONNX Runtime series is derived from the fetched-input record so the
# description cannot outlive the header the verification environment pins.
_FLATBUFFERS_SDK="25.2.10"
_ONNXRUNTIME_SERIES=".".join(ONNXRUNTIME_SDK_INPUT["version"].split(".")[:2])

PROFILES={
    "c_abi_u32": "C ABI uint32_t pure observation transfer",
    "hdf5_u32": "HDF5 native one-element standard little-endian uint32 dataset",
    "dlpack_cpu_u32": "DLPack CPU one-element uint32 borrowed tensor",
    "mpi_openmpi_u32": "MPI uint32 two-rank Open MPI local exchange",
    "mcp_resource_u32": "MCP SDK read-only JSON resource via memory transport",
    "canfd_linux_abi_u32": "Linux SocketCAN native CAN FD fixture ABI (offline)",
    "canxl_linux_abi_u32": "Linux SocketCAN native CAN XL fixture ABI (offline)",
    "ethernet_local_abi_u32": "Linux Ethernet header local experimental offline buffer",
    "flatbuffers_table_u32": f"FlatBuffers {_FLATBUFFERS_SDK} single-field table SDK",
    "arrow_c_data_u32": "Arrow C data interface one-element non-null uint32",
    "fmi3_cs_u32": "FMI 3.0.2 limited Co-Simulation C ABI lifecycle fixture",
    "onnx_cpu_identity_u32": f"ONNX Runtime {_ONNXRUNTIME_SERIES} CPU Identity opset 13 uint32 tensor",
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

# What the runner offered a slice, recorded while the slice ran. A frozen candidate has to answer the
# same contract the same way whether or not the machine happens to hold a GPU runtime, so an
# environment fact is never a verdict of its own: the verdict comes from the reviewed library texts,
# and this record is what makes a drift found on an unusual runner attributable to that runner.
ENVIRONMENT={}

def _loader_observation(profile,names):
    """Record which of ``names`` this runner's platform loader resolves, and phrase it for a report.

    A binding-layer slice is evidence that a device was never reached, and that evidence is the
    refusal text the pinned layer itself produces. A loader that happens to resolve a runtime library
    does not by itself reach a device, and a layer that searches its own way can find nothing while
    the loader finds the library, so the probe result is recorded per profile and carried into the
    drift message it would explain rather than deciding an outcome of its own.
    """
    visible=tuple(name for name in names if C.util.find_library(name) is not None)
    ENVIRONMENT[profile]=visible
    return "the platform loader resolves "+(", ".join(visible) if visible else "none of "+" ".join(names))

def plan(contract,member,profile):
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile","unknown native profile")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member","unknown member")
    m=contract["members"][member]
    if m["kind"]!="property" or m.get("type")!="uint32" or m.get("access")!="read":
        fail("member","native slice requires read-only uint32 property")
    if contract.get("profiles") or contract.get("facets") or contract.get("required_extensions"):
        fail("contract","specialized semantics require separate admission")
    return {"format":f"oaif.native-plan/{PROFILE_VERSION}","profile":profile,"profile_version":PROFILE_VERSION,
            "contract":{"id":contract["id"],"version":contract["version"],"sha256":digest(contract)},
            "member":member,"technology":PROFILES[profile],"scope":"ONE_MEMBER_NATIVE_REVIEW_ONLY"}

def check_plan(contract,p,profile):
    if not isinstance(p,dict):fail("plan","invalid native plan")
    structural(p,"native-plan.schema.json")
    expected=plan(contract,p.get("member"),profile)
    if canonical(p)!=canonical(expected):
        fail("plan","exact native plan or profile mismatch")
    return expected

def _result(contract,p,n):
    """Build the value document a slice answers with, after its measurement is accounted for.

    The document itself is the one every native slice has always returned -- format, member and
    value, nothing else, because ``schemas/value.schema.json`` admits no other property. The
    observation step is therefore not carried inside it: ``oaif/native_evidence.py`` holds what the
    harness answered, and a slice that reaches this point without having recorded one is refused
    here rather than returned. That refusal is the only behaviour this function adds; the plan,
    value and shape refusals below it are the ones it already made, in the same order.
    """
    if type(n) is not int:fail("native","expected uint32 value")
    v=str(n);checked_value(contract,p,v)
    observation(p["profile"],v)
    return {"format":f"oaif.value/{PROFILE_VERSION}","member":p["member"],"value":v}

# The ceremony every pinned-library slice shared, held in one place. A folded slice declares only
# the profile its plan must name; the exchange it runs is that profile's row in ``EXCHANGE_SLICES``,
# which ``oaif/native.py`` fills beside the slice entry points. The sequence is the one the folded
# slices already had, in the same order: refuse a plan that is not the exact one for this profile,
# refuse a value the contract's member range refuses, hand the checked integer to the pinned
# library's own exchange, then return the observation as a value document. No outcome vocabulary
# moves: ``check_plan`` still refuses under plan, member and contract, ``checked_value`` and
# ``_result`` still refuse under native, and this function decides nothing of its own. The exchange
# answers the measurement step: it records what the library gave back before ``_result`` is reached,
# and a row that records nothing is refused there. tests/test_native_slice_ceremony.py proves each
# row is a live public slice that dispatches here, and re-runs the plan, value and result refusals of
# every folded slice against the texts the per-slice ceremony produced before the fold.
def _exchange_slice(contract,p,value,profile):
    exchange=EXCHANGE_SLICES.get(profile)
    if exchange is None:fail("native","no pinned exchange is declared for profile "+profile)
    p=check_plan(contract,p,profile);n=checked_value(contract,p,value)
    exchange(n)
    return _result(contract,p,n)

def _loopback_port():
    """Reserve an unused loopback port by asking the kernel for one and releasing it again.

    The number is released the moment the probe closes, so a caller can lose it to another process
    before it binds. The gRPC and DoIP legs avoid this entirely -- they bind port 0 themselves and
    report the assignment -- and the OCPP leg reads the assignment back off the listening socket the
    transport hands it. The QUIC and OPC UA legs still probe because neither pinned release exposes
    the port its own listener ended up on through a public attribute; a probe lost to a race shows
    there as a bind or connect refusal, not as a passing exchange.
    """
    import socket
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        return probe.getsockname()[1]

def _executor():
    from concurrent.futures import ThreadPoolExecutor
    return ThreadPoolExecutor(max_workers=1)

# Exception names that can only mean the probe never reached the pinned library: a vanished global,
# a vanished dependency or malformed authored source. Counting one as "the library refused the input"
# turns a broken runner into a passing review, so a refusal probe reports these instead of recording
# them. TypeError and AttributeError are deliberately absent -- several pinned codecs refuse an
# out-of-domain observation with exactly those names, so treating them as a broken probe would invent
# findings the reviewed texts do not support.
BROKEN_PROBE=(NameError,ImportError,SyntaxError)

def _refused(action):
    """True when the pinned library itself rejected the probe.

    A name in ``BROKEN_PROBE`` means the probe never reached the library, which is a broken slice
    rather than a refusal, so it is reported with its class name instead of counted as evidence that
    an input was refused.
    """
    try:
        action()
    except BROKEN_PROBE as exc:
        fail("native",f"a refusal probe raised {type(exc).__name__}: {exc} before the pinned library answered")
    except Exception:
        return True
    return False

_SCAPY="2.8.0"

def _scapy_pinned(profile=None):
    """Refuse any scapy other than the pinned automotive message model.

    With a profile named, an absent or diverging release is recorded as a blocked observation before
    the refusal, so the ledger reports the profile as reaching for a harness that is not installed
    rather than leaving it indistinguishable from a profile no slice ran. The refusal texts, and the
    category they carry, stay exactly as they were.
    """
    import importlib.metadata as metadata
    try:
        found=metadata.version("scapy")
    except metadata.PackageNotFoundError as exc:
        if profile:
            blocked(profile,"the scapy distribution this interpreter resolves","scapy=="+_SCAPY,
                    "importlib.metadata: %s"%exc)
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, none is installed")
    if found!=_SCAPY:
        if profile:
            blocked(profile,"the scapy distribution this interpreter resolves","scapy=="+_SCAPY,
                    f"found {found}")
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, found {found}")

class _quiet_model_log:
    """Silence the pinned model's own log line for a datagram that carries no next layer."""

    def __enter__(self):
        import logging
        from scapy.config import conf
        self.previous = conf.logLevel
        conf.logLevel = logging.CRITICAL
        return self

    def __exit__(self, *exc):
        from scapy.config import conf
        conf.logLevel = self.previous
        return False

def _dissected_as_message(model,blob,field,value):
    """True when a buffer still dissects into the reviewed message layer.

    Failing to build the layer is the answer the callers want, so an ordinary model error reads as
    "not dissected". A name in ``BROKEN_PROBE`` does not: the model never saw the buffer, and reading
    that as a refusal would turn a runner that cannot dissect anything into passing evidence that a
    truncated buffer loses its fields.
    """
    try:
        packet=model(blob)
    except BROKEN_PROBE as exc:
        fail("native",f"dissecting {len(blob)} octets raised {type(exc).__name__}: {exc} before the pinned model answered")
    except Exception:
        return False
    return packet.getfieldval(field)==value
