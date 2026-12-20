"""Native reference slices for exact, read-only uint32 observations.

These are deliberately bounded native API exercises, not a discovery/runtime
framework. Optional SDKs are imported only for the corresponding exercise.
"""
from __future__ import annotations
import ctypes as C
import ctypes.util
import re
from pathlib import Path
import tempfile
from .contract import validate,digest,canonical,fail,structural,InvalidContract
from .native_pins import ONNXRUNTIME_SDK_INPUT
from .wire import PROFILE_VERSION,checked_value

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
    if type(n) is not int:fail("native","expected uint32 value")
    v=str(n);checked_value(contract,p,v)
    return {"format":f"oaif.value/{PROFILE_VERSION}","member":p["member"],"value":v}

# The ceremony every pinned-library slice shared, held in one place. A folded slice declares only
# the profile its plan must name; the exchange it runs is that profile's row in ``EXCHANGE_SLICES``
# at the end of this module. The sequence is the one the folded slices already had, in the same
# order: refuse a plan that is not the exact one for this profile, refuse a value the contract's
# member range refuses, hand the checked integer to the pinned library's own exchange, then return
# the observation as a value document. No outcome vocabulary moves: ``check_plan`` still refuses
# under plan, member and contract, ``checked_value`` and ``_result`` still refuse under native, and
# this function decides nothing of its own. tests/test_native_slice_ceremony.py proves each row is
# a live public slice that dispatches here, and re-runs the plan, value and result refusals of every
# folded slice against the texts the per-slice ceremony produced before the fold.
def _exchange_slice(contract,p,value,profile):
    exchange=EXCHANGE_SLICES.get(profile)
    if exchange is None:fail("native","no pinned exchange is declared for profile "+profile)
    p=check_plan(contract,p,profile);n=checked_value(contract,p,value)
    exchange(n)
    return _result(contract,p,n)

def c_abi(contract,p,value,provider):
    """Call an already approved in-process fixture function, not an arbitrary DLL path."""
    p=check_plan(contract,p,"c_abi_u32")
    n=checked_value(contract,p,value)
    provider.argtypes=[C.c_uint32];provider.restype=C.c_uint32
    got=provider(n)
    if got!=n:fail("native","C ABI return differs from the observation")
    return _result(contract,p,got)

def dlpack_cpu(contract,p,value):
    """Actual NumPy DLPack exchange; borrowed read-only CPU memory, not GPU."""
    import numpy as np
    p=check_plan(contract,p,"dlpack_cpu_u32");n=checked_value(contract,p,value)
    producer=np.array([n],dtype=np.uint32)
    producer.flags.writeable=False
    if producer.__dlpack_device__()!=(1,0):fail("native","expected CPU DLPack device")
    consumer=np.from_dlpack(producer)
    if consumer.shape!=(1,) or consumer.dtype!=np.dtype("uint32") or not np.shares_memory(producer,consumer):
        fail("native","DLPack shape/type/ownership mismatch")
    if consumer.flags.writeable:fail("native","borrowed observation must be read only")
    if int(consumer[0])!=n:fail("native","DLPack borrowed tensor differs from the observation")
    return _result(contract,p,int(consumer[0]))

def _hdf5():
    # Debian and Ubuntu ship the thread-safe serial build as libhdf5_serial while the upstream
    # binary, conda and most other distributions name the same library libhdf5. Both are the
    # serial HDF5 build this slice exercises, so the probe tries the names in that order and
    # refuses only when no loader can resolve either.
    for soname in ("hdf5_serial","hdf5"):
        name=C.util.find_library(soname)
        if name:break
    if not name:raise RuntimeError("native HDF5 serial library unavailable under hdf5_serial or hdf5")
    lib=C.CDLL(name);hid=C.c_int64;size=C.c_uint64
    def sig(symbol,ret,args):
        f=getattr(lib,symbol);f.restype=ret;f.argtypes=args;return f
    sig("H5open",C.c_int,[])()
    sig("H5Fcreate",hid,[C.c_char_p,C.c_uint,hid,hid])
    sig("H5Fopen",hid,[C.c_char_p,C.c_uint,hid])
    sig("H5Fclose",C.c_int,[hid])
    sig("H5Screate_simple",hid,[C.c_int,C.POINTER(size),C.POINTER(size)])
    sig("H5Sclose",C.c_int,[hid]);sig("H5Sget_simple_extent_ndims",C.c_int,[hid])
    sig("H5Sget_simple_extent_dims",C.c_int,[hid,C.POINTER(size),C.POINTER(size)])
    sig("H5Dcreate2",hid,[hid,C.c_char_p,hid,hid,hid,hid,hid])
    sig("H5Dopen2",hid,[hid,C.c_char_p,hid]);sig("H5Dclose",C.c_int,[hid])
    sig("H5Dget_type",hid,[hid]);sig("H5Dget_space",hid,[hid])
    sig("H5Tequal",C.c_int,[hid,hid]);sig("H5Tclose",C.c_int,[hid])
    for n in ("H5Dwrite","H5Dread"):
        sig(n,C.c_int,[hid,hid,hid,hid,hid,C.c_void_p])
    return lib,hid,size

def _ok(x):
    if x<0:raise RuntimeError("native HDF5 operation failed")
    return x

def hdf5_roundtrip(contract,p,value):
    """Create and read a private synthetic HDF5 file using the native C library."""
    p=check_plan(contract,p,"hdf5_u32");n=checked_value(contract,p,value)
    lib,hid,size=_hdf5()
    if C.sizeof(C.c_uint)!=4:fail("native","native unsigned int is not 32 bits")
    std=hid.in_dll(lib,"H5T_STD_U32LE_g").value
    native=hid.in_dll(lib,"H5T_NATIVE_UINT_g").value
    with tempfile.TemporaryDirectory() as td:
        path=str(Path(td)/"observation.h5").encode()
        fid=_ok(lib.H5Fcreate(path,2,0,0))
        sid=did=None
        try:
            sid=_ok(lib.H5Screate_simple(1,(size*1)(1),None))
            did=_ok(lib.H5Dcreate2(fid,b"observation",std,sid,0,0,0))
            _ok(lib.H5Dwrite(did,native,0,0,0,C.byref(C.c_uint(n))))
        finally:
            if did is not None:lib.H5Dclose(did)
            if sid is not None:lib.H5Sclose(sid)
            lib.H5Fclose(fid)
        fid=_ok(lib.H5Fopen(path,0,0));did=typ=space=None
        try:
            did=_ok(lib.H5Dopen2(fid,b"observation",0))
            typ=_ok(lib.H5Dget_type(did));space=_ok(lib.H5Dget_space(did))
            if lib.H5Tequal(typ,std)!=1 or lib.H5Sget_simple_extent_ndims(space)!=1:
                fail("native","unexpected HDF5 type or rank")
            dims=(size*1)()
            if lib.H5Sget_simple_extent_dims(space,dims,None)!=1 or dims[0]!=1:
                fail("native","unexpected HDF5 extent")
            out=C.c_uint()
            _ok(lib.H5Dread(did,native,0,0,0,C.byref(out)))
            if out.value!=n:fail("native","HDF5 dataset differs from the observation")
            return _result(contract,p,out.value)
        finally:
            if space is not None:lib.H5Sclose(space)
            if typ is not None:lib.H5Tclose(typ)
            if did is not None:lib.H5Dclose(did)
            lib.H5Fclose(fid)

def _mcp_server(name):
    """Build the SDK's high-level server object under whichever MCP major is installed.

    mcp 2 renamed ``FastMCP`` to ``MCPServer`` and moved it to ``mcp.server.mcpserver``, leaving the
    1.x module path as a stub. Registering one static read-only resource is the same call on both
    classes, so the major decides only which name is imported. An absent SDK is reported by the
    first import, which is the campaign's own missing-dependency signal; the 1.x path is not tried
    when ``mcp`` itself is missing, because there the second import would only rename the finding.
    """
    try:
        from mcp.server.mcpserver import MCPServer
    except ModuleNotFoundError as err:
        if err.name not in ("mcp.server.mcpserver", "mcp.server.mcpserver.server"):
            raise
        from mcp.server.fastmcp import FastMCP
        return FastMCP(name)
    return MCPServer(name)

def mcp_resource(contract,p,value):
    """Construct a read-only SDK resource provider; no tools, server socket or remote authorization."""
    p=check_plan(contract,p,"mcp_resource_u32");n=checked_value(contract,p,value)
    uri="oaif://review/"+p["contract"]["sha256"]+"/"+p["member"]
    server=_mcp_server("OAIF synthetic observation")
    @server.resource(uri,mime_type="application/json")
    def observation():
        return canonical(_result(contract,p,n)).decode("utf-8")
    return server,uri

def mpi_local_peer(contract,p,value):
    """One Open MPI process under the explicit trusted local test launch only.

    Open MPI's C ABI global handle symbols are implementation-specific.
    No cluster discovery, arbitrary ranks, remote launch or arbitrary messages.
    """
    import os
    p=check_plan(contract,p,"mpi_openmpi_u32");n=checked_value(contract,p,value)
    if os.environ.get("OMPI_COMM_WORLD_SIZE")!="2":
        fail("native","requires exact local two-rank Open MPI launch")
    name=C.util.find_library("mpi")
    if not name:raise RuntimeError("native Open MPI library unavailable")
    lib=C.CDLL(name,mode=C.RTLD_GLOBAL)
    # The Open MPI ABI represents each of these handles by the address of an
    # exported object. Refuse other MPI implementations.
    comm=C.addressof(C.c_byte.in_dll(lib,"ompi_mpi_comm_world"))
    dtype=C.addressof(C.c_byte.in_dll(lib,"ompi_mpi_uint32_t"))
    ptr=C.c_void_p
    lib.MPI_Init.argtypes=[ptr,ptr];lib.MPI_Init.restype=C.c_int
    lib.MPI_Finalize.argtypes=[];lib.MPI_Finalize.restype=C.c_int
    lib.MPI_Comm_rank.argtypes=[ptr,C.POINTER(C.c_int)];lib.MPI_Comm_rank.restype=C.c_int
    lib.MPI_Comm_size.argtypes=[ptr,C.POINTER(C.c_int)];lib.MPI_Comm_size.restype=C.c_int
    lib.MPI_Send.argtypes=[ptr,C.c_int,ptr,C.c_int,C.c_int,ptr];lib.MPI_Send.restype=C.c_int
    lib.MPI_Recv.argtypes=[ptr,C.c_int,ptr,C.c_int,C.c_int,ptr,ptr];lib.MPI_Recv.restype=C.c_int
    def ok(code):
        if code!=0:raise RuntimeError("Open MPI native operation failed")
    ok(lib.MPI_Init(None,None))
    try:
        rank=C.c_int();count=C.c_int()
        ok(lib.MPI_Comm_rank(comm,C.byref(rank)));ok(lib.MPI_Comm_size(comm,C.byref(count)))
        if count.value!=2:fail("native","expected two ranks")
        buf=C.c_uint32(n if rank.value==0 else 0)
        if rank.value==0:
            ok(lib.MPI_Send(C.byref(buf),1,dtype,1,7,comm))
            buf.value=0
            ok(lib.MPI_Recv(C.byref(buf),1,dtype,1,8,comm,None))
            if buf.value!=n:fail("native","MPI loopback delivery differs from the observation")
            return _result(contract,p,buf.value)
        ok(lib.MPI_Recv(C.byref(buf),1,dtype,0,7,comm,None))
        if buf.value!=n:fail("native","MPI peer delivery differs from the observation")
        _result(contract,p,buf.value)
        ok(lib.MPI_Send(C.byref(buf),1,dtype,0,8,comm))
        return None
    finally:
        ok(lib.MPI_Finalize())

def onnx_identity_model():
    """Original fixed one-element ONNX IR 8 identity graph (opset 13).
    Minimal Protobuf construction, not a general model generator or parser.
    """
    from .wire import varint
    def i(field,n):return varint(field*8)+varint(n)
    def b(field,value):
        if isinstance(value,str):value=value.encode("ascii")
        return varint(field*8+2)+varint(len(value))+value
    shape=b(1,i(1,1))
    tensor=i(1,12)+b(2,shape)  # TensorProto UINT32
    def value_info(name):return b(1,name)+b(2,b(1,tensor))
    node=b(1,"input")+b(2,"output")+b(4,"Identity")
    graph=b(1,node)+b(2,"OaifObservation")+b(11,value_info("input"))+b(12,value_info("output"))
    return i(1,8)+b(2,"OAIF synthetic review")+b(7,graph)+b(8,i(2,13))

def onnx_cpu(contract,p,value,runner,library,version_prefix):
    """Run only the source-authored fixed graph using an already built trusted local peer.
    The peer resolves the C API from the exact library path, which is the only
    identity the verification environment pins for the native runtime. The reported
    version prefix it must answer with comes from the same fetched-input record that
    pins the header, so no release string is restated in the peer's source.
    """
    import subprocess
    p=check_plan(contract,p,"onnx_cpu_identity_u32");n=checked_value(contract,p,value)
    with tempfile.TemporaryDirectory() as td:
        artifact=Path(td)/"observation.onnx"
        artifact.write_bytes(onnx_identity_model())
        try:
            r=subprocess.run([str(runner),str(artifact),str(n),str(library),str(version_prefix)],
                             check=False,capture_output=True,text=True,timeout=10)
        except subprocess.TimeoutExpired:
            # A hung peer is a refusal with a reason, never a traceback escaping the slice.
            fail("native","ONNX peer did not finish within its declared 10 second bound")
        if r.returncode:
            reason=(r.stderr or "").strip().splitlines()
            fail("native","ONNX peer exit %d%s"%(r.returncode,": "+reason[-1] if reason else ""))
        try: d=int(r.stdout.strip())
        except ValueError:fail("native","invalid ONNX peer observation")
        if d!=n:fail("native","ONNX Runtime identity output differs from the observation")
        return _result(contract,p,d)

def automotive_frame(contract,p,value,provider):
    """Produce/verify only offline synthetic native buffers, never transmit them."""
    import struct
    selected=p.get("profile") if isinstance(p,dict) else None
    profiles={"canfd_linux_abi_u32":1,"canxl_linux_abi_u32":2,"ethernet_local_abi_u32":3}
    if selected not in profiles:fail("native","not an automotive ABI profile")
    p=check_plan(contract,p,selected);n=checked_value(contract,p,value)
    provider.argtypes=[C.c_uint,C.c_uint32,C.POINTER(C.c_uint8),C.c_size_t];provider.restype=C.c_size_t
    out=(C.c_uint8*128)()
    used=provider(profiles[selected],n,out,len(out))
    if used>len(out):fail("native","invalid fixture buffer length")
    data=bytes(out[:used])
    if selected=="canfd_linux_abi_u32":
        expected=struct.pack("=IBBBB",0x100,12,4,0,0)+struct.pack("<I",n)+bytes(60)
        offset=8;endian="little"
    elif selected=="canxl_linux_abi_u32":
        expected=struct.pack("=IBBHI",0x100,0x80,0,64,0)+struct.pack("<I",n)+bytes(60)
        offset=12;endian="little"
    else:
        expected=bytes.fromhex("02000000000102000000000288b5")+struct.pack(">I",n)+bytes(42)
        offset=14;endian="big"
    if data!=expected:fail("native","offline frame fixture differs from declared exact structure")
    return _result(contract,p,int.from_bytes(data[offset:offset+4],endian))

# The FlatBuffers SDK release this slice holds is evidence, not a dependency preference: the encoded
# buffer and the independent table-layout check below are the record of what 25.2.10 produced, so the
# equality guard stays and a newer SDK is refused rather than silently accepted. The refusal names the
# release it holds and the release the interpreter actually resolved, because a reader of a campaign
# finding has to be able to tell "the pin moved" from "this environment never carried the pin".
def flatbuffers_u32(contract,p,value):
    from flatbuffers import Builder,table,number_types,util,__version__
    import struct
    p=check_plan(contract,p,"flatbuffers_table_u32");n=checked_value(contract,p,value)
    if __version__!=_FLATBUFFERS_SDK:
        fail("native",f"flatbuffers {_FLATBUFFERS_SDK} is the pinned SDK for this slice, "
                      f"this interpreter resolves {__version__}")
    b=Builder(64);b.ForceDefaults(True);b.StartObject(1)
    b.PrependUint32Slot(0,n,0)
    root=b.EndObject();b.Finish(root,file_identifier=b"OAIF")
    data=bytes(b.Output())
    if not 16<=len(data)<=64 or not util.BufferHasIdentifier(data,0,b"OAIF"):
        fail("native","unexpected FlatBuffers fixture")
    # Independent bounded check of the canonical table layout before SDK view.
    root=struct.unpack_from("<I",data,0)[0]
    if not 8<=root<=len(data)-8:fail("native","bad root offset")
    back=struct.unpack_from("<i",data,root)[0];vt=root-back
    if not 8<=vt<=root-6:fail("native","bad vtable offset")
    vs,os,field=struct.unpack_from("<HHH",data,vt)
    if vs!=6 or os<8 or field<4 or field+4>os or root+field+4>len(data):
        fail("native","unexpected single-field table layout")
    expected=struct.unpack_from("<I",data,root+field)[0]
    t=table.Table(data,root);o=t.Offset(4)
    if not o:fail("native","missing explicitly encoded value")
    result=t.Get(number_types.Uint32Flags,t.Pos+o)
    if result!=expected:fail("native","independent FlatBuffers check differs")
    if result!=n:fail("native","FlatBuffers table field differs from the observation")
    return _result(contract,p,result)

def arrow_c_data(contract,p,value,provider):
    """Consume the exact trusted local C producer, with explicit release."""
    p=check_plan(contract,p,"arrow_c_data_u32");n=checked_value(contract,p,value)
    class Schema(C.Structure):pass
    class Array(C.Structure):pass
    schema_release=C.CFUNCTYPE(None,C.POINTER(Schema))
    array_release=C.CFUNCTYPE(None,C.POINTER(Array))
    Schema._fields_=[("format",C.c_char_p),("name",C.c_char_p),("metadata",C.c_char_p),
      ("flags",C.c_int64),("n_children",C.c_int64),("children",C.POINTER(C.POINTER(Schema))),
      ("dictionary",C.POINTER(Schema)),("release",schema_release),("private_data",C.c_void_p)]
    Array._fields_=[("length",C.c_int64),("null_count",C.c_int64),("offset",C.c_int64),
      ("n_buffers",C.c_int64),("n_children",C.c_int64),("buffers",C.POINTER(C.c_void_p)),
      ("children",C.POINTER(C.POINTER(Array))),("dictionary",C.POINTER(Array)),
      ("release",array_release),("private_data",C.c_void_p)]
    provider.argtypes=[C.c_uint32,C.POINTER(Schema),C.POINTER(Array)];provider.restype=C.c_int
    s=Schema();a=Array()
    if provider(n,C.byref(s),C.byref(a))!=0:fail("native","Arrow fixture failed")
    try:
        if s.format!=b"I" or s.name!=b"observation" or s.flags or s.n_children or s.dictionary:
            fail("native","unexpected Arrow uint32 schema")
        if (a.length,a.null_count,a.offset,a.n_buffers,a.n_children)!=(1,0,0,2,0) or a.dictionary:
            fail("native","unexpected Arrow array")
        if not a.release or not s.release or not a.buffers or a.buffers[0] or not a.buffers[1]:
            fail("native","unexpected Arrow buffers or ownership")
        carried=C.cast(a.buffers[1],C.POINTER(C.c_uint32))[0]
        if carried!=n:fail("native","Arrow C data buffer differs from the observation")
        return _result(contract,p,carried)
    finally:
        if a.release:a.release(C.byref(a))
        if s.release:s.release(C.byref(s))
        if a.release or s.release:fail("native","Arrow producer failed release contract")

def fmi3_cs(contract,p,value,lib):
    """Exercise exact trusted local FMI C fixture lifecycle; not a general FMU loader."""
    p=check_plan(contract,p,"fmi3_cs_u32");n=checked_value(contract,p,value)
    ptr=C.c_void_p;boolean=C.c_bool;size=C.c_size_t;u32=C.c_uint32;dbl=C.c_double
    def signature(name,args,ret=C.c_int):
        f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
    version=signature("fmi3GetVersion",[],C.c_char_p)
    if version()!=b"3.0":fail("native","unexpected FMI version")
    signature("oaif_fixture_source",[u32],None)(n)
    instantiate=signature("fmi3InstantiateCoSimulation",[C.c_char_p,C.c_char_p,C.c_char_p,
      boolean,boolean,boolean,boolean,C.POINTER(u32),size,ptr,ptr,ptr],ptr)
    instance=instantiate(b"oaif",b"oaif-synthetic-review-token",None,False,False,False,False,None,0,None,None,None)
    if not instance:fail("native","FMI instantiate failed")
    free=signature("fmi3FreeInstance",[ptr],None)
    init=signature("fmi3EnterInitializationMode",[ptr,boolean,dbl,dbl,boolean,dbl])
    exit_init=signature("fmi3ExitInitializationMode",[ptr])
    get=signature("fmi3GetUInt32",[ptr,C.POINTER(u32),size,C.POINTER(u32),size])
    step=signature("fmi3DoStep",[ptr,dbl,dbl,boolean,C.POINTER(boolean),C.POINTER(boolean),C.POINTER(boolean),C.POINTER(dbl)])
    terminate=signature("fmi3Terminate",[ptr])
    ref=u32(1);out=u32()
    try:
        if get(instance,C.byref(ref),1,C.byref(out),1)!=3:fail("native","FMI fixture admitted invalid pre-init read")
        if init(instance,False,0,0,False,0)!=0 or exit_init(instance)!=0:fail("native","FMI init failed")
        bad=u32(2)
        if get(instance,C.byref(bad),1,C.byref(out),1)!=3:fail("native","FMI fixture accepted unknown reference")
        event=boolean();stop=boolean();early=boolean();last=dbl()
        if step(instance,0,0.5,True,C.byref(event),C.byref(stop),C.byref(early),C.byref(last))!=0 or event.value or stop.value or early.value or last.value!=0.5:
            fail("native","FMI fixture step mismatch")
        if get(instance,C.byref(ref),1,C.byref(out),1)!=0:fail("native","FMI read failed")
        if terminate(instance)!=0:fail("native","FMI terminate failed")
        if get(instance,C.byref(ref),1,C.byref(out),1)!=3:fail("native","FMI fixture admitted post-terminate read")
        if out.value!=n:fail("native","FMI Co-Simulation read differs from the observation")
        return _result(contract,p,out.value)
    finally:free(instance)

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

def parquet_column_u32(contract,p,value):
    """Write and read one uint32 column with the pinned Apache Parquet implementation."""
    p=check_plan(contract,p,"parquet_column_u32");n=checked_value(contract,p,value)
    import pyarrow as pa,pyarrow.parquet as pq
    with tempfile.TemporaryDirectory() as td:
        path=str(Path(td)/"observation.parquet")
        pq.write_table(pa.table({"observation":pa.array([n],type=pa.uint32())}),path)
        table=pq.read_table(path)
        if table.schema.field("observation").type!=pa.uint32():
            fail("native","unexpected Parquet logical type")
        column=table.column("observation")
        if table.num_rows!=1 or column.null_count:
            fail("native","unexpected Parquet row count or null")
        if column[0].as_py()!=n:fail("native","Parquet column value differs from the observation")
        return _result(contract,p,column[0].as_py())

GRPC_PROTO=(
    'syntax = "proto3";\n'
    "package oaif.review;\n"
    "message ObservationRequest { uint32 value = 1; }\n"
    "message ObservationReply { uint32 value = 1; }\n"
    "service Observation { rpc Read (ObservationRequest) returns (ObservationReply); }\n")

def _executor():
    from concurrent.futures import ThreadPoolExecutor
    return ThreadPoolExecutor(max_workers=1)

def grpc_unary_u32(contract,p,value):
    """Compile the source-authored service, serve it on loopback and call it once.

    Stubs are generated at exercise time so the exchange runs through the pinned
    gRPC transport and protobuf runtime, not an OAIF-authored frame.
    """
    import sys
    p=check_plan(contract,p,"grpc_unary_u32");n=checked_value(contract,p,value)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        (root/"observation.proto").write_text(GRPC_PROTO,encoding="utf-8")
        from grpc_tools import protoc
        if protoc.main(["oaif","-I",str(root),"--python_out="+str(root),
                        "--grpc_python_out="+str(root),str(root/"observation.proto")])!=0:
            fail("native","gRPC service code generation failed")
        import grpc
        sys.path.insert(0,str(root))
        try:
            import observation_pb2 as pb2,observation_pb2_grpc as pb2g
            class Service(pb2g.ObservationServicer):
                def Read(self,request,context):
                    return pb2.ObservationReply(value=request.value)
            server=grpc.server(_executor())
            pb2g.add_ObservationServicer_to_server(Service(),server)
            # Bind whatever port the transport reserves instead of probing one: a probed number is
            # released the moment the probe closes, so another process can claim it before here.
            bound=server.add_insecure_port("127.0.0.1:0")
            if not bound:fail("native","gRPC refused a loopback bind")
            server.start()
            try:
                with grpc.insecure_channel("127.0.0.1:%d"%bound) as channel:
                    grpc.channel_ready_future(channel).result(timeout=10)
                    reply=pb2g.ObservationStub(channel).Read(
                        pb2.ObservationRequest(value=n),timeout=10)
                    if reply.value!=n:fail("native","gRPC reply differs")
                    return _result(contract,p,reply.value)
            finally:
                server.stop(0)
        finally:
            sys.path.remove(str(root))
            for name in ("observation_pb2","observation_pb2_grpc"):
                sys.modules.pop(name,None)

def zenoh_keyexpr_u32(contract,p,value):
    """One put through a real Zenoh session on the local host, taken by a subscriber."""
    import time
    p=check_plan(contract,p,"zenoh_keyexpr_u32");n=checked_value(contract,p,value)
    import struct
    import zenoh
    # One port for both directions. The measured configuration probed a number, released it, then
    # listened on an unrelated ephemeral port, so the endpoint the session connected to was never
    # the one it held; naming the same probed port for listen and connect turns a number another
    # process claimed into a listen failure the slice reports rather than a silent mismatch.
    port=_loopback_port()
    config=zenoh.Config()
    config.insert_json5("connect/endpoints",'["tcp/127.0.0.1:%d"]'%port)
    config.insert_json5("listen/endpoints",'["tcp/127.0.0.1:%d"]'%port)
    config.insert_json5("scouting/multicast/enabled","false")
    session=zenoh.open(config)
    received=[]
    key="oaif/review/"+p["contract"]["sha256"]+"/"+p["member"]
    try:
        subscriber=session.declare_subscriber(
            key,lambda sample:received.append(
                int.from_bytes(bytes(sample.payload),"little")))
        publisher=session.declare_publisher(key)
        try:
            publisher.put(struct.pack("<I",n))
            deadline=time.time()+10
            while not received and time.time()<deadline:time.sleep(0.02)
        finally:
            publisher.undeclare();subscriber.undeclare()
    finally:
        session.close()
    if len(received)!=1:fail("native","Zenoh delivery did not complete exactly once")
    if received[0]!=n:fail("native","Zenoh sample differs from the observation")
    return _result(contract,p,received[0])

def opcua_variable_u32(contract,p,value):
    """Read and write one UA variable through a real opc.tcp stack on loopback."""
    p=check_plan(contract,p,"opcua_variable_u32");n=checked_value(contract,p,value)
    import asyncio
    from asyncua import Client,Server
    async def exchange():
        port=_loopback_port()
        server=Server();await server.init()
        url="opc.tcp://127.0.0.1:%d"%port
        server.set_endpoint(url);server.set_server_name("OAIF synthetic review")
        index=await server.register_namespace("urn:oaif:review")
        object_node=await server.nodes.objects.add_object(index,"Observation")
        local=await object_node.add_variable(index,"count",0)
        await local.set_writable()
        async with server:
            await asyncio.sleep(0.2)
            async with Client(url) as client:
                remote=await client.nodes.objects.get_child(
                    ["%d:Observation"%index,"%d:count"%index])
                await remote.write_value(n)
                forward=int(await local.read_value())
                await local.write_value(n)
                backward=int(await remote.read_value())
        return forward,backward
    forward,backward=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
    if (forward,backward)!=(n,n):
        fail("native","OPC UA client/server exchange differs from the observation")
    return _result(contract,p,forward)

def _canonical_decimal_scalar():
    from graphql import GraphQLScalarType
    def serialize(value):
        if type(value) is not int or not 0<=value<=0xffffffff:
            raise TypeError("value outside the OAIF uint32 domain")
        return str(value)
    def parse_value(value):
        if not isinstance(value,str) or not re.fullmatch(r"0|[1-9][0-9]{0,9}",value):
            raise TypeError("expected a canonical unsigned decimal token")
        number=int(value)
        if number>0xffffffff:raise TypeError("value outside the OAIF uint32 domain")
        return number
    def parse_literal(node,_visited=None):
        return parse_value(node.value)
    return GraphQLScalarType("OaifUint32",description="OAIF uint32 as canonical decimal",
                             serialize=serialize,parse_value=parse_value,
                             parse_literal=parse_literal)

def graphql_scalar_u32(contract,p,value):
    """Execute a real GraphQL document against a schema carrying the uint32 domain."""
    p=check_plan(contract,p,"graphql_scalar_u32");n=checked_value(contract,p,value)
    from graphql import GraphQLField,GraphQLObjectType,GraphQLSchema,graphql_sync
    scalar=_canonical_decimal_scalar()
    observation=GraphQLObjectType("Observation",lambda:{"count":GraphQLField(scalar)})
    query=GraphQLObjectType("Query",lambda:{"observation":GraphQLField(observation)})
    schema=GraphQLSchema(query,types=[observation,scalar])
    result=graphql_sync(schema,"{ observation { count } }",root_value={"observation":{"count":n}})
    if result.errors:fail("native","GraphQL execution error: %s"%result.errors[0].message)
    returned=result.data["observation"]["count"]
    if returned!=str(n):fail("native","GraphQL projection differs from the observation")
    invalid=graphql_sync(schema,"query($v:OaifUint32!){ observation { count } }",
                         variable_values={"v":"4294967296"},root_value={"observation":{"count":n}})
    if not invalid.errors:fail("native","GraphQL scalar admitted an out-of-domain value")
    return _result(contract,p,int(returned))

def mdf_channel_u32(contract,p,value):
    """Write and read one ASAM MDF measurement file through the pinned implementation."""
    p=check_plan(contract,p,"mdf_channel_u32");n=checked_value(contract,p,value)
    import numpy as np
    from asammdf import MDF,Signal
    with tempfile.TemporaryDirectory() as td:
        path=str(Path(td)/"observation.mf4")
        signal=Signal(np.array([n],dtype=np.uint32),np.array([0.0]),name="count")
        with MDF(version="4.10") as document:
            document.append([signal],comment="OAIF synthetic observation")
            document.save(path,overwrite=True)
        with MDF(path) as stored:
            channel=stored.get("count")
        if np.dtype(channel.samples.dtype).name not in ("uint32","uint64"):
            fail("native","unexpected MDF channel data type")
        if len(channel.samples)!=1:fail("native","unexpected MDF sample count")
        if int(channel.samples[0])!=n:fail("native","MDF channel sample differs from the observation")
        return _result(contract,p,int(channel.samples[0]))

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
    from .dds_types import Observation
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
        if not taken:fail("native","DDS delivery did not complete")
        if int(taken[0].count)!=n:fail("native","DDS sample differs from the observation")
        return _result(contract,p,int(taken[0].count))
    finally:
        # Reverse creation order: an entity is never released before something built on it.
        for entity in reversed(created):_release(entity)

CAPNP_SCHEMA=("@0xde23b4eaaa4a1288;\n"
              "struct Observation @0x8b3d6f42a1c9e057 {\n"
              "  count @0 :UInt32;\n"
              "}\n")
_CAPNP=()

def _capnp_observations():
    """Compile the review schema once: Cap'n Proto registers file IDs process-globally."""
    global _CAPNP
    if not _CAPNP:
        import capnp
        directory=Path(tempfile.mkdtemp(prefix="oaif-capnp-"))
        schema=directory/"observation.capnp"
        schema.write_text(CAPNP_SCHEMA,encoding="utf-8")
        _CAPNP=(capnp.load(str(schema)),directory)
    return _CAPNP[0]

def capnp_canonical_u32(contract,p,value):
    """Compile a source-authored schema with the pinned Cap'n Proto toolchain."""
    p=check_plan(contract,p,"capnp_canonical_u32");n=checked_value(contract,p,value)
    import capnp
    module=_capnp_observations()
    message=module.Observation.new_message(count=n)
    frame=message.to_bytes()
    message.clear_write_flag()
    packed=message.to_bytes_packed()
    with module.Observation.from_bytes(frame) as forward:
        a=int(forward.count)
    b=int(module.Observation.from_bytes_packed(packed).count)
    if a!=n or b!=n:fail("native","Cap'n Proto projection differs from the observation")
    if len(packed)>=len(frame):fail("native","packed Cap'n Proto framing is not compact")
    # The pinned schema compiler owns the uint32 domain, so the refusal is its own.
    try:
        module.Observation.new_message(count=0x100000000)
        fail("native","Cap'n Proto admitted a value beyond uint32")
    except capnp.KjException:
        pass
    return _result(contract,p,a)

def _review_certificate(directory):
    """Issue a single-use self-signed TLS pair so QUIC can run without shipped key material."""
    import datetime
    import ipaddress
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"oaif-review")])
    now=datetime.datetime.now(datetime.timezone.utc)
    certificate=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
                 .public_key(key.public_key()).serial_number(x509.random_serial_number())
                 .not_valid_before(now-datetime.timedelta(days=1))
                 .not_valid_after(now+datetime.timedelta(days=1))
                 .add_extension(x509.SubjectAlternativeName(
                     [x509.DNSName("localhost"),
                      x509.IPAddress(ipaddress.IPv4Address("127.0.0.1"))]),False)
                 .sign(key,hashes.SHA256()))
    cert_path=directory/"review-cert.pem";key_path=directory/"review-key.pem"
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))
    return cert_path,key_path

def quic_datagram_u32(contract,p,value):
    """Exchange one authenticated QUIC connection's DATAGRAM frames over loopback."""
    p=check_plan(contract,p,"quic_datagram_u32");n=checked_value(contract,p,value)
    import asyncio
    import ssl
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        cert_path,key_path=_review_certificate(root)
        async def exchange():
            from aioquic.asyncio import connect,serve
            from aioquic.asyncio.protocol import QuicConnectionProtocol
            from aioquic.quic.configuration import QuicConfiguration
            from aioquic.quic.events import (ConnectionTerminated,DatagramFrameReceived,
                                             HandshakeCompleted)
            from aioquic.quic.exceptions import DatagramFrameCapacityError
            port=_loopback_port()
            server_config=QuicConfiguration(is_client=False)
            server_config.load_cert_chain(str(cert_path),str(key_path))
            server_config.alpn_protocols=["oaif-review"]
            server_config.max_datagram_frame_size=65536
            class Echo(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,DatagramFrameReceived):
                        self.quic_connection.send_datagram_frame(b"oaif:"+event.data)
                        self.transmit()
            box={}
            done=asyncio.Event()
            class Probe(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,HandshakeCompleted):
                        try:
                            capacity=self.quic_connection.get_datagram_frame_capacity()
                            try:
                                self.quic_connection.send_datagram_frame(b"x"*(1+capacity))
                                box["error"]="the QUIC stack accepted an over-capacity datagram"
                            except DatagramFrameCapacityError:
                                pass
                            self.quic_connection.send_datagram_frame(str(n).encode("ascii"))
                            self.transmit()
                        except Exception as exc:
                            box["error"]="QUIC send failed: %s: %s"%(type(exc).__name__,exc)
                            done.set()
                    elif isinstance(event,DatagramFrameReceived):
                        if event.data.startswith(b"oaif:"):
                            box["value"]=event.data[5:].decode("ascii");done.set()
                    elif isinstance(event,ConnectionTerminated):
                        if "value" not in box and "error" not in box:
                            box["error"]="QUIC closed before the echo (code %s)"%event.error_code
                            done.set()
            client_config=QuicConfiguration(is_client=True)
            client_config.alpn_protocols=["oaif-review"]
            client_config.max_datagram_frame_size=65536
            client_config.cadata=cert_path.read_bytes()
            client_config.verify_mode=ssl.CERT_REQUIRED
            server=await serve("127.0.0.1",port,configuration=server_config,
                              create_protocol=Echo)
            try:
                async with connect("127.0.0.1",port,configuration=client_config,
                                   create_protocol=Probe):
                    await asyncio.wait_for(done.wait(),timeout=20)
            finally:
                server.close()
            if "error" in box:fail("native",box["error"])
            return box.get("value")
        got=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
        if got!=str(n):fail("native","QUIC datagram echo differs from the observation")
        return _result(contract,p,n)

def ocpp_j_data_u32(contract,p,value):
    """Carry the observation in an OCPP 2.0.1 DataTransfer pair over a real WebSocket."""
    p=check_plan(contract,p,"ocpp_j_data_u32");n=checked_value(contract,p,value)
    import asyncio
    async def exchange():
        import websockets
        from ocpp.exceptions import OCPPError
        from ocpp.messages import Call,CallResult,unpack,validate_payload
        async def responder(client):
            frame=unpack(await client.recv())
            await validate_payload(frame,"2.0.1")
            if frame.action!="DataTransfer":fail("native","OCPP peer saw an unexpected action")
            await client.send(CallResult(frame.unique_id,
                {"status":"Accepted","data":frame.payload["data"]}).to_json())
        # Ask the transport to reserve its own port and read the assignment back off the listening
        # socket, so the number the client connects to is the number actually listening.
        async with websockets.serve(responder,"127.0.0.1",0) as server:
            port=server.sockets[0].getsockname()[1]
            call=Call("oaif-"+p["contract"]["sha256"][:12],"DataTransfer",
                      {"vendorId":"org.oaif.review","messageId":"observation",
                       "data":str(n)})
            await validate_payload(call,"2.0.1")
            async with websockets.connect("ws://127.0.0.1:%d/oaif"%port) as client:
                await client.send(call.to_json())
                reply=unpack(await client.recv())
            if reply.unique_id!=call.unique_id:fail("native","OCPP response correlation differs")
            if int(reply.payload["data"])!=n:
                fail("native","OCPP response differs from the observation")
        wrong=Call("oaif-wrong","DataTransfer",{"data":str(n)})
        try:
            await validate_payload(wrong,"2.0.1")
            fail("native","OCPP schema validation admitted a missing vendorId")
        except OCPPError:
            pass
        return n
    return _result(contract,p,asyncio.run(asyncio.wait_for(exchange(),timeout=60)))

def canopen_sdo_u32(contract,p,value):
    """Upload and download one CiA 301 unsigned32 object through the pinned SDO stack."""
    p=check_plan(contract,p,"canopen_sdo_u32");n=checked_value(contract,p,value)
    import canopen
    from canopen import objectdictionary as od
    def dictionary():
        entries=od.ObjectDictionary()
        variable=od.Variable("ObservationCount",0x2000)
        variable.data_type=od.UNSIGNED32
        variable.access_type="rw"
        variable.default=0
        entries.add_object(variable)
        return entries
    channel="oaif-"+p["contract"]["sha256"][:12]
    server=canopen.Network()
    server.connect(channel=channel,interface="virtual",receive_own_messages=False)
    node=canopen.LocalNode(0x0A,dictionary())
    node.nmt.state="OPERATIONAL"
    server.add_node(node)
    client=canopen.Network()
    client.connect(channel=channel,interface="virtual",receive_own_messages=False)
    remote=canopen.RemoteNode(0x0A,dictionary())
    client.add_node(remote)
    try:
        node.set_data(0x2000,0,n.to_bytes(4,"little"))
        uploaded=int(remote.sdo[0x2000].raw)
        if uploaded!=n:fail("native","CANopen SDO upload differs from the observation")
        remote.sdo[0x2000].raw=(n^0x5A5A5A5A)
        stored=node.get_data(0x2000,0)
        if bytes(stored)!=(n^0x5A5A5A5A).to_bytes(4,"little"):
            fail("native","CANopen SDO download did not reach the object store")
        return _result(contract,p,uploaded)
    finally:
        client.disconnect()
        server.disconnect()

_UDS_DID=0x0F00

def _uds_codec():
    """ISO 14229 leaves data records opaque, so the four-byte big-endian codec is authored."""
    import struct
    from udsoncan.common.DidCodec import DidCodec
    class Codec(DidCodec):
        def encode(self,value):return struct.pack(">I",value)
        def decode(self,payload):return struct.unpack(">I",payload)[0]
        def __len__(self):return 4
    return Codec()

def _isotp_layer(bus,txid,rxid):
    """Bridge the pinned ISO-TP stack frame type to python-can frames."""
    import can,isotp
    def receive(timeout):
        frame=bus.recv(timeout)
        if frame is None:return None
        return isotp.CanMessage(arbitration_id=frame.arbitration_id,dlc=len(frame.data),
                                data=bytes(frame.data),extended_id=bool(frame.is_extended_id))
    def transmit(message):
        return bus.send(can.Message(arbitration_id=message.arbitration_id,
                                    data=bytearray(message.data),
                                    is_extended_id=bool(message.is_extended_id)))
    return isotp.TransportLayer(rxfn=receive,txfn=transmit,
                                address=isotp.Address(txid=txid,rxid=rxid))

def _uds_reply(payload,codec,state):
    """Answer one UDS request with the pinned library's own request and response framing."""
    from udsoncan import services
    from udsoncan.Request import Request
    from udsoncan.Response import Response
    from udsoncan.ResponseCode import ResponseCode
    request=Request.from_payload(bytes(payload))
    service=request.service
    if service is None:return None
    did=int.from_bytes((request.data or b"")[0:2],"big")
    if service is services.ReadDataByIdentifier:
        if did!=_UDS_DID:
            return Response(service=service,code=ResponseCode.RequestOutOfRange).get_payload()
        return Response(service=service,code=ResponseCode.PositiveResponse,
                        data=did.to_bytes(2,"big")+codec.encode(state["value"])).get_payload()
    if service is services.WriteDataByIdentifier:
        if did!=_UDS_DID:
            return Response(service=service,code=ResponseCode.RequestOutOfRange).get_payload()
        state["value"]=codec.decode(request.data[2:6])
        return Response(service=service,code=ResponseCode.PositiveResponse,
                        data=did.to_bytes(2,"big")).get_payload()
    return Response(service=service,code=ResponseCode.ServiceNotSupported).get_payload()

def uds_isotp_u32(contract,p,value):
    """Read and write one data identifier through ISO 14229 UDS over a real ISO-TP stack."""
    p=check_plan(contract,p,"uds_isotp_u32");n=checked_value(contract,p,value)
    import can
    import threading
    import time
    from udsoncan.client import Client
    from udsoncan.connections import PythonIsoTpConnection
    from udsoncan.exceptions import NegativeResponseException
    from udsoncan.ResponseCode import ResponseCode
    codec=_uds_codec()
    state={"value":0,"stop":False,"error":None}
    channel="oaif-uds-"+p["contract"]["sha256"][:12]
    server=can.Bus(interface="virtual",channel=channel,receive_own_messages=False)
    server_layer=_isotp_layer(server,0x7E8,0x7E0)
    server_layer.start()
    def serve():
        try:
            while not state["stop"]:
                if not server_layer.available():
                    time.sleep(0.002);continue
                reply=_uds_reply(server_layer.recv(),codec,state)
                if reply is not None:server_layer.send(reply)
        # Only an ordinary error is a recorded responder failure. A BaseException here would swallow
        # the interpreter's own shutdown signals and leave the wedge invisible.
        except Exception as exc:
            state["error"]="%s: %s"%(type(exc).__name__,exc)
    peer=threading.Thread(target=serve,daemon=True)
    peer.start()
    client_bus=can.Bus(interface="virtual",channel=channel,receive_own_messages=False)
    conn=PythonIsoTpConnection(_isotp_layer(client_bus,0x7E0,0x7E8))
    try:
        conn.open()
        client=Client(conn,config={"data_identifiers":{_UDS_DID:codec},
                                   "exception_on_negative_response":True,
                                   "p2_timeout":2,"request_timeout":5})
        state["value"]=n
        if int(client.read_data_by_identifier(_UDS_DID).service_data.values[_UDS_DID])!=n:
            fail("native","UDS read differs from the observation")
        state["value"]=0
        if int(client.write_data_by_identifier(_UDS_DID,n).service_data.did_echo)!=_UDS_DID:
            fail("native","UDS write did not echo the data identifier")
        if state["value"]!=n:
            fail("native","UDS write did not reach the review responder")
        try:
            client.ecu_reset(0x01)
            fail("native","UDS answered a service the review responder does not implement")
        except NegativeResponseException as exc:
            if exc.response.code!=ResponseCode.ServiceNotSupported:
                fail("native","UDS refused with an unexpected negative response code")
        refused=False
        try:
            client.read_data_by_identifier(0x10000)
        except ValueError:
            refused=True
        if not refused:
            fail("native","UDS admitted a data identifier beyond 16 bits")
        client.close()
        if state["error"]:fail("native","review UDS responder failed: "+state["error"])
    finally:
        state["stop"]=True
        peer.join(timeout=5)
        conn.close()
        client_bus.shutdown()
        server_layer.stop()
        server.shutdown()
    # After the guard so an in-flight refusal keeps its own reason, and matching the DoIP leg: a
    # responder thread that outlives its own shutdown flag means the review loop is wedged.
    if peer.is_alive():fail("native","the review UDS responder thread never exited")
    return _result(contract,p,n)

_DOIP_VEHICLE=0x0F00
_DOIP_TESTER=0x0E80

def doip_uds_tcp_u32(contract,p,value):
    """Carry one UDS read and write inside ISO 13400 DoIP messages over loopback TCP."""
    p=check_plan(contract,p,"doip_uds_tcp_u32");n=checked_value(contract,p,value)
    import socket
    import struct
    import threading
    from doipclient import DoIPClient
    from doipclient import messages
    from doipclient.client import Parser
    from doipclient.connectors import DoIPClientUDSConnector
    from udsoncan.client import Client
    from udsoncan.exceptions import NegativeResponseException
    from udsoncan.ResponseCode import ResponseCode
    codec=_uds_codec()
    state={"value":0,"stop":False,"error":None,"seen":0,"activation":None}
    def frame(message):
        payload=bytes(message.pack())
        return struct.pack("!BBHI",2,0xFD,message.payload_type,len(payload))+payload
    # The listener reserves its own port and keeps it: probing a number on a socket that is then
    # closed releases it, so another process can claim that number before the real bind happens.
    listener=socket.socket()
    listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    listener.bind(("127.0.0.1",0))
    port=listener.getsockname()[1]
    listener.listen(1)
    # Bounded so a peer that never connects becomes the recorded refusal below rather than a thread
    # parked in accept() until the process exits.
    listener.settimeout(5)
    def answer(link,message):
        if isinstance(message,messages.RoutingActivationRequest):
            state["activation"]=int(message.activation_type)
            link.sendall(frame(messages.RoutingActivationResponse(
                client_logical_address=message.source_address,logical_address=_DOIP_VEHICLE,
                response_code=messages.RoutingActivationResponse.ResponseCode.Success)))
        elif isinstance(message,messages.DiagnosticMessage):
            state["seen"]+=1
            link.sendall(frame(messages.DiagnosticMessagePositiveAcknowledgement(
                source_address=_DOIP_VEHICLE,target_address=message.source_address,ack_code=0)))
            reply=_uds_reply(message.user_data,codec,state)
            if reply is not None:
                link.sendall(frame(messages.DiagnosticMessage(
                    source_address=_DOIP_VEHICLE,target_address=message.source_address,
                    user_data=bytearray(reply))))
    def serve():
        try:
            link,_=listener.accept()
        except OSError as exc:
            state["error"]="review DoIP peer never accepted: %s"%exc
            return
        parser=Parser()
        link.settimeout(0.5)
        try:
            while not state["stop"]:
                try:
                    data=link.recv(4096)
                except socket.timeout:
                    continue
                if not data:break
                parser.push_bytes(data)
                message=parser.read_message(b"")
                while message is not None:
                    answer(link,message)
                    message=parser.read_message(b"")
        except Exception as exc:
            state["error"]="%s: %s"%(type(exc).__name__,exc)
        finally:
            link.close()
    peer=threading.Thread(target=serve,daemon=True)
    peer.start()
    tester=conn=None
    try:
        # Inside the guard: a client that cannot be built or opened still has to release the
        # listener and the responder thread instead of leaving them for the process exit.
        tester=DoIPClient("127.0.0.1",_DOIP_VEHICLE,tcp_port=port,
                          client_logical_address=_DOIP_TESTER)
        conn=DoIPClientUDSConnector(tester)
        conn.open()
        client=Client(conn,config={"data_identifiers":{_UDS_DID:codec},
                                   "exception_on_negative_response":True,
                                   "p2_timeout":3,"request_timeout":5})
        state["value"]=n
        if int(client.read_data_by_identifier(_UDS_DID).service_data.values[_UDS_DID])!=n:
            fail("native","DoIP-carried UDS read differs from the observation")
        state["value"]=0
        if int(client.write_data_by_identifier(_UDS_DID,n).service_data.did_echo)!=_UDS_DID:
            fail("native","DoIP-carried UDS write did not echo the data identifier")
        if state["value"]!=n:
            fail("native","DoIP-carried UDS write did not reach the review responder")
        try:
            client.ecu_reset(0x01)
            fail("native","DoIP-carried UDS answered a service the responder does not implement")
        except NegativeResponseException as exc:
            if exc.response.code!=ResponseCode.ServiceNotSupported:
                fail("native","DoIP-carried UDS refused with an unexpected response code")
        client.close()
        if state["activation"] is None:fail("native","DoIP routing activation never reached the peer")
        if state["seen"]<3:fail("native","DoIP peer saw fewer diagnostic messages than were sent")
        if state["error"]:fail("native","review DoIP responder failed: "+state["error"])
    finally:
        state["stop"]=True
        if conn is not None:conn.close()
        if tester is not None:tester.close()
        listener.close()
        peer.join(timeout=5)
    # After the guard so an in-flight refusal keeps its own reason; a responder thread that still
    # has not exited means the review peer loop is wedged, which is a finding, not a detail.
    if peer.is_alive():fail("native","the review DoIP responder thread never exited")
    return _result(contract,p,n)

_LIN_LDF="""LIN_description_file;
LIN_protocol_version = "2.2";
LIN_language_version = "2.2";
LIN_speed = 19.2 kbps;
Nodes {
    Master: OAIFMaster, 50.0 ms, 10.0 ms;
    Slaves: OAIFSlave;
}
Signals {
    OAIFU32: 32, {0, 0, 0, 0}, OAIFSlave, OAIFMaster;
}
Frames {
    OAIFFrame: 0x30, OAIFSlave, 4 { OAIFU32, 0; }
}
Node_attributes {
    OAIFSlave {
        LIN_protocol = 2.2;
        configured_NAD = 0x01;
        initial_NAD = 0x01;
        product_id = 0x0102, 0x03;
        response_error = OAIFU32;
        P2_min = 50.0 ms;
        ST_min = 50.0 ms;
        N_As_timeout = 60.0 ms;
        N_Cr_timeout = 60.0 ms;
        configurable_frames {
            OAIFFrame;
        }
    }
}
Schedule_tables {
    OAIFTable {
        OAIFFrame delay 20.0 ms;
    }
}
"""

def lin_ldf_signal_u32(contract,p,value):
    """Encode and decode one unsigned32 as a LIN array signal with the pinned LDF toolchain."""
    p=check_plan(contract,p,"lin_ldf_signal_u32");n=checked_value(contract,p,value)
    import ldfparser
    with tempfile.TemporaryDirectory() as directory:
        source=Path(directory)/"oaif.ldf"
        source.write_text(_LIN_LDF,encoding="utf-8")
        network=ldfparser.parse_ldf(str(source))
        if str(network.get_protocol_version())!="2.2" or network.get_baudrate()!=19200:
            fail("native","review LDF did not describe the pinned LIN 2.2 network")
        frame=network.get_unconditional_frame("OAIFFrame")
        signal=network.get_signal("OAIFU32")
        if signal.width!=32 or signal.init_value!=[0,0,0,0]:
            fail("native","review LDF did not describe a 32-bit array signal")
        if frame.frame_id!=0x30 or frame.length!=4:
            fail("native","review LDF did not describe the pinned frame identity and length")
        published=[node.name for node in [signal.publisher]+signal.subscribers]
        if published!=["OAIFSlave","OAIFMaster"]:
            fail("native","review LDF did not bind the signal between the master and the slave")
        entry=network.get_schedule_table("OAIFTable").schedule[0]
        if entry.frame.name!="OAIFFrame" or abs(entry.delay-0.02)>1e-9:
            fail("native","review LDF schedule table does not dispatch the observation frame")
        payload=[(n>>24)&255,(n>>16)&255,(n>>8)&255,n&255]
        encoded=bytes(frame.encode({"OAIFU32":payload}))
        if encoded!=bytes(payload):
            fail("native","LIN signal bytes differ from the authored big-endian layout")
        if int.from_bytes(bytes(frame.decode(bytearray(encoded))["OAIFU32"]),"big")!=n:
            fail("native","LIN frame roundtrip differs from the observation")
        for outside in ([0,0,0,256],[0,0,0,-1],[1,2,3]):
            if not _refused(lambda outside=outside: frame.encode({"OAIFU32":outside}),"ldfparser"):
                fail("native","LIN codec accepted the out-of-domain signal value %r"%(outside,))
    return _result(contract,p,n)

_REQIF_STAMP="2026-12-19T00:00:00"

def reqif_attribute_u32(contract,p,value):
    """Write one uint32 into a ReqIF document and re-read it with the pinned writer and parser."""
    p=check_plan(contract,p,"reqif_attribute_u32");n=checked_value(contract,p,value)
    import io
    from lxml import etree
    from pyreqif import pyreqif as model,rif
    observations=sorted({0,n})
    document=model.doc()
    document.addHeader({"identifier":"oaif-"+p["contract"]["sha256"][:12],"sourceToolId":"oaif-review",
                        "title":"OAIF uint32 review","creationTime":_REQIF_STAMP,"comment":"review only"})
    document.addDatatype({"identifier":"dt-u32","type":"string","longName":"unsigned32",
                          "lastChange":_REQIF_STAMP})
    document.addRequirementType({"identifier":"rt-u32","longName":"unsigned32 type",
                                 "lastChange":_REQIF_STAMP,
                                 "attr-u32":{"identifier":"attr-u32","type":"string","typeRef":"dt-u32",
                                             "lastChange":_REQIF_STAMP,"longName":"value",
                                             "multiValued":False}})
    for candidate in observations:
        document.addRequirement({"identifier":"req-%d"%candidate,"longName":"value-%d"%candidate,
                                 "typeRef":"rt-u32","lastChange":_REQIF_STAMP,
                                 "values":{"attr-u32":{"attributeRef":"attr-u32","type":"string",
                                                       "content":str(candidate)}}})
    stream=io.BytesIO()
    rif.dump(document,stream)
    encoded=stream.getvalue()
    for marker in (b"REQ-IF",b"DATATYPE-DEFINITION-STRING",b"SPEC-OBJECT-TYPE-REF",
                   b"ATTRIBUTE-VALUE-XHTML"):
        if marker not in encoded:
            fail("native","pinned ReqIF writer omitted the %s declaration"%marker.decode("ascii"))
    second=io.BytesIO()
    rif.dump(document,second)
    if second.getvalue()!=encoded:
        fail("native","pinned ReqIF writer is not deterministic for one document")
    stream.seek(0)
    parsed=rif.load(stream)
    if len(list(parsed.requirementList))!=len(observations):
        fail("native","re-parsed ReqIF document does not hold the review requirements")
    recovered={}
    for candidate in observations:
        item=parsed.getReqById("req-%d"%candidate).values[0].toDict()
        if item["attributeRef"]!="attr-u32" or item["type"]!="embeddedDoc":
            fail("native","re-parsed ReqIF attribute is not the pinned embedded value")
        recovered[candidate]="".join(etree.fromstring(item["content"]).itertext())
    if recovered!={candidate:str(candidate) for candidate in observations}:
        fail("native","ReqIF attribute values differ from the observations")
    return _result(contract,p,n)

_ETSITS_ASN="""ItsPduHeader DEFINITIONS AUTOMATIC TAGS ::= BEGIN
StationID ::= INTEGER (0..4294967295)
CauseCode ::= INTEGER { unknown(0) } (0..255)
SubCauseCode ::= INTEGER (0..255)
Longitude ::= INTEGER (-1800000000..1800000001)
Latitude ::= INTEGER (-900000000..900000000)
PathPoint ::= SEQUENCE { lon Longitude, lat Latitude }
Traces ::= SEQUENCE (SIZE (1..2)) OF PathPoint
HighWayVehicleCollision ::= SEQUENCE { cause CauseCode, sub SubCauseCode OPTIONAL, path Traces }
Cam ::= SEQUENCE { stationID StationID, collision HighWayVehicleCollision }
ItsPdu ::= SEQUENCE { messageId INTEGER (0..255), cam Cam }
END
"""

_ETSITS_VECTORS={0:"020000000003dad26ef49ad276e935a4e902b5a4e906",
                 1:"020000000103dad26ef49ad276e935a4e902b5a4e906",
                 305419896:"021234567803dad26ef49ad276e935a4e902b5a4e906",
                 4294967295:"02ffffffff03dad26ef49ad276e935a4e902b5a4e906"}

_J2735_ASN="""DsrcMsg DEFINITIONS AUTOMATIC TAGS ::= BEGIN
MsgCount ::= INTEGER (0..127)
RouteId ::= INTEGER (0..4194303)
StationID ::= INTEGER (0..4294967295)
PathPoint ::= SEQUENCE { lon INTEGER (-131072..131071), lat INTEGER (-131072..131071) }
Inputs ::= SEQUENCE (SIZE (1..3)) OF PathPoint
Bsm ::= SEQUENCE { cnt MsgCount, id StationID, route RouteId, pts Inputs }
DsrcMsg ::= CHOICE { bsm Bsm, unknown NULL }
END
"""

_J2735_VECTORS={0:"6000000000fffffd00003ffff800020001",
                1:"6000000001fffffd00003ffff800020001",
                305419896:"6012345678fffffd00003ffff800020001",
                4294967295:"60fffffffffffffd00003ffff800020001"}

def _asn_compile(text,variant):
    """Use only the pinned compiler release the byte vectors were measured against."""
    import asn1tools
    if getattr(asn1tools,"__version__",None)!="0.169.0":
        fail("native","the pinned ASN.1 compiler release is not 0.169.0")
    return asn1tools.compile_string(text,variant)

# Exception names that can only mean the probe never reached the pinned library: a vanished global,
# a vanished dependency or malformed authored source. Counting one as "the library refused the input"
# turns a broken runner into a passing review, so a refusal probe reports these instead of recording
# them. TypeError and AttributeError are deliberately absent -- several pinned codecs refuse an
# out-of-domain observation with exactly those names, so treating them as a broken probe would invent
# findings the reviewed texts do not support.
BROKEN_PROBE=(NameError,ImportError,SyntaxError)

# The refusal vocabulary of every pinned library a refusal probe drives, as (module, attribute) rows,
# one of which may carry the refusal text as a third element. Classifying a probe against the library
# it actually calls is what turns "the library refused this input" into a claim about the library: an
# exception the row does not name is an unrelated failure of the runner, and counting one as a refusal
# lets a slice that never reached its pinned library record a pass. Each row was measured against the
# release the slice pins, on the probe this module issues, not inferred from what the library documents.
#
#   asn1tools 0.169.0          every codec refusal descends asn1tools.Error. The negative station
#                              identifier probe never reaches a constraint check: the compiler formats
#                              the value as hex and dies as binascii.Error inside its own path, so that
#                              name is carried as the measured shape of the refusal in this release, and
#                              a release that refuses through Error instead still matches.
#   ldfparser 0.26.0           the frame codec delegates signal packing to bitstruct 8.24.0, which
#                              refuses a width or element-count violation as bitstruct.Error -- neither
#                              a ValueError nor a TypeError, so a vocabulary chosen from the usual codec
#                              names would have missed it.
#   can 4.6.1 / can-j1939 2.0.12  an oversized PDU is refused while the stack builds its message, as a
#                              bare ValueError from the frame length check.
#   pyxcp 0.31.0               the model is construct 2.10.70 based: a build with no byte-order context
#                              is a KeyError from the context lookup, an unresolvable size or a short
#                              stream is a construct.ConstructError, and the two transport helpers raise
#                              ValueError and TypeError from their own code.
#   franca-idl 0.1.11          the parsed views are read-only slots, refused as AttributeError, whose
#                              exact text the slice pins below.
#
# scapy 2.8.0 is the one row that needs more than a name: the pinned EtherCAT model answers with a bare
# Exception, so declaring only the class would leave that probe as unbounded as the catch-all it
# replaces, and the measured text is what bounds it.
PROBE_REFUSALS={
    "asn1tools":(("asn1tools","Error"),("binascii","Error")),
    "can-j1939":(("builtins","ValueError"),),
    "franca_idl":(("builtins","AttributeError"),),
    "ldfparser":(("bitstruct","Error"),),
    "pyxcp":(("construct","ConstructError"),("builtins","KeyError"),
             ("builtins","ValueError"),("builtins","TypeError")),
    "scapy":(("builtins","Exception","missing Ether layer"),),
}

def _probe_refusal_vocabulary(adapter):
    """Resolve one adapter's declared rows into exception classes, refusing a row that cannot stand.

    Resolution happens before the probe is guarded on purpose. A row naming nothing, or naming a name in
    ``BROKEN_PROBE``, is a declaration that would turn every broken runner into a wall of recorded
    refusals, and a report raised from inside the guard that provokes it never reaches the campaign.
    """
    import importlib
    declared=PROBE_REFUSALS.get(adapter)
    if not declared:
        fail("native",f"the refusal probe for {adapter} declares no refusal vocabulary")
    classes=[]
    text=None
    for row in declared:
        kind=getattr(importlib.import_module(row[0]),row[1],None)
        if not isinstance(kind,type) or not issubclass(kind,Exception):
            fail("native",f"the refusal row {row[0]}.{row[1]} for {adapter} names no exception class")
        if issubclass(kind,BROKEN_PROBE):
            fail("native",f"the refusal row {row[0]}.{row[1]} for {adapter} names a broken-probe exception, which no probe may count as a refusal")
        if len(row)>2:
            text=row[2]
        classes.append(kind)
    return tuple(classes),text

def _refused(action,adapter):
    """True only when the pinned library named by ``adapter`` rejected the probe in its recorded way.

    A name in ``BROKEN_PROBE`` means the probe never reached the library, which is a broken slice
    rather than a refusal, so it is reported with its class name instead of counted as evidence that
    an input was refused. A name outside that adapter's declared row is an unrelated failure of the
    runner and is reported the same way: the oracle holds no evidence that the library answered.
    ``InvalidContract`` is never a refusal even where a row declares ``ValueError``, because it is this
    checker's own report and a probe can raise it only by failing inside the guard built to catch it.
    """
    classes,text=_probe_refusal_vocabulary(adapter)
    try:
        action()
    except BROKEN_PROBE as exc:
        fail("native",f"a refusal probe raised {type(exc).__name__}: {exc} before the pinned library answered")
    except InvalidContract as exc:
        fail("native",f"a refusal probe for {adapter} reported {exc} instead of the pinned library answering")
    except classes as exc:
        if text is not None and text not in str(exc):
            fail("native",f"a refusal probe for {adapter} raised {type(exc).__name__}: {exc}, which is not the measured refusal {text!r}")
        return True
    except Exception as exc:
        fail("native",f"a refusal probe for {adapter} raised {type(exc).__name__}: {exc}, which is not a refusal {adapter} states")
    return False

def etsi_its_cam_uper_u32(contract,p,value):
    """Carry one observation as an ETSI ITS CAM station identifier in UPER and BER framing."""
    p=check_plan(contract,p,"etsi_its_cam_uper_u32");n=checked_value(contract,p,value)
    uper=_asn_compile(_ETSITS_ASN,"uper");ber=_asn_compile(_ETSITS_ASN,"ber")
    def message(station,sub=None):
        collision={"cause":7,"path":[{"lon":-5678,"lat":1234},{"lon":5,"lat":6}]}
        if sub is not None:
            collision["sub"]=sub
        return {"messageId":2,"cam":{"stationID":station,"collision":collision}}
    observation=message(n)
    frames=uper.encode("ItsPdu",observation)
    if n in _ETSITS_VECTORS and frames.hex()!=_ETSITS_VECTORS[n]:
        fail("native","ETSI ITS UPER framing differs from the pinned byte vector")
    if uper.decode("ItsPdu",frames)!=observation:
        fail("native","ETSI ITS UPER roundtrip differs from the observation")
    explicit=message(n,3)
    explicit_frames=uper.encode("ItsPdu",explicit)
    if explicit_frames==frames or uper.decode("ItsPdu",explicit_frames)!=explicit:
        fail("native","ETSI ITS optional sub-cause member is not carried distinctly")
    ber_frames=ber.encode("ItsPdu",observation)
    if ber.decode("ItsPdu",ber_frames)!=observation or ber_frames==frames:
        fail("native","ETSI ITS BER roundtrip differs from the observation or from UPER framing")
    if not _refused(lambda: ber.decode("ItsPdu",frames),"asn1tools"):
        fail("native","ETSI ITS BER decoder accepted UPER framing")
    if not _refused(lambda: uper.decode("ItsPdu",frames[:-1]),"asn1tools"):
        fail("native","ETSI ITS UPER decoder accepted a truncated message")
    if not _refused(lambda: uper.encode("ItsPdu",message(-1)),"asn1tools"):
        fail("native","ETSI ITS compiler accepted a negative station identifier")
    return _result(contract,p,n)

def sae_j2735_bsm_uper_u32(contract,p,value):
    """Carry one observation as a J2735 station identifier inside a BSM choice alternative."""
    p=check_plan(contract,p,"sae_j2735_bsm_uper_u32");n=checked_value(contract,p,value)
    uper=_asn_compile(_J2735_ASN,"uper");ber=_asn_compile(_J2735_ASN,"ber")
    def message(station):
        return ("bsm",{"cnt":96,"id":station,"route":4194303,
                       "pts":[{"lon":-131072,"lat":131071},{"lon":0,"lat":1}]})
    observation=message(n)
    frames=uper.encode("DsrcMsg",observation)
    if n in _J2735_VECTORS and frames.hex()!=_J2735_VECTORS[n]:
        fail("native","SAE J2735 UPER framing differs from the pinned byte vector")
    if uper.decode("DsrcMsg",frames)!=observation:
        fail("native","SAE J2735 UPER roundtrip differs from the observation")
    if uper.decode("DsrcMsg",uper.encode("DsrcMsg",("unknown",None)))!=("unknown",None):
        fail("native","SAE J2735 unfavoured choice alternative does not survive the codec")
    ber_frames=ber.encode("DsrcMsg",observation)
    if ber.decode("DsrcMsg",ber_frames)!=observation or ber_frames==frames:
        fail("native","SAE J2735 BER roundtrip differs from the observation or from UPER framing")
    if not _refused(lambda: ber.decode("DsrcMsg",frames),"asn1tools"):
        fail("native","SAE J2735 BER decoder accepted UPER framing")
    if uper.decode("DsrcMsg",ber_frames)==observation:
        fail("native","SAE J2735 UPER decoder reproduced BER framing")
    if not _refused(lambda: uper.decode("DsrcMsg",frames[:-1]),"asn1tools"):
        fail("native","SAE J2735 UPER decoder accepted a truncated message")
    return _result(contract,p,n)

_J1939_SINGLE=0x18FE0010
_J1939_TP_CM=0x18ECFF10
_J1939_TP_DT=0x1CEBFF10
_J1939_PGN=0xFE00

def _j1939_node(address):
    """Bring up one in-process ECU with a pinned-stack controller application."""
    import j1939
    ecu=j1939.ElectronicControlUnit()
    ecu.connect(interface="virtual",receive_own_messages=True)
    ca=j1939.ControllerApplication(j1939.Name(),device_address_preferred=address,
                                   bypass_address_claim=True)
    ecu.add_ca(controller_application=ca)
    ca.start()
    return (ecu,ca)

def _j1939_settle(predicate,deadline=6.0):
    import time
    end=time.time()+deadline
    while time.time()<end:
        if predicate():
            return True
        time.sleep(0.02)
    return False

def j1939_tp_bam_u32(contract,p,value):
    """Carry one observation between two in-process J1939 ECUs single-frame and multi-page."""
    p=check_plan(contract,p,"j1939_tp_bam_u32");n=checked_value(contract,p,value)
    import threading, time
    import can, j1939
    if j1939.__version__!="2.0.12":
        fail("native","the J1939 slice needs the pinned can-j1939 2.0.12, found %s"%j1939.__version__)
    head=[(n>>24)&255,(n>>16)&255,(n>>8)&255,n&255]
    short=bytearray(head)
    two=bytearray(head+[0xA5]*5)
    six=bytearray(head+[0xA5]*36)
    raw=[]
    stop=threading.Event()
    tap=can.Bus(interface="virtual",receive_own_messages=False)
    def poll():
        while not stop.is_set():
            frame=tap.recv(0.05)
            if frame is not None:
                raw.append((frame.arbitration_id,len(frame.data),frame.is_extended_id))
    thread=threading.Thread(target=poll,daemon=True)
    thread.start()
    nodes=[]
    try:
        for address in (0x10,0x11):
            nodes.append(_j1939_node(address))
        hits=[]
        nodes[1][0].subscribe(lambda priority,pgn,src,stamp,data:
                              hits.append((priority,pgn,src,bytes(data))))
        def exchange(payload,frames):
            hits.clear(); raw.clear()
            if nodes[0][1].send_pgn(0,0xFE,0x00,6,bytearray(payload))is not True:
                fail("native","the pinned stack refused to queue the review PDU")
            if not _j1939_settle(lambda: len(hits)>=1 and len(raw)>=frames):
                fail("native","the peer ECU and the passive tap never saw the whole review exchange")
            return (list(hits),list(raw))
        one=[(_J1939_SINGLE,4,True)]
        got,frames=exchange(short,1)
        if got!=[(6,_J1939_PGN,0x10,bytes(short))] or frames!=one:
            fail("native","the single-frame exchange differs from the measured J1939-21 result")
        cm_dt=[(_J1939_TP_CM,8,True)]
        got,frames=exchange(two,3)
        if got!=[(7,_J1939_PGN,0x10,bytes(two))] or frames!=cm_dt+[(_J1939_TP_DT,8,True)]*2:
            fail("native","the nine-byte PDU did not use one TP.CM and two TP.DT frames")
        got,frames=exchange(six,7)
        if got!=[(7,_J1939_PGN,0x10,bytes(six))] or frames!=cm_dt+[(_J1939_TP_DT,8,True)]*6:
            fail("native","the forty-byte PDU did not use one TP.CM and six TP.DT frames")
        census=cm_dt+[(_J1939_TP_DT,8,True)]*6
        for _ in range(3):
            got,frames=exchange(six,7)
            if got!=[(7,_J1939_PGN,0x10,bytes(six))] or frames!=census:
                fail("native","the multi-page exchange is not repeatable for one observation")
        filtered=[]
        nodes[1][0].subscribe(lambda priority,pgn,src,stamp,data: filtered.append(pgn),
                              device_address=0x99)
        exchange(six,7)
        if filtered!=[_J1939_PGN]:
            fail("native","a destination-filtered subscriber did not receive the broadcast PDU")
        raw.clear(); hits.clear()
        if not _refused(lambda: nodes[0][1].send_pgn(0,0xFE,0x00,6,bytearray(2000)),"can-j1939"):
            fail("native","the pinned stack accepted a payload beyond its transport capacity")
        time.sleep(0.4)
        if raw or hits:
            fail("native","the refused oversized payload still reached the review network")
    finally:
        stop.set()
        thread.join(timeout=2)
        tap.shutdown()
        for ecu,ca in nodes:
            ca.stop()
            ecu.disconnect()
    return _result(contract,p,n)
_A2A_SDK="1.4.1"
_A2A_CARD_NAME="oaif-review-agent"
_A2A_RPC="/"
_A2A_CARD_PATH="/.well-known/agent-card.json"
_A2A_HOST="oaif.invalid"

def _a2a_card(binding):
    """Build one spec-shaped agent card for the pinned server and the pinned client to agree on."""
    from a2a import types
    from a2a.utils.constants import PROTOCOL_VERSION_1_0
    return types.AgentCard(name=_A2A_CARD_NAME,
        description="Returns one uint32 observation as an artifact through the A2A task lifecycle",
        version=PROFILE_VERSION,
        supported_interfaces=[types.AgentInterface(url="http://"+_A2A_HOST,
            protocol_binding=binding,protocol_version=PROTOCOL_VERSION_1_0)],
        capabilities=types.AgentCapabilities(streaming=True),
        default_input_modes=["text/plain"],default_output_modes=["text/plain"],
        skills=[types.AgentSkill(id="oaif.observation",name="observation",
            description="Echoes the received observation back as an artifact",tags=["oaif"],
            input_modes=["text/plain"],output_modes=["text/plain"])])

def _a2a_executor():
    """The smallest agent that uses the pinned task lifecycle rather than shortcutting it."""
    from a2a.server.agent_execution import AgentExecutor

    class Review(AgentExecutor):
        def __init__(self):
            self.seen=[]

        async def execute(self,context,queue):
            from a2a import types
            from a2a.server.tasks import TaskUpdater
            text=context.get_user_input()
            self.seen.append((context.task_id,context.context_id,text))
            updater=TaskUpdater(queue,context.task_id,context.context_id)
            if context.current_task is None:
                await queue.enqueue_event(types.Task(id=context.task_id,
                    context_id=context.context_id,status=types.TaskStatus(
                        state=types.TaskState.Value("TASK_STATE_SUBMITTED"))))
            await updater.submit()
            await updater.start_work()
            await updater.add_artifact(parts=[types.Part(text=text)],name="observation")
            await updater.complete()

        async def cancel(self,context,queue):
            from a2a.server.tasks import TaskUpdater
            await TaskUpdater(queue,context.task_id,context.context_id).cancel()

    return Review()

def _a2a_transport(app,records):
    """Serve the pinned stack through ASGI so every framed call is counted and no socket exists."""
    import httpx
    inner=httpx.ASGITransport(app=app)

    class Tap(httpx.AsyncBaseTransport):
        async def handle_async_request(self,request):
            records.append((request.method,request.url.host,request.url.path,
                            bytes(request.content)))
            return await inner.handle_async_request(request)

    return Tap()

def _a2a_artifacts(task):
    return [(a.name,[part.text for part in a.parts]) for a in task.artifacts]

async def _a2a_exchange(n):
    """Drive one observation through the pinned A2A client and server and keep the frames."""
    import importlib.metadata
    import json
    import httpx
    from a2a import types
    from a2a.client import ClientConfig, create_client
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.utils.constants import TransportProtocol
    from starlette.applications import Starlette
    found=importlib.metadata.version("a2a-sdk")
    if found!=_A2A_SDK:
        fail("native","the A2A slice needs the pinned a2a-sdk %s, found %s"%(_A2A_SDK,found))
    text=str(n)
    card=_a2a_card(TransportProtocol.JSONRPC.value)
    agent=_a2a_executor()
    app=Starlette(routes=[*create_agent_card_routes(card),
        *create_jsonrpc_routes(DefaultRequestHandler(agent_executor=agent,
            task_store=InMemoryTaskStore(),agent_card=card),rpc_url=_A2A_RPC)])
    calls=[]
    client=httpx.AsyncClient(transport=_a2a_transport(app,calls),base_url="http://"+_A2A_HOST)
    completed=types.TaskState.Value("TASK_STATE_COMPLETED")
    try:
        session=await create_client(card,client_config=ClientConfig(httpx_client=client,
                                                                    streaming=False))
        async def send(body):
            return [r async for r in session.send_message(types.SendMessageRequest(
                message=types.Message(message_id="oaif-message",
                    role=types.Role.Value("ROLE_USER"),parts=[types.Part(text=body)])))]
        first=await send(text)
        if len(calls)!=1:
            fail("native","the first A2A exchange did not stay on the in-process transport")
        method,host,path,body=calls[0]
        envelope=json.loads(body)
        if (method,path)!=(b"POST".decode(),_A2A_RPC) or host!=_A2A_HOST:
            fail("native","the pinned client addressed the review agent somewhere other than its card")
        if envelope.get("jsonrpc")!="2.0" or envelope.get("method")!="SendMessage" \
                or text not in body.decode():
            fail("native","the observation never reached the wire as an A2A JSON-RPC 2.0 SendMessage")
        if len(first)!=1 or first[0].WhichOneof("payload")!="task":
            fail("native","the pinned server did not answer with an A2A task")
        task=first[0].task
        if task.status.state!=completed:
            fail("native","the review A2A task never reached the completed state")
        if _a2a_artifacts(task)!=[("observation",[text])]:
            fail("native","the A2A artifact differs from the observation")
        if agent.seen!=[(task.id,task.context_id,text)]:
            fail("native","the pinned server never handed the observation to the review agent")
        again=await session.get_task(types.GetTaskRequest(id=task.id))
        if again.id!=task.id or again.status.state!=completed or _a2a_artifacts(again) \
                !=[("observation",[text])]:
            fail("native","A2A tasks/get does not return the review task unchanged")
        second=await send(text)
        other=second[0].task
        if second[0].WhichOneof("payload")!="task" or other.id==task.id \
                or _a2a_artifacts(other)!=[("observation",[text])]:
            fail("native","the A2A task lifecycle is not a repeatable per-request exchange")
        discovery=await client.get(_A2A_CARD_PATH)
        published=discovery.json()
        if discovery.status_code!=200 or published.get("name")!=_A2A_CARD_NAME \
                or published.get("version")!=PROFILE_VERSION:
            fail("native","the pinned server does not publish the agent card its client used")
        interfaces=published.get("supportedInterfaces",[])
        if [i.get("protocolBinding") for i in interfaces]!=[TransportProtocol.JSONRPC.value] \
                or [i.get("url") for i in interfaces]!=["http://"+_A2A_HOST]:
            fail("native","the published agent card does not advertise the review transport")
        before=len(calls)
        rejected=await client.post(_A2A_RPC,json={"jsonrpc":"2.0","id":"oaif-reject",
                                                  "method":"NoSuchMethod"})
        if rejected.json().get("jsonrpc")!="2.0" \
                or rejected.json().get("error",{}).get("code")!=-32601:
            fail("native","the pinned server accepted an unknown A2A JSON-RPC method")
        broken=await client.post(_A2A_RPC,content=b"{",
                                 headers={"content-type":"application/json"})
        if broken.json().get("error",{}).get("code")!=-32700:
            fail("native","the pinned server accepted a truncated JSON-RPC body")
        empty=False
        try:
            await session.send_message(types.SendMessageRequest(
                message=types.Message(message_id="oaif-empty",
                    role=types.Role.Value("ROLE_USER"),parts=[])))
        except BROKEN_PROBE as exc:
            fail("native",f"the empty-parts probe raised {type(exc).__name__}: {exc} before the pinned stack answered")
        except Exception:
            empty=True
        if not empty:
            fail("native","the pinned stack accepted an A2A message carrying no parts")
        if len(calls)<=before:
            fail("native","the refused A2A requests never reached the review server")
        if [c[1] for c in calls].count(_A2A_HOST)!=len(calls) \
                or any(c[2] not in (_A2A_RPC,_A2A_CARD_PATH) for c in calls):
            fail("native","part of the A2A exchange left the pinned in-process transport")
        stranded=False
        try:
            await create_client(_a2a_card("oaif-unbound"),
                                client_config=ClientConfig(httpx_client=client,streaming=False))
        except ValueError:
            stranded=True
        if not stranded:
            fail("native","the pinned client negotiated a transport the agent does not serve")
    finally:
        await client.aclose()

def _a2a_observation_exchange(n):
    """Run the async A2A exchange from the synchronous slice, importing asyncio only for this."""
    import asyncio
    asyncio.run(_a2a_exchange(n))

def a2a_jsonrpc_u32(contract,p,value):
    """Carry one observation through the pinned A2A JSON-RPC server and client inside one process."""
    return _exchange_slice(contract,p,value,"a2a_jsonrpc_u32")

_UAMQP="1.6.11"

def _amqp_bytes(message):
    """Flatten the pinned codec's encoded output, which is returned in chunks."""
    raw=message.encode_message()
    if isinstance(raw,(bytes,bytearray)):return bytes(raw)
    return b"".join(bytes(part) for part in raw)

def _amqp_exchange(n):
    """Encode one observation as an AMQP 1.0 message and dissect it again."""
    import importlib.metadata as metadata
    from uamqp import Message,MessageBodyType
    if metadata.version("uamqp")!=_UAMQP:
        fail("native",f"uamqp {_UAMQP} is the pinned AMQP 1.0 implementation, found {metadata.version('uamqp')}")
    props={"oaif":"observation","profile":"amqp1_message_u32"}
    data=_amqp_bytes(Message(body=[[b"observation",n]],application_properties=props))
    if not data.startswith(b"\x00\x53\x74"):
        fail("native","the encoded message does not open with the AMQP 1.0 Data section descriptor")
    if _amqp_bytes(Message(body=[[b"observation",n]],application_properties=props))!=data:
        fail("native","encoding the same message twice produced different bytes")
    back=Message.decode_from_bytes(data)
    if back.get_data()!=[[b"observation",n]]:
        fail("native",f"the dissected message body is {back.get_data()!r}")
    seen={k.decode("ascii"):v.decode("ascii") for k,v in back.application_properties.items()}
    if seen!=props:
        fail("native",f"the dissected application properties are {seen!r}")
    value=_amqp_bytes(Message(body=n,body_type=MessageBodyType.Value))
    if not value.startswith(b"\x00\x53\x77"):
        fail("native","the value body did not produce an AMQP 1.0 AmqpValue section")
    if Message.decode_from_bytes(value).get_data()!=n:
        fail("native","the AmqpValue section did not carry the observation back")
    sections=_amqp_bytes(Message(body=[[b"observation",n],[b"echo",n]]))
    if Message.decode_from_bytes(sections).get_data()!=[[b"observation",n],[b"echo",n]]:
        fail("native","a second data section was not carried through the codec")
    widest=_amqp_bytes(Message(body=[[b"observation",4294967295]]))
    narrowest=_amqp_bytes(Message(body=[[b"observation",0]]))
    if len(widest)<=len(narrowest):
        fail("native","the encoded size did not depend on the encoded integer")
    for blob in (b"",b"\xff"*16):
        refused=False
        try:
            Message.decode_from_bytes(blob)
        except ValueError:
            refused=True
        if not refused:
            fail("native","an undecodable buffer was dissected without refusal")
    try:
        _amqp_bytes(Message(body=[[b"observation",n]],header={"ttl":60000}))
        fail("native","the pinned codec accepted a plain dictionary header")
    except AttributeError:
        pass

def amqp1_message_u32(contract,p,value):
    """Encode and dissect one observation with the pinned AMQP 1.0 message codec."""
    return _exchange_slice(contract,p,value,"amqp1_message_u32")


_SCAPY="2.8.0"

def _scapy_pinned():
    """Refuse any scapy other than the pinned automotive message model."""
    import importlib.metadata as metadata
    found=metadata.version("scapy")
    if found!=_SCAPY:
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, found {found}")

def _someip_message(**over):
    """The reviewed SOME/IP request header with one field replaced."""
    from scapy.contrib.automotive.someip import SOMEIP
    fields=dict(srv_id=0x1234,sub_id=0x5678,client_id=0x0003,session_id=0x0004,
                proto_ver=1,iface_ver=1,msg_type=0,retcode=0)
    fields.update(over)
    return SOMEIP(**fields)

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

def _someip_exchange(n):
    """Carry one observation through the pinned SOME/IP model and dissect it again."""
    from scapy.contrib.automotive.someip import SOMEIP,SDEntry_Service
    _scapy_pinned()
    payload=n.to_bytes(4,"big")
    b=bytes(_someip_message()/payload)
    if len(b)!=20:fail("native",f"the encoded message is {len(b)} bytes rather than a sixteen-byte header plus four payload bytes")
    if b[:4]!=bytes.fromhex("12345678"):fail("native",f"the message opens with {b[:4].hex()} rather than the reviewed service and method identifiers")
    if int.from_bytes(b[4:8],"big")!=12:fail("native",f"the length field reads {int.from_bytes(b[4:8],'big')} rather than the eight-byte tail plus four payload bytes")
    if b[16:]!=payload:fail("native","the observation is not carried in the last four bytes of the message")
    if bytes(_someip_message()/payload)!=b:fail("native","encoding the same message twice produced different bytes")
    back=SOMEIP(b)
    if back.name!="SOME/IP":fail("native",f"the dissected layer is {back.name!r} rather than a SOME/IP message")
    if bytes(back)!=b:fail("native","the dissected message does not re-serialise byte-for-byte")
    head=(back.getfieldval("srv_id"),back.getfieldval("sub_id"),back.getfieldval("client_id"),
          back.getfieldval("session_id"),back.getfieldval("proto_ver"),back.getfieldval("iface_ver"),
          back.getfieldval("msg_type"),back.getfieldval("retcode"))
    if head!=(0x1234,0x5678,0x0003,0x0004,1,1,0,0):fail("native",f"the dissected header is {head!r}")
    carried=back.getfieldval("data")
    if len(carried)!=1 or bytes(carried[0])!=payload:fail("native",f"the dissected message carries {carried!r}")
    empty=bytes(_someip_message(srv_id=0,sub_id=0,client_id=0,session_id=1))
    if empty!=bytes.fromhex("00000000000000080000000101010000"):fail("native",f"a header-only message encodes to {empty.hex()} rather than the pinned sixteen-byte vector")
    if SOMEIP(empty).getfieldval("data")!=[]:fail("native","a header-only message was dissected with a payload")
    wide=bytes(_someip_message(msg_type=255)/payload)
    if len(wide)!=24 or int.from_bytes(wide[4:8],"big")!=16:fail("native",f"the message with the conditional block is {len(wide)} bytes with length field {int.from_bytes(wide[4:8],'big')}")
    w=SOMEIP(wide)
    if (w.getfieldval("offset"),w.getfieldval("res"),w.getfieldval("more_seg"))!=(0,0,0):fail("native","the conditional offset, result and segment fields are not recovered")
    entry=bytes(SDEntry_Service(type=1,srv_id=0x1234,inst_id=1,major_ver=1,minor_ver=0,ttl=0xFFFFFF))
    if entry!=bytes.fromhex("010000001234000101ffffff00000000"):fail("native",f"a service-discovery entry encodes to {entry.hex()} rather than the pinned sixteen-byte vector")
    if bytes(SDEntry_Service(entry))!=entry:fail("native","the dissected service-discovery entry does not re-serialise byte-for-byte")
    for key,value in (("srv_id",0x10000),("sub_id",4294967295),("session_id",0x10000),
                      ("proto_ver",256),("iface_ver",256),("msg_type",256),("retcode",256)):
        refused=False
        try:
            bytes(_someip_message(**{key:value})/payload)
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"a {key} of {value} was accepted by the pinned model rather than refused")
    for cut in (6,12):
        if _dissected_as_message(SOMEIP,b[:cut],"srv_id",0x1234):fail("native",f"a {cut}-byte buffer was dissected as a SOME/IP message with its service identifier intact")

def someip_message_u32(contract,p,value):
    """Encode and dissect one observation with the pinned AUTOSAR SOME/IP message model."""
    return _exchange_slice(contract,p,value,"someip_message_u32")

def _ethercat_exchange(n):
    """Carry one observation through the pinned EtherCAT datagram model and dissect it again."""
    from scapy.contrib.ethercat import EtherCat,EtherCatLRD,EtherCatLWR,EtherCatLRW,EtherCatFPRD
    from scapy.layers.l2 import Ether
    _scapy_pinned()
    data=list(n.to_bytes(4,"big"))
    b=bytes(EtherCatLRD(adr=0x00010002,idx=2,data=data))
    if len(b)!=16:fail("native",f"the encoded datagram is {len(b)} bytes rather than a ten-byte header plus four data bytes plus a working counter")
    if (b[0],b[1])!=(0x0a,2):fail("native",f"the datagram opens with {b[:2].hex()} rather than the logical-read command and the reviewed index")
    if b[2:6]!=(0x00010002).to_bytes(4,"little"):fail("native",f"the logical address is encoded {b[2:6].hex()} rather than little-endian")
    if int.from_bytes(b[6:8],"little")&0x7FF!=4:fail("native","the datagram length field does not carry the four data bytes")
    if b[10:14]!=bytes(data):fail("native","the observation is not carried in the data region of the datagram")
    if b[14:16]!=bytes(2):fail("native","the working counter is not the zero written by the pinned model")
    if bytes(EtherCatLRD(adr=0x00010002,idx=2,data=data))!=b:fail("native","encoding the same datagram twice produced different bytes")
    q=EtherCatLRD(b)
    if bytes(q)!=b:fail("native","the dissected datagram does not re-serialise byte-for-byte")
    fields=tuple(q.getfieldval(f.name) for f in EtherCatLRD.fields_desc)
    if fields!=(0x0a,2,0x00010002,4,0,0,0,0,data,0):fail("native",f"the dissected datagram fields are {fields!r}")
    for cls,cmd in ((EtherCatLWR,0x0b),(EtherCatLRW,0x0c)):
        bb=bytes(cls(adr=0x00010002,idx=2,data=data))
        if bb[0]!=cmd:fail("native",f"{cls.__name__} serialises command {bb[0]:#06x} rather than {cmd:#06x}")
        if bb[10:14]!=bytes(data):fail("native",f"{cls.__name__} does not carry the observation")
        if bytes(cls(bb))!=bb:fail("native",f"{cls.__name__} does not re-serialise byte-for-byte")
    fp=bytes(EtherCatFPRD(adp=1,ado=0x0120,idx=2,data=data))
    if fp[:2]!=bytes.fromhex("0402"):fail("native",f"a physical-read datagram opens with {fp[:2].hex()} rather than command 0x04 and the reviewed index")
    if fp[2:6]!=bytes.fromhex("01002001"):fail("native",f"the physical address encodes as {fp[2:6].hex()} rather than the little-endian node and offset pair")
    if fp[10:14]!=bytes(data):fail("native","the physical-read datagram does not carry the observation")
    if bytes(EtherCatFPRD(fp))!=fp:fail("native","the dissected physical-read datagram does not re-serialise byte-for-byte")
    frame=bytes(Ether(dst="ff:ff:ff:ff:ff:ff",src="02:02:03:04:05:06",type=0x88A4)/EtherCat()/EtherCatLRD(adr=0x00010002,idx=2,data=data))
    if len(frame)!=60:fail("native",f"the Ethernet frame carrying the datagram is {len(frame)} bytes rather than 60")
    if frame[12:14]!=bytes.fromhex("88a4"):fail("native","the frame does not carry the EtherCAT ethertype")
    with _quiet_model_log():
        carried=Ether(frame)
        if carried[EtherCat].length!=16:fail("native",f"the datagram list header reports length {carried[EtherCat].length}")
        if bytes(carried)!=frame:fail("native","the dissected frame does not re-serialise byte-for-byte")
        if carried[EtherCatLRD].getfieldval("data")!=data:fail("native","the dissected frame does not carry the observation")
        chained=bytes(Ether(dst="ff:ff:ff:ff:ff:ff",src="02:02:03:04:05:06",type=0x88A4)/EtherCat()/
                      (EtherCatLRD(adr=1,idx=1,data=[1,2,3,4])/EtherCatLWR(adr=2,idx=2,data=[5,6,7,8])))
        if Ether(chained)[EtherCat].length!=32:fail("native","two chained datagrams are not covered by one thirty-two-byte datagram list header")
        if bytes(Ether(chained))!=chained:fail("native","the dissected chained frame does not re-serialise byte-for-byte")
    narrow=len(bytes(EtherCatLRD(adr=0,idx=0,data=[])))
    widest=len(bytes(EtherCatLRD(adr=0xFFFFFFFF,idx=255,data=[255]*16)))
    if (narrow,widest)!=(12,28):fail("native",f"an empty datagram is {narrow} bytes and a full one {widest} bytes")
    for label,build in (
        ("a 33-bit logical address",lambda:bytes(EtherCatLRD(adr=0x100000000,idx=1,data=[1]))),
        ("a data byte beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=1,data=[256]))),
        ("an interrupt request beyond 16 bits",lambda:bytes(EtherCatLRD(adr=1,idx=1,irq=65536,data=[1]))),
        ("a negative working counter",lambda:bytes(EtherCatLRD(adr=1,idx=1,wkc=-1,data=[1]))),
        ("a command byte beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=1,_cmd=256,data=[1]))),
        ("an index beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=256,data=[1])))):
        refused=False
        try:
            build()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    if not _refused(lambda: bytes(EtherCat()),"scapy"):
        fail("native","a datagram list header with no Ethernet layer was encoded rather than refused")
    if _dissected_as_message(EtherCatLRD,b[:12],"data",data):fail("native","a datagram truncated inside its declared length was dissected with its data intact")

def ethercat_dlpdu_u32(contract,p,value):
    """Encode and dissect one observation with the pinned EtherCAT datagram model."""
    return _exchange_slice(contract,p,value,"ethercat_dlpdu_u32")


def _ptp_exchange(n):
    """Carry one observation through the pinned IEEE 1588 PTPv2 message model and dissect it again."""
    from scapy.contrib.ptp_v2 import PTP
    from scapy.layers.inet import UDP
    _scapy_pinned()
    b=bytes(PTP(messageType="Sync",domainNumber=0,clockIdentity=0x0011223344556677,portNumber=1,
                sequenceId=7,controlField="Sync",originTimestamp_seconds=0x010203040506,
                originTimestamp_nanoseconds=n))
    if len(b)!=44:fail("native",f"a Sync message is {len(b)} octets rather than 44")
    if b[:4].hex()!="0002002c":fail("native",f"the Sync header opens with {b[:4].hex()} rather than transportSpecific 0, type Sync, version 2 and an auto-filled forty-four-octet length")
    if b[28:32].hex()!="00010007":fail("native","the port and sequence identifiers are not the reviewed pair")
    if b[40:].hex()!=f"{n:08x}":fail("native","the Sync origin timestamp does not carry the observation as its nanoseconds")
    d=PTP(b)
    if d.messageLength!=44:fail("native",f"the dissected Sync declares messageLength {d.messageLength}")
    if d.messageType!=0:fail("native",f"the dissected Sync carries message type {d.messageType}")
    if d.originTimestamp_seconds!=0x010203040506 or d.originTimestamp_nanoseconds!=n:
        fail("native","the dissected Sync origin timestamp differs from the reviewed seconds and the observation nanoseconds")
    if (d.clockIdentity,d.portNumber,d.sequenceId,d.controlField,d.domainNumber)!=(0x0011223344556677,1,7,0,0):
        fail("native",f"the dissected Sync header is {(d.clockIdentity,d.portNumber,d.sequenceId,d.controlField,d.domainNumber)!r}")
    if bytes(d)!=b:fail("native","the dissected Sync does not re-serialise byte-for-byte")
    follow=bytes(PTP(messageType="Follow_Up",sequenceId=8,preciseOriginTimestamp_seconds=0x010203040506,
                     preciseOriginTimestamp_nanoseconds=n))
    if len(follow)!=44:fail("native",f"a Follow Up message is {len(follow)} octets rather than 44")
    if PTP(follow).messageType!=0x08 or PTP(follow).preciseOriginTimestamp_nanoseconds!=n:
        fail("native","the Follow Up precise origin timestamp does not carry the observation")
    announce=bytes(PTP(messageType="Announce",sequenceId=9,currentUtcOffset=37,grandmasterIdentity=0x1122))
    if len(announce)!=64:fail("native",f"an Announce message with its grandmaster block is {len(announce)} octets rather than 64")
    if PTP(announce).currentUtcOffset!=37 or PTP(announce).grandmasterIdentity!=0x1122:
        fail("native","the Announce grandmaster fields do not dissect back")
    carried=UDP(bytes(UDP(sport=319,dport=319)/PTP(messageType="Sync",sequenceId=7,
                originTimestamp_seconds=0x010203040506,originTimestamp_nanoseconds=n)))
    if not carried.haslayer(PTP):fail("native","the pinned model does not bind the message to the event port 319")
    if carried[PTP].originTimestamp_nanoseconds!=n:fail("native","the observation is lost when the message is carried over UDP")
    for label,kw in (("a 33-bit nanosecond field",{"originTimestamp_nanoseconds":2**32}),
                     ("a 65-bit clock identity",{"clockIdentity":2**64}),
                     ("a 17-bit sequence identifier",{"sequenceId":65536}),
                     ("a negative domain number",{"domainNumber":-1})):
        refused=False
        try:
            bytes(PTP(**kw))
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    for cut in (20,34,40):
        if _dissected_as_message(PTP,b[:cut],"originTimestamp_nanoseconds",n):
            fail("native",f"a Sync truncated to {cut} octets still reported the observation")
    if PTP(b).getfieldval("version")!=2:fail("native","the reviewed two-step version field does not survive dissection")
    masked=bytes(PTP(messageType=16))
    if masked[0]!=0:fail("native",f"an out-of-range message type encoded as {masked[0]:#04x}; the pinned four-bit field is documented to mask rather than refuse")

def ptp_v2_timing_u32(contract,p,value):
    """Encode and dissect one observation with the pinned IEEE 1588 PTPv2 message model."""
    return _exchange_slice(contract,p,value,"ptp_v2_timing_u32")


def _enip_exchange(n):
    """Carry one observation through the pinned EtherNet/IP encapsulation and CIP item model."""
    from scapy.contrib.enipTCP import ENIPTCP,ENIPRegisterSession,ENIPSendUnitData,ItemData
    from scapy.layers.inet import IP,TCP
    _scapy_pinned()
    item=n.to_bytes(4,"big")
    reg=bytes(ENIPTCP(commandId=0x65,length=None,session=0,status=0)/ENIPRegisterSession(protocolVersion=1,options=0))
    if len(reg)!=28:fail("native",f"a Register Session request is {len(reg)} octets rather than 28")
    if reg[:4].hex()!="65000400":fail("native",f"the Register Session header opens with {reg[:4].hex()} rather than command 0x0065 with a four-octet command payload")
    dr=ENIPTCP(reg)
    if dr.commandId!=0x65 or dr.length!=4:fail("native",f"the dissected header is command {dr.commandId:#06x} length {dr.length}")
    if dr.payload.name!="ENIPRegisterSession" or dr.payload.getfieldval("protocolVersion")!=1:
        fail("native",f"the command payload dissects as {dr.payload.name}")
    if bytes(dr)!=reg:fail("native","the dissected Register Session request does not re-serialise byte-for-byte")
    off=bytes(ENIPTCP(commandId=0x66,length=None,session=0x1234,status=0))
    if len(off)!=24 or ENIPTCP(off).length!=0:fail("native",f"an Unregister Session request is {len(off)} octets declaring length {ENIPTCP(off).length}")
    unit=ENIPTCP(commandId=0x70,length=None,session=0xABCD,status=0,senderContext=0x1122334455667788)/ \
         ENIPSendUnitData(interface=0,timeout=0,items=[ItemData(typeId=0x00a1,length=4,data=b"\x02\x00\x00\x00"),
                                                       ItemData(typeId=0x00b1,length=4,data=item)])
    bu=bytes(unit)
    if len(bu)!=48:fail("native",f"a two-item Send Unit Data frame is {len(bu)} octets rather than 48")
    du=ENIPTCP(bu)
    if du.length!=24:fail("native",f"the Send Unit Data header declares {du.length} command octets rather than 24")
    if du.session!=0xABCD or du.senderContext!=0x1122334455667788:
        fail("native","the session and sender context do not survive dissection")
    if [i.typeId for i in du.payload.items]!=[0x00a1,0x00b1]:
        fail("native",f"the item list dissects as {[i.typeId for i in du.payload.items]!r}")
    if du.payload.items[1].data!=item:fail("native","the connected data item does not carry the observation back")
    if bu[-4:]!=n.to_bytes(4,"little"):fail("native",f"the connected data item ends with {bu[-4:].hex()} rather than the little-endian observation octets; the pinned item field is expected to reverse the octets it is handed")
    if int.from_bytes(bu[-4:],"little")!=n:fail("native","the observation is not the little-endian value on the wire")
    if bytes(du)!=bu:fail("native","the dissected Send Unit Data frame does not re-serialise byte-for-byte")
    over=IP(bytes(IP(src="192.0.2.10",dst="192.0.2.20")/TCP(dport=44818)/unit))
    if not over.haslayer(ENIPTCP):fail("native","the pinned model does not bind the encapsulation to TCP port 44818")
    if over[ENIPTCP].commandId!=0x70:fail("native","the carried command is not Send Unit Data")
    loose=bytes(ItemData(typeId=0x00b1,length=40,data=item))
    if len(loose)!=8:fail("native",f"an item declaring forty octets serialised to {len(loose)}; the pinned model is documented not to reconcile the declared length")
    for label,kw in (("a 17-bit command identifier",{"commandId":65536}),
                     ("a 33-bit session handle",{"session":2**32}),
                     ("a 33-bit status",{"status":2**32})):
        refused=False
        try:
            bytes(ENIPTCP(length=0,**kw))
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    for cut in (4,20):
        if _dissected_as_message(ENIPTCP,bu[:cut],"length",24):
            fail("native",f"a frame truncated to {cut} octets still reported its command length")

def enip_tcp_cip_u32(contract,p,value):
    """Encode and dissect one observation with the pinned EtherNet/IP and CIP item model."""
    return _exchange_slice(contract,p,value,"enip_tcp_cip_u32")


def _profinet_exchange(n):
    """Carry one observation through the pinned PROFINET IO real-time and DCP models."""
    from scapy.config import conf
    from scapy.contrib.pnio import ProfinetIO,PNIORealTimeCyclicPDU,i2s_frameid
    from scapy.contrib.pnio_dcp import ProfinetDCP,DCPNameOfStationBlock,MIN_PACKET_LENGTH
    from scapy.layers.l2 import Ether
    _scapy_pinned()
    src,dst="02:00:00:00:00:01","ff:ff:ff:ff:ff:ff"
    data=f"{n:08x}"
    key=(src,dst,0x082E)
    raw_type=PNIORealTimeCyclicPDU.build_fixed_len_raw_type(4)
    frame=None
    try:
        conf.contribs["PNIO_RTC"][key]=[raw_type]
        frame=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0x082E)/PNIORealTimeCyclicPDU(
            data=[raw_type(data=bytes.fromhex(data))],cycleCounter=7,dataStatus=0x35,transferStatus=0))
    finally:
        conf.contribs["PNIO_RTC"].pop(key,None)
    if len(frame)!=24:fail("native",f"the cyclic real-time frame is {len(frame)} octets rather than 24")
    if frame[:14].hex()!="ffffffffffff0200000000018892":fail("native",f"the frame opens with {frame[:14].hex()} rather than the reviewed addresses and the PROFINET ethertype")
    if frame[14:16].hex()!="082e":fail("native","the frame does not carry the reviewed real-time frame identifier")
    if frame[16:20].hex()!=data:fail("native","the cyclic data does not carry the observation")
    if frame[20:].hex()!="00073500":fail("native",f"the trailing cycle, data and transfer status octets are {frame[20:].hex()}")
    back=Ether(frame)
    if not back.haslayer(PNIORealTimeCyclicPDU):fail("native","the pinned model does not bind a cyclic payload to a real-time class 3 frame identifier")
    pdu=back[PNIORealTimeCyclicPDU]
    if pdu.getfieldval("cycleCounter")!=7 or pdu.getfieldval("transferStatus")!=0:
        fail("native","the cycle counter and transfer status do not dissect back")
    if [bytes(x) for x in pdu.getfieldval("data")]!=[bytes.fromhex(data)]:
        fail("native","the registered data layout does not recover the observation")
    if str(pdu.getfieldval("dataStatus"))!="primary+validData+run+no_problem":
        fail("native",f"the data status flags dissect as {pdu.getfieldval('dataStatus')}")
    if bytes(back)!=frame:fail("native","the dissected real-time frame does not re-serialise byte-for-byte")
    outside=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0x1234)/raw_type(data=bytes.fromhex(data)))
    if Ether(outside).haslayer(PNIORealTimeCyclicPDU):
        fail("native","a frame identifier outside every real-time class range was given a cyclic payload")
    if i2s_frameid(0xFEFE)!="DCP-Identify-ReqPDU" or i2s_frameid(0xFEFF)!="DCP-Identify-ResPDU":
        fail("native","the discovery frame identifiers do not name themselves")
    if not str(i2s_frameid(0x082E)).startswith("RT_CLASS_3"):
        fail("native",f"frame identifier 0x082e names itself {i2s_frameid(0x082E)!r}")
    ident=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0xFEFE)/ProfinetDCP(
        service_id=0x05,service_type=0x00,xid=n,option=0xFF,sub_option=0xFF,dcp_data_length=4))
    if MIN_PACKET_LENGTH!=44:fail("native",f"the pinned minimum discovery protocol data unit is {MIN_PACKET_LENGTH} octets rather than 44")
    if len(ident)!=14+2+MIN_PACKET_LENGTH:fail("native",f"the identify request is {len(ident)} octets rather than the reviewed padded frame")
    din=Ether(ident)[ProfinetDCP]
    if din.service_id!=5 or din.service_type!=0 or din.xid!=n:
        fail("native","the discovery identify request does not carry the reviewed service and transaction identifier")
    if din.getfieldval("option")!=0xFF or din.getfieldval("sub_option")!=0xFF:
        fail("native","the identify request does not select all option entries")
    if bytes(Ether(ident))!=ident:fail("native","the dissected identify request does not re-serialise byte-for-byte")
    resp=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0xFEFF)/ProfinetDCP(
        service_id=0x05,service_type=0x01,xid=n)/DCPNameOfStationBlock(name_of_station="ioc-000001"))
    dresp=Ether(resp)[ProfinetDCP]
    blocks=dresp.getfieldval("dcp_blocks")
    if not blocks or type(blocks[0]).__name__!="DCPNameOfStationBlock":
        fail("native",f"the response blocks dissect as {[type(b).__name__ for b in blocks]}")
    if blocks[0].getfieldval("name_of_station")!=b"ioc-000001":
        fail("native","the response does not carry the station name")
    if len(blocks)!=2 or type(blocks[1]).__name__!="Raw":
        fail("native",f"the padded tail of the response dissects as {[type(b).__name__ for b in blocks]}")
    if dresp.getfieldval("dcp_data_length")!=17:fail("native",f"the response declares {dresp.getfieldval('dcp_data_length')} data octets rather than 17")
    if bytes(Ether(resp))!=resp:fail("native","the dissected response does not re-serialise byte-for-byte")
    named=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x02,sub_option=0x02,
                            dcp_block_length=12,block_qualifier=1,name_of_station="ioc-000002",reserved=0))
    dset=ProfinetDCP(named)
    if len(named)!=MIN_PACKET_LENGTH:fail("native",f"a bare Set request is {len(named)} octets rather than the padded minimum")
    if dset.getfieldval("name_of_station")!=b"ioc-000002" or dset.getfieldval("block_qualifier")!=1:
        fail("native","the Set request name and block qualifier do not dissect back")
    if dset.getfieldval("dcp_data_length")!=0:
        fail("native",f"the pinned request path now fills the data length, reporting {dset.getfieldval('dcp_data_length')} rather than the recorded zero")
    addressed=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x01,sub_option=0x02,
                                mac="02:00:00:00:00:01",ip="192.0.2.5",netmask="255.255.255.0",gateway="192.0.2.1"))
    dip=ProfinetDCP(addressed)
    if (dip.getfieldval("ip"),dip.getfieldval("netmask"),dip.getfieldval("gateway"))!=("192.0.2.5","255.255.255.0","192.0.2.1"):
        fail("native","the reviewed network parameter block does not dissect back")
    if dip.getfieldval("mac")!="00:00:00:00:00:00":
        fail("native",f"the pinned model now recovers the media access address, reporting {dip.getfieldval('mac')}; the recorded divergence needs re-measurement")
    suite=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x01,sub_option=0x03,
                            ip="192.0.2.6",netmask="255.255.255.0",gateway="192.0.2.1",
                            dnsaddr=["192.0.2.53","192.0.2.54","0.0.0.0","0.0.0.0"]))
    if ProfinetDCP(suite).getfieldval("dnsaddr")!=["192.0.2.53","192.0.2.54","0.0.0.0","0.0.0.0"]:
        fail("native","the full network suite block does not carry the name server list")
    if bytes(ProfinetDCP(suite))!=suite:fail("native","the full network suite block does not re-serialise byte-for-byte")
    for label,act in (("a 17-bit frame identifier",lambda:bytes(ProfinetIO(frameID=65536))),
                      ("a negative frame identifier",lambda:bytes(ProfinetIO(frameID=-1))),
                      ("a 9-bit service identifier",lambda:bytes(ProfinetDCP(service_id=256))),
                      ("a 33-bit transaction identifier",lambda:bytes(ProfinetDCP(xid=2**32))),
                      ("a 17-bit cycle counter",lambda:bytes(PNIORealTimeCyclicPDU(cycleCounter=65536)))):
        refused=False
        try:
            act()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    long_name=bytes(DCPNameOfStationBlock(name_of_station="x"*40))
    if len(long_name)<=40:fail("native",f"the pinned name block trimmed a forty-octet station name to {len(long_name)} octets; the recorded divergence needs re-measurement")

def profinet_dcp_rtc_u32(contract,p,value):
    """Encode and dissect one observation with the pinned PROFINET IO and DCP models."""
    return _exchange_slice(contract,p,value,"profinet_dcp_rtc_u32")


def _ble_att_exchange(n):
    """Carry one observation through the pinned Bluetooth attribute protocol model and dissect it again."""
    from scapy.layers.bluetooth import (HCI_Hdr,HCI_ACL_Hdr,L2CAP_Hdr,ATT_Hdr,ATT_Read_Request,ATT_Read_Response,
                                        ATT_Write_Request,ATT_Handle_Value_Notification,ATT_Read_Blob_Request,
                                        ATT_Error_Response,ATT_Exchange_MTU_Request,ATT_Exchange_MTU_Response,
                                        SM_Hdr,SM_Pairing_Request)
    _scapy_pinned()
    le=n.to_bytes(4,"little")

    def carrier(opcode,payload):
        return HCI_Hdr()/HCI_ACL_Hdr(connection_handle=0x0040)/L2CAP_Hdr(cid=4)/ATT_Hdr(opcode=opcode)/payload

    if [f.name for f in ATT_Read_Request.fields_desc]!=["gatt_handle"]:
        fail("native","the pinned read request now carries fields other than the attribute handle, so the observation would travel in a request; the recorded layout needs re-measurement")
    rq=bytes(carrier(0x0A,ATT_Read_Request(gatt_handle=0x0012)))
    if rq!=bytes.fromhex("0240000700030004000a1200"):
        fail("native",f"a read request for the reviewed handle serialises to {rq.hex()} rather than the reviewed twelve-octet frame")
    drq=HCI_Hdr(rq)
    if bytes(drq)!=rq:fail("native","the dissected read request does not re-serialise byte-for-byte")
    if (drq[L2CAP_Hdr].len,drq[HCI_ACL_Hdr].len)!=(3,7):
        fail("native",f"the read request frame reports channel length {drq[L2CAP_Hdr].len} and acl length {drq[HCI_ACL_Hdr].len} rather than three and seven")
    if drq[ATT_Read_Request].getfieldval("gatt_handle")!=0x0012:
        fail("native","the dissected read request does not report the reviewed attribute handle")
    rs=bytes(carrier(0x0B,ATT_Read_Response(value=le)))
    if len(rs)!=14:fail("native",f"a read response carrying four octets is {len(rs)} bytes rather than fourteen")
    if rs[9]!=0x0B:fail("native",f"the response opcode byte is {rs[9]:#04x} rather than 0x0b")
    if rs[10:]!=le:fail("native",f"the observation is carried as {rs[10:].hex()} rather than the little-endian four octets {le.hex()}")
    with _quiet_model_log():
        drs=HCI_Hdr(rs)
    if bytes(drs)!=rs:fail("native","the dissected read response does not re-serialise byte-for-byte")
    if drs[L2CAP_Hdr].len!=5:fail("native",f"the read response reports channel length {drs[L2CAP_Hdr].len} rather than five")
    got=bytes(drs[ATT_Read_Response].getfieldval("value"))
    if got!=le or int.from_bytes(got,"little")!=n:
        fail("native",f"the dissected response reports {got.hex()} rather than the observation {le.hex()}")
    unusable=[]
    dissected=0
    for cut in (9,10,11,12,13):
        with _quiet_model_log():
            try:
                part=HCI_Hdr(rs[:cut])
            except BROKEN_PROBE as exc:
                fail("native",f"dissecting a {cut}-octet prefix raised {type(exc).__name__}: {exc} before the pinned model answered")
            except Exception as exc:
                unusable.append((cut,type(exc).__name__))
                continue
        dissected+=1
        if part.haslayer(ATT_Read_Response) and bytes(part[ATT_Read_Response].getfieldval("value"))==le:
            fail("native",f"a {cut}-octet prefix of the response already reports the whole observation")
    # The loop is evidence only if the pinned model built anything from a prefix at all: a cut that
    # never dissects turns every check inside it into a pass without the slice measuring anything.
    if not dissected:
        fail("native",f"no prefix of the response dissected, the refusals were {unusable}")
    wr=bytes(carrier(0x12,ATT_Write_Request(gatt_handle=0x0026,data=le)))
    if len(wr)!=16 or wr[9]!=0x12 or wr[10:12]!=bytes.fromhex("2600") or wr[12:]!=le:
        fail("native",f"a write request for the reviewed handle serialises to {wr.hex()} rather than a sixteen-octet frame with opcode 0x12, the handle little-endian at octets ten and eleven and the observation last")
    dwr=HCI_Hdr(wr)[ATT_Write_Request]
    if bytes(dwr.getfieldval("data"))!=le:
        fail("native","the dissected write request does not carry the observation")
    if dwr.getfieldval("gatt_handle")!=0x0026:
        fail("native","the dissected write request does not report the reviewed attribute handle")
    nt=bytes(carrier(0x1B,ATT_Handle_Value_Notification(gatt_handle=0x0018,value=le)))
    if len(nt)!=16 or nt[9]!=0x1B or nt[10:12]!=bytes.fromhex("1800") or nt[12:]!=le:
        fail("native",f"a handle-value notification serialises to {nt.hex()} rather than a sixteen-octet frame with opcode 0x1b, the notified handle little-endian at octets ten and eleven and the observation last")
    if int.from_bytes(bytes(HCI_Hdr(nt)[ATT_Handle_Value_Notification].getfieldval("value")),"little")!=n:
        fail("native","the dissected notification does not carry the observation")
    mr=bytes(carrier(0x02,ATT_Exchange_MTU_Request(mtu=247)))
    msr=bytes(carrier(0x03,ATT_Exchange_MTU_Response(mtu=247)))
    if mr!=bytes.fromhex("02400007000300040002f700") or msr!=bytes.fromhex("02400007000300040003f700"):
        fail("native",f"the mtu exchange serialises to {mr.hex()} and {msr.hex()} rather than the reviewed twelve-octet pair")
    if (HCI_Hdr(mr)[ATT_Exchange_MTU_Request].getfieldval("mtu"),HCI_Hdr(msr)[ATT_Exchange_MTU_Response].getfieldval("mtu"))!=(247,247):
        fail("native","the dissected mtu exchange does not report the reviewed maximum transport unit")
    bl=bytes(carrier(0x0C,ATT_Read_Blob_Request(gatt_handle=0x0012,offset=0x1234)))
    if bl!=bytes.fromhex("0240000900050004000c12003412"):
        fail("native",f"a blob read serialises to {bl.hex()} rather than the reviewed fourteen-octet frame")
    if HCI_Hdr(bl)[ATT_Read_Blob_Request].getfieldval("offset")!=0x1234:
        fail("native","the dissected blob read does not report the reviewed offset")
    er=bytes(carrier(0x01,ATT_Error_Response(request=0x0A,handle=0x0018,ecode=5)))
    if er!=bytes.fromhex("024000090005000400010a180005"):
        fail("native",f"an error response serialises to {er.hex()} rather than the reviewed fourteen-octet frame")
    der=HCI_Hdr(er)[ATT_Error_Response]
    if (der.getfieldval("request"),der.getfieldval("handle"),der.getfieldval("ecode"))!=(0x0A,0x0018,5):
        fail("native",f"the dissected error response reports the failed request {der.getfieldval('request')!r}, handle {der.getfieldval('handle')!r} and code {der.getfieldval('ecode')!r}")
    wide=bytes(carrier(0x0B,ATT_Read_Response(value=le+b"\x00")))
    if len(wide)!=15 or bytes(HCI_Hdr(wide)[ATT_Read_Response].getfieldval("value"))!=le+b"\x00":
        fail("native",f"the pinned model now constrains the attribute value width, reporting {len(wide)} octets; the recorded five-octet acceptance needs re-measurement")
    empty=bytes(carrier(0x0B,ATT_Read_Response(value=b"")))
    if empty.hex()!="0240000500010004000b":
        fail("native",f"an empty attribute value serialises to {empty.hex()} rather than the reviewed ten-octet frame")
    if HCI_Hdr(empty).haslayer(ATT_Read_Response):
        fail("native","the pinned model now dissects an empty attribute value into a read response; the recorded divergence needs re-measurement")
    for op in (0x00,0x1F,0x7F,0x80,0xFF):
        blob=bytes(carrier(op,ATT_Read_Response(value=le)))
        if len(blob)!=14:fail("native",f"opcode {op:#04x} serialises to {len(blob)} octets rather than fourteen")
        dd=HCI_Hdr(blob)
        if dd[ATT_Hdr].opcode!=op:fail("native",f"opcode {op:#04x} dissects back as {dd[ATT_Hdr].opcode:#04x}")
        if dd[ATT_Hdr].payload.name!="Raw" or dd.haslayer(ATT_Read_Response):
            fail("native",f"opcode {op:#04x} now binds to {dd[ATT_Hdr].payload.name}; the recorded unbound framing needs re-measurement")
    over=bytes(HCI_ACL_Hdr(connection_handle=4096))
    if over!=bytes(4):
        fail("native",f"a thirteen-bit connection handle now serialises to {over.hex()}; the recorded silent zeroing needs re-measurement")
    sm=SM_Hdr()/SM_Pairing_Request(iocap="KeyboardOnly",oob="Not Present",authentication=0x04,max_key_size=16,
                                   initiator_key_distribution=0x03,responder_key_distribution=0x01)
    bs=bytes(sm)
    if bs.hex()!="01020004100301":
        fail("native",f"a pairing request serialises to {bs.hex()} rather than the reviewed seven-octet frame")
    dsm=SM_Hdr(bs)
    if bytes(dsm)!=bs:fail("native","the dissected pairing request does not re-serialise byte-for-byte")
    if dsm.payload.name!="Pairing Request":fail("native",f"the dissected security-manager payload is named {dsm.payload.name}")
    if (dsm.payload.getfieldval("iocap"),dsm.payload.getfieldval("max_key_size"),
        dsm.payload.getfieldval("authentication"),dsm.payload.getfieldval("initiator_key_distribution"),
        dsm.payload.getfieldval("responder_key_distribution"))!=(2,16,4,3,1):
        fail("native",f"the dissected pairing request reports iocap {dsm.payload.getfieldval('iocap')!r} and key distribution {dsm.payload.getfieldval('initiator_key_distribution')!r}/{dsm.payload.getfieldval('responder_key_distribution')!r}")
    for label,act in (("a 9-bit attribute opcode",lambda:bytes(ATT_Hdr(opcode=256))),
                      ("a negative attribute opcode",lambda:bytes(ATT_Hdr(opcode=-1))),
                      ("a 17-bit attribute handle",lambda:bytes(ATT_Read_Request(gatt_handle=65536))),
                      ("a negative attribute handle",lambda:bytes(ATT_Read_Request(gatt_handle=-1))),
                      ("a 17-bit channel length",lambda:bytes(L2CAP_Hdr(cid=4,len=65536))),
                      ("a 17-bit maximum transport unit",lambda:bytes(ATT_Exchange_MTU_Request(mtu=65536))),
                      ("a 17-bit blob offset",lambda:bytes(ATT_Read_Blob_Request(offset=65536))),
                      ("a 9-bit key size",lambda:bytes(SM_Pairing_Request(max_key_size=256)))):
        refused=False
        try:
            act()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")

def ble_att_u32(contract,p,value):
    """Encode and dissect one observation with the pinned Bluetooth attribute protocol model."""
    return _exchange_slice(contract,p,value,"ble_att_u32")

_ODXTOOLS="11.8.0"

def _odxtools_pinned():
    """Refuse any odxtools other than the pinned diagnostic object model."""
    import importlib.metadata as metadata
    found=metadata.version("odxtools")
    if found!=_ODXTOOLS:
        fail("native",f"odxtools {_ODXTOOLS} is the pinned diagnostic object model, found {found}")

def _odx_document(params,bitlen=32,order=""):
    """A minimal ODX 2.2 document: one base variant, one request, one uint32 data object property."""
    return ('<ODX MODEL-VERSION="2.2.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<DIAG-LAYER-CONTAINER ID="/oaif/CONT"><SHORT-NAME>CONT</SHORT-NAME>'
            '<BASE-VARIANTS><BASE-VARIANT ID="/oaif/CONT/LAYER"><SHORT-NAME>LAYER</SHORT-NAME>'
            '<REQUESTS><REQUEST ID="/oaif/CONT/LAYER/REQ"><SHORT-NAME>REQ</SHORT-NAME>'
            '<PARAMS>'+params+'</PARAMS></REQUEST></REQUESTS>'
            '<DIAG-DATA-DICTIONARY-SPEC><DATA-OBJECT-PROPS>'
            '<DATA-OBJECT-PROP ID="/oaif/CONT/LAYER/PROP"><SHORT-NAME>PROP</SHORT-NAME>'
            '<DIAG-CODED-TYPE xsi:type="STANDARD-LENGTH-TYPE" BASE-DATA-TYPE="A_UINT32"'+order+'>'
            '<BIT-LENGTH>'+str(bitlen)+'</BIT-LENGTH></DIAG-CODED-TYPE>'
            '<PHYSICAL-TYPE BASE-DATA-TYPE="A_UINT32"><CODING>IDENTICAL</CODING></PHYSICAL-TYPE>'
            '<COMPU-METHOD><SHORT-NAME>CM</SHORT-NAME><CATEGORY>IDENTICAL</CATEGORY></COMPU-METHOD>'
            '</DATA-OBJECT-PROP></DATA-OBJECT-PROPS></DIAG-DATA-DICTIONARY-SPEC>'
            '</BASE-VARIANT></BASE-VARIANTS></DIAG-LAYER-CONTAINER></ODX>')

def _odx_param(name,position,ref="<DOP-SNREF SHORT-NAME=\"PROP\"/>"):
    """One request parameter bound to the reviewed data object property."""
    return ('<PARAM xsi:type="VALUE" ID="/oaif/CONT/LAYER/REQ/'+name+'"><SHORT-NAME>'+name+'</SHORT-NAME>'
            '<BYTE-POSITION>'+str(position)+'</BYTE-POSITION>'+ref+'</PARAM>')

def _odx_request(xml,held,weak=None):
    """Parse one ODX document into a live database and return its request.

    The database has to stay referenced: the pinned model binds a parameter to its
    data object property through a weak proxy, so a released database leaves the
    request unable to encode anything.
    """
    import xml.etree.ElementTree as ElementTree
    from odxtools.database import Database
    db=Database()
    db.add_odx_xml_tree(ElementTree.fromstring(xml))
    db.refresh(use_weakrefs=weak)
    held.append(db)
    return list(list(db.diag_layer_containers)[0].base_variants)[0].requests["REQ"]

def _odx_exchange(n):
    """Carry one observation through the pinned ODX diagnostic object model."""
    _odxtools_pinned()
    import gc
    from odxtools import exceptions as odxexceptions
    from odxtools.exceptions import DecodeError, EncodeError, OdxError
    held=[]
    big=n.to_bytes(4,"big")
    little=n.to_bytes(4,"little")
    sole=_odx_param("obs",0)
    req=_odx_request(_odx_document(sole),held)
    if req.get_static_bit_length()!=32:
        fail("native",f"the reviewed request reports a static width of {req.get_static_bit_length()} bits rather than 32")
    if len(req.parameters)!=1 or req.parameters[0].dop.short_name!="PROP":
        fail("native",f"the short-name reference binds to {req.parameters[0].dop.short_name!r} rather than the reviewed property")
    coded=req.parameters[0].dop.diag_coded_type
    if coded.bit_length!=32 or coded.base_data_type.name!="A_UINT32":
        fail("native",f"the bound property reports a coded type of {coded.bit_length} bits and {coded.base_data_type!r}")
    enc=bytes(req.encode(obs=n))
    if enc!=big:
        fail("native",f"the observation encodes to {enc.hex()} rather than the reviewed most-significant-byte-first {big.hex()}")
    back=req.decode(enc)
    if back!={"obs":n}:
        fail("native",f"the encoded request dissects back as {back!r}")
    padded=None
    try:
        padded=req.decode(enc+b"\x9a")
    except (DecodeError,OdxError) as exc:
        padded=f"refused as {type(exc).__name__}"
    if padded!={"obs":n}:
        fail("native",f"a request blob with one trailing octet now reports {padded!r}; the recorded silent discarding of the extra octet needs re-measurement")
    for cut in (0,1,2,3):
        short=None
        try:
            short=req.decode(big[:cut])
        except (DecodeError,OdxError) as exc:
            short=f"refused as {type(exc).__name__}"
        if short!="refused as DecodeError":
            fail("native",f"a {cut}-octet request blob now reports {short!r}; the recorded width refusal needs re-measurement")
    hi=bytes(_odx_request(_odx_document(sole,order=' IS-HIGHLOW-BYTE-ORDER="true"'),held).encode(obs=n))
    lo=bytes(_odx_request(_odx_document(sole,order=' IS-HIGHLOW-BYTE-ORDER="false"'),held).encode(obs=n))
    if hi!=big or lo!=little:
        fail("native",f"the byte-order attribute now yields {hi.hex()} for the high-byte-first setting and {lo.hex()} for the low-byte-first setting; the recorded default of most-significant-byte-first needs re-measurement")
    for bitlen in (8,16,24,40,48,64):
        wide=_odx_request(_odx_document(sole,bitlen=bitlen),held)
        octets=bitlen//8
        if n<2**bitlen:
            want=n.to_bytes(octets,"big")
            got=bytes(wide.encode(obs=n))
            if got!=want:
                fail("native",f"a {bitlen}-bit property encodes the observation as {got.hex()} rather than {want.hex()}")
            if wide.decode(got)!={"obs":n}:
                fail("native",f"a {bitlen}-bit property dissects back as {wide.decode(got)!r}")
        else:
            refused=None
            try:
                refused="accepted as "+bytes(wide.encode(obs=n)).hex()
            except (EncodeError,OdxError) as exc:
                refused=f"refused as {type(exc).__name__}"
            if refused!="refused as EncodeError":
                fail("native",f"a {bitlen}-bit property now reports {refused} for an observation that needs 32 bits")
    pair=_odx_request(_odx_document(_odx_param("pre",0)+_odx_param("obs",4)),held)
    pe=bytes(pair.encode(pre=0x11223344,obs=n))
    if pe!=b"\x11\x22\x33\x44"+big:
        fail("native",f"two properties at byte positions 0 and 4 now serialise to {pe.hex()} rather than the reviewed eight-octet layout")
    if pair.decode(pe)!={"pre":0x11223344,"obs":n}:
        fail("native",f"the two-property request dissects back as {pair.decode(pe)!r}")
    absolute=_odx_param("obs",0,'<DOP-REF ID-REF="/oaif/CONT/LAYER/PROP"/>')
    ref=_odx_request(_odx_document(absolute),held)
    if bytes(ref.encode(obs=n))!=big or ref.decode(big)!={"obs":n}:
        fail("native","an absolute data-object-property reference no longer binds and dissects like the short-name form")
    weak=_odx_request(_odx_document(sole),held,weak=True)
    if bytes(weak.encode(obs=n))!=big or weak.decode(big)!={"obs":n}:
        fail("native","the pinned model no longer encodes a weak-reference-resolved document identically")
    boolish=bytes(req.encode(obs=True))
    if boolish!=b"\x00\x00\x00\x01":
        fail("native",f"a boolean observation now encodes to {boolish.hex()}; the recorded acceptance of a boolean as the integer one needs re-measurement")
    for label,act,want in (
            ("an omitted observation",lambda:req.encode(),"EncodeError"),
            ("an unknown parameter name",lambda:req.encode(nonesuch=n),"OdxError"),
            ("a value one wider than the property",lambda:req.encode(obs=n+2**32),"EncodeError"),
            ("a negative value",lambda:req.encode(obs=-1),"OdxError"),
            ("a decimal string",lambda:req.encode(obs=str(n)),"EncodeError"),
            ("a floating point value",lambda:req.encode(obs=float(n)),"EncodeError"),
            ("an octet string",lambda:req.encode(obs=big),"EncodeError")):
        outcome=None
        try:
            act()
        except (EncodeError,OdxError) as exc:
            outcome=type(exc).__name__
        if outcome is None:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
        if outcome!=want:
            fail("native",f"{label} raised {outcome} rather than the reviewed {want}")
    if odxexceptions.strict_mode is not True:
        fail("native","the pinned model no longer defaults to its strict diagnostic mode")
    if not issubclass(EncodeError,OdxError) or not issubclass(EncodeError,Warning):
        fail("native","the pinned model's encode failure no longer derives from both OdxError and Warning")
    lenient=None
    previous=odxexceptions.strict_mode
    quiet=odxexceptions.logger.disabled
    odxexceptions.strict_mode=False
    odxexceptions.logger.disabled=True
    try:
        try:
            bytes(req.encode(obs=-1))
            lenient="accepted"
        except (EncodeError,OdxError):
            lenient="refused"
    finally:
        odxexceptions.strict_mode=previous
        odxexceptions.logger.disabled=quiet
    if lenient!="accepted":
        fail("native",f"with the pinned model's strict flag cleared a negative observation is {lenient}; the recorded advisory-only refusal needs re-measurement")
    if odxexceptions.strict_mode is not True:
        fail("native","the pinned model's strict flag was not restored")
    orphan=_odx_request(_odx_document(sole),[])
    gc.collect()
    dangling=None
    try:
        dangling="accepted as "+bytes(orphan.encode(obs=n)).hex()
    except ReferenceError:
        dangling="refused as ReferenceError"
    if dangling!="refused as ReferenceError":
        fail("native",f"a request whose database was released now reports {dangling}; the recorded weak-proxy failure needs re-measurement")

def odx_dop_u32(contract,p,value):
    """Encode and dissect one observation with the pinned ODX diagnostic object model."""
    return _exchange_slice(contract,p,value,"odx_dop_u32")

_XCP="0.31.0"

def _pyxcp_pinned():
    """Refuse any pyxcp other than the pinned XCP master model."""
    import importlib.metadata as metadata
    found=metadata.version("pyxcp")
    if found!=_XCP:
        fail("native",f"pyxcp {_XCP} is the pinned XCP master model, found {found}")

def _xcp_exchange(n):
    """Carry one observation through the pinned XCP command table, response model and CAN transport framing."""
    _pyxcp_pinned()
    from pyxcp import checksum,types
    from pyxcp.transport import can as xcp
    import can as pycan
    le=n.to_bytes(4,"little");big=n.to_bytes(4,"big")
    intel=types.ByteOrder.INTEL;motorola=types.ByteOrder.MOTOROLA
    for name,code in (("CONNECT",255),("DISCONNECT",254),("GET_STATUS",253),("GET_SEED",248),("SET_MTA",246),
                      ("UPLOAD",245),("SHORT_UPLOAD",244),("BUILD_CHECKSUM",243),("DOWNLOAD",240),("SHORT_DOWNLOAD",237)):
        got=int(getattr(types.Command,name))
        if got!=code:
            fail("native",f"the pinned command table reports {name} as {got} rather than {code:#04x}; the reviewed request framing needs re-measurement")
    if int(types.Command.GET_VERSION)!=49152:
        fail("native",f"the pinned command table now reports GET_VERSION as {int(types.Command.GET_VERSION)} rather than the measured 49152; an upstream correction to the documented octet changes how the reviewed command table decodes and needs re-measurement")
    if types.COMMAND_CATEGORIES[types.Command.DOWNLOAD] is not types.CommandCategory.CAL_PAG:
        fail("native","the pinned category table no longer classifies the download command with the reviewed category, so the request that was measured is not the request being carried")
    req=bytes([int(types.Command.DOWNLOAD),4])+le
    if len(req)!=6 or req[:2]!=bytes([0xF0,4]) or req[2:]!=le:
        fail("native",f"the download request for the observation serialises to {req.hex()} rather than six octets with the command octet 0xf0, the element count four and the observation little-endian last")
    element={"bitOffset":1,"size":4,"address":n,"addressExt":0}
    wide=types.DaqElement.build(element,byteOrder=intel)
    tight=types.DaqElement.build(element,byteOrder=motorola)
    if wide!=bytes([1,4])+le+bytes(2) or tight!=bytes([1,4])+big+bytes(2):
        fail("native",f"the reviewed acquisition element encodes to {wide.hex()} and {tight.hex()} rather than eight octets carrying the observation at octets two to five in each byte order")
    for blob,order,label in ((wide,intel,"little-endian"),(tight,motorola,"big-endian")):
        if int(types.DaqElement.parse(blob,byteOrder=order)["address"])!=n:
            fail("native",f"the {label} acquisition element dissection does not report the observation")
    if not _refused(lambda: types.DaqElement.build(element),"pyxcp"):
        fail("native","an acquisition element built without a byte-order context was accepted; the pinned model was measured to refuse to choose an octet order on its own")
    if not _refused(lambda: types.DaqElement.sizeof(),"pyxcp"):
        fail("native","the acquisition element now reports a fixed size; it was measured as context-dependent because its address field follows the byte-order context")
    total=sum(req)
    for algo,modulus in (("XCP_ADD_11",256),("XCP_ADD_12",65536),("XCP_ADD_14",2**32)):
        if checksum.calculate_checksum(req,algo)!=total%modulus:
            fail("native",f"{algo} no longer equals the octet sum of the request reduced modulo {modulus}, so the reviewed adder behaviour changed")
    if checksum.calculate_checksum(req,"XCP_ADD_12")!=checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native","the two-byte and four-byte adders now disagree for a request whose octet sum fits both widths; the reviewed equivalence needs re-measurement")
    cs16=checksum.calculate_checksum(req,"XCP_CRC_16")
    csccitt=checksum.calculate_checksum(req,"XCP_CRC_16_CITT")
    cs32=checksum.calculate_checksum(req,"XCP_CRC_32")
    for algo,value in (("XCP_ADD_11",checksum.calculate_checksum(req,"XCP_ADD_11")),("XCP_ADD_12",checksum.calculate_checksum(req,"XCP_ADD_12")),
                      ("XCP_CRC_16",cs16),("XCP_CRC_16_CITT",csccitt),("XCP_CRC_32",cs32)):
        width=8 if algo=="XCP_ADD_11" else (16 if algo.startswith("XCP_CRC_16") or algo=="XCP_ADD_12" else 32)
        if not 0<=value<2**width:
            fail("native",f"{algo} returned {value}, outside the {width}-bit range the reviewed algorithm is bounded to")
    if cs16==csccitt:
        fail("native","the crc-16 and crc-16-ccitt tables now agree on the request carrying the observation; the measured algorithm tables never agree for this frame")
    if total>=256 and checksum.calculate_checksum(req,"XCP_ADD_11")==checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native",f"the one-byte adder no longer truncates the octet sum {total} below the four-byte adder's result")
    if total<256 and checksum.calculate_checksum(req,"XCP_ADD_11")!=checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native",f"with an octet sum of {total} below one byte the one- and four-byte adders now disagree")
    words=[checksum.calculate_checksum(req,algo) for algo in ("XCP_ADD_22","XCP_ADD_24","XCP_ADD_44")]
    if any(not 0<=value<2**32 for value in words):
        fail("native",f"the word adders now report {words}, outside the thirty-two-bit range the reviewed helpers are bounded to")
    if sorted(checksum.ALGO)!=sorted(("XCP_ADD_11","XCP_ADD_12","XCP_ADD_14","XCP_ADD_22","XCP_ADD_24","XCP_ADD_44",
                                      "XCP_CRC_16","XCP_CRC_16_CITT","XCP_CRC_32","XCP_USER_DEFINED")):
        fail("native",f"the pinned algorithm table now offers {sorted(checksum.ALGO)} rather than the reviewed ten names")
    if checksum.check is not checksum.calculate_checksum:
        fail("native","the pinned module's public checksum entry point is no longer the reviewed alias of the same function")
    unknown=None
    try:
        unknown=f"accepted as {checksum.check(req,'XCP_NONE')}"
    except ValueError as err:
        unknown=str(err)
    if unknown!="Unknown format code 'd' for object of type 'str'":
        fail("native",f"an algorithm name the table does not hold now reports {unknown!r}; the reviewed refusal is an error-path defect in the pinned module that raises a formatting error instead of its intended message")
    user=None
    try:
        user=f"accepted as {checksum.check(req,'XCP_USER_DEFINED')}"
    except ValueError as err:
        user=str(err)
    if "requires a master" not in user:
        fail("native",f"the user-defined algorithm without a configured master now reports {user!r} rather than the reviewed refusal")
    if checksum.pad_to_word_size(req,4)!=req+bytes(2) or checksum.pad_to_word_size(req,8)!=req+bytes(2):
        fail("native","zero-padding a six-octet request to a four- or eight-octet word no longer appends exactly two reserved octets")
    if checksum.pad_to_word_size(req,6)!=req:
        fail("native","a request whose length is already an exact multiple of the word size is no longer returned unchanged; the measured helper adds a full padding word rather than none")
    cs=checksum.calculate_checksum(req,"XCP_CRC_16")
    for order,octets in ((intel,cs.to_bytes(4,"little")),(motorola,cs.to_bytes(4,"big"))):
        resp=types.BuildChecksumResponse.build({"checksumType":"XCP_CRC_16","checksum":cs},byteOrder=order)
        if len(resp)!=7 or resp[0]!=0x07 or resp[1:3]!=bytes(2) or resp[3:]!=octets:
            fail("native",f"the checksum response built under the reviewed byte order serialises to {resp.hex()} rather than seven octets with the algorithm identifier 0x07, two reserved octets and the checksum in that order")
        parsed=types.BuildChecksumResponse.parse(resp,byteOrder=order)
        if str(parsed.checksumType)!="XCP_CRC_16" or int(parsed.checksum)!=cs:
            fail("native","the dissected checksum response does not report the reviewed algorithm identifier and checksum")
        if checksum.validate_checksum(req,parsed) is not True:
            fail("native","the pinned validator does not accept its own checksum response for the request the observation travelled in")
        broken=bytearray(resp);broken[6]^=1
        if checksum.validate_checksum(req,types.BuildChecksumResponse.parse(bytes(broken),byteOrder=order)) is not False:
            fail("native","the pinned validator accepts a checksum response whose last octet was altered")
    plain=None
    try:
        plain=f"accepted as {checksum.validate_checksum(req,{'checksumType':'XCP_CRC_16','checksum':cs})}"
    except TypeError as err:
        plain=str(err)
    if plain!="paramter `cs` shall be the return value of buldChecksum().":
        fail("native",f"a plain mapping in place of the parsed response now reports {plain!r}; the reviewed text is pinned upstream spelling and needs re-measurement")
    for octet,name in ((0xFF,"OK"),(0xFE,"ERR"),(0xFD,"EV"),(0xFC,"SERV")):
        got=types.Response.parse(bytes([octet]))["type"]
        if str(got)!=name:
            fail("native",f"the status octet {octet:#04x} dissects as {got} rather than the reviewed {name}")
    raw=types.Response.parse(b"\x00")["type"]
    if int(raw)!=0 or isinstance(raw,str):
        fail("native",f"an unlisted status octet now reports {raw!r} of type {type(raw).__name__}; the measured model returns the numeric value without a name and without refusing it")
    if not _refused(lambda: types.Response.parse(b""),"pyxcp"):
        fail("native","an empty response packet now dissects; the measured model requires the status octet to be present")
    for width in (4,8):
        rmw=types.DbgReadModifyWriteResponse.build({"value":n},width=width,byteOrder=intel)
        if rmw!=bytes(width-1)+n.to_bytes(width,"little"):
            fail("native",f"a debug read-modify-write response at width {width} encodes to {rmw.hex()} rather than {width-1} reserved octets and the observation")
    rmw_big=types.DbgReadModifyWriteResponse.build({"value":n},width=4,byteOrder=motorola)
    if rmw_big!=bytes(3)+big:
        fail("native",f"a debug read-modify-write response at width four under the big-byte order encodes to {rmw_big.hex()} rather than three reserved octets and the observation")
    if int(types.DbgReadModifyWriteResponse.parse(rmw_big,width=4,byteOrder=motorola)["value"])!=n:
        fail("native","the dissected debug response does not report the observation")
    if not _refused(lambda: types.DbgReadModifyWriteResponse.build({"value":n},width=4),"pyxcp"):
        fail("native","a debug response built with a width but no byte order was accepted; the measured model refuses before choosing an octet order")
    if not _refused(lambda: types.DbgReadModifyWriteResponse.build({"value":n},byteOrder=intel),"pyxcp"):
        fail("native","a debug response built without a width context was accepted; the measured model refuses before selecting the value field")
    if types.DbgReadModifyWriteResponse.build({"value":n},width=3,byteOrder=intel)!=b"":
        fail("native",f"a debug response at the unlisted width three no longer encodes to nothing; the measured model silently drops the observation, which the reviewed refusal cases depend on")
    for width in (1,2):
        enc=None
        try:
            enc=types.DbgReadModifyWriteResponse.build({"value":n},width=width,byteOrder=intel)
        except Exception as err:
            enc=f"refused as {type(err).__name__}"
        if n>=256**width:
            if not isinstance(enc,str):
                fail("native",f"an observation too wide for the debug width {width} was encoded to {bytes(enc).hex()}")
        elif enc!=bytes(width-1)+n.to_bytes(width,"little"):
            fail("native",f"an observation that fits the debug width {width} encodes to {bytes(enc).hex()} rather than {width-1} reserved octets and {width} little-endian octets")
    frame=xcp.pad_frame(req,True,0x00)
    if len(frame)!=8 or frame[:6]!=req or frame[6:]!=bytes(2):
        fail("native",f"the request on a padded CAN frame is {frame.hex()} rather than the six request octets followed by two zero octets")
    if int.from_bytes(frame[2:6],"little")!=n:
        fail("native","the observation cannot be recovered from the octets of the padded frame where it was placed")
    if xcp.pad_frame(req,False,0x00)!=req:
        fail("native","a request on an unpadded frame is no longer returned as its own six octets")
    if (xcp.set_DLC(len(req)),xcp.set_DLC(8),xcp.set_DLC(0),xcp.set_DLC(9),xcp.set_DLC(13))!=(6,8,0,12,16):
        fail("native",f"the reviewed data-length-code mapping now reports {(xcp.set_DLC(len(req)),xcp.set_DLC(8),xcp.set_DLC(0),xcp.set_DLC(9),xcp.set_DLC(13))} rather than six, eight, zero, twelve and sixteen")
    if not _refused(lambda: xcp.set_DLC(-1),"pyxcp"):
        fail("native","a negative frame length is now accepted by the data-length-code helper")
    standard=xcp.Identifier(0x123)
    if (standard.raw_id,standard.is_extended,standard.type_str)!=(291,False,"S"):
        fail("native",f"the reviewed eleven-bit identifier now reports {(standard.raw_id,standard.is_extended,standard.type_str)} rather than 291, not extended and the standard type letter")
    if standard.create_filter_from_id()!={"can_id":291,"can_mask":2047,"extended":False}:
        fail("native",f"the identifier filter the pinned model derives now reports {standard.create_filter_from_id()} rather than the reviewed identifier, full eleven-bit mask and standard-frame flag")
    widened=xcp.Identifier.make_identifier(0x18DAF110,True)
    if (widened.raw_id,widened.is_extended,widened.type_str)!=(2564485392,True,"E"):
        fail("native",f"the reviewed twenty-nine-bit identifier now reports {(widened.raw_id,widened.is_extended,widened.type_str)} rather than the flagged raw value, extended and the extended type letter")
    if xcp.stripIdentifier(0x18DAF110)!=0x18DAF110 or xcp.stripIdentifier(0x123)!=0x123:
        fail("native","the reviewed identifier-stripping helper no longer returns the identifier it was given")
    if xcp.is_extended_identifier(0x80000123) is not True or xcp.is_extended_identifier(0x18DAF110) is not False:
        fail("native",f"the pinned extended-identifier predicate now reports {xcp.is_extended_identifier(0x80000123)} for a flagged identifier and {xcp.is_extended_identifier(0x18DAF110)} for a twenty-nine-bit identifier without the flag; the measured predicate reads the extended flag bit rather than the magnitude")
    if xcp.is_extended_identifier(widened.raw_id) is not True:
        fail("native","the raw value the identifier factory produced is not reported as extended by the pinned predicate, so the two helpers no longer agree")
    out_of_range=None
    try:
        out_of_range=f"accepted as {xcp.Identifier(0x800).raw_id}"
    except xcp.IdentifierOutOfRangeError as err:
        out_of_range=str(err)
    if out_of_range!="11-bit identifier 2048 is out of range":
        fail("native",f"an eleven-bit constructor given an over-wide identifier now reports {out_of_range!r} rather than the reviewed refusal")
    pair=[0x123,0x124]
    if xcp.calculate_filter(pair)!=(pair[0]&pair[1],0x7FF&~(pair[0]^pair[1])):
        fail("native",f"the derived filter pair now reports {xcp.calculate_filter(pair)} rather than the conjunction of the identifiers and the mask of their difference")
    if xcp.calculate_filter([0x7FF])!=(2047,2047):
        fail("native",f"a single identifier now derives {xcp.calculate_filter([0x7FF])} rather than the reviewed identifier with the full eleven-bit mask")
    if xcp.calculate_filter([0x18DAF110])!=(0x18DAF110,2047):
        fail("native",f"a twenty-nine-bit identifier now derives {xcp.calculate_filter([0x18DAF110])}; the measured helper keeps the eleven-bit mask regardless of the identifier width")
    if not _refused(lambda: xcp.calculate_filter([]),"pyxcp"):
        fail("native","an empty identifier list is now accepted by the filter helper; the measured reduction refuses with no initial value")
    bus=pycan.Message(arbitration_id=0x123,data=req,is_extended_id=False)
    other=pycan.Message(arbitration_id=0x323,data=req,is_extended_id=False)
    wide_bus=pycan.Message(arbitration_id=0x123,data=req,is_extended_id=True)
    accept=xcp.SoftwareFilter()
    if accept.state is not xcp.FilterState.REJECT_ALL or accept.accept(bus):
        fail("native","a fresh software filter no longer starts by rejecting every frame")
    accept.accept_all()
    if not accept.accept(other) or accept.state is not xcp.FilterState.ACCEPT_ALL:
        fail("native","the reviewed accept-all transition no longer lets every frame through")
    if not accept.accept(0x123) or not accept.accept(None):
        fail("native","under accept-all the pinned helper no longer answers before inspecting the frame; the measured short-circuit reports a bare integer as accepted")
    accept.set_filters([{"can_id":0x123,"can_mask":0x7FF,"extended":False}])
    if (accept.accept(bus),accept.accept(other),accept.accept(wide_bus))!=(True,False,False):
        fail("native","the reviewed filter now admits a different set of frames than the matching identifier alone")
    if accept.state is not xcp.FilterState.FILTERING:
        fail("native","setting a filter list no longer moves the reviewed state to filtering")
    bare=None
    try:
        bare=f"accepted as {accept.accept(0x123)}"
    except AttributeError as err:
        bare=str(err)
    if bare!="'int' object has no attribute 'is_extended_id'":
        fail("native",f"the filter now reports {bare!r} for a bare integer while filtering; the measured refusal is an attribute error on the frame's extended flag")
    accept.reject_all()
    if accept.accept(bus) or accept.accept(0x123):
        fail("native","the reviewed reject-all transition no longer drops every frame and every value alike")
    accept.set_filters([0x123])
    if accept.state is not xcp.FilterState.FILTERING:
        fail("native","a filter list holding a bare integer no longer moves the reviewed state to filtering, so the measured silent acceptance at set time changed")
    loose=None
    try:
        loose=f"accepted as {accept.accept(bus)}"
    except TypeError as err:
        loose=str(err)
    if loose!="argument of type 'int' is not iterable":
        fail("native",f"matching a frame against a bare integer filter entry now reports {loose!r}; the measured refusal is a type error from iterating the entry")
    accept.set_filters([])
    if accept.accept(bus) or accept.state is not xcp.FilterState.FILTERING:
        fail("native","an empty filter list no longer leaves the reviewed state filtering while dropping every frame")
    accept.set_filters([{"can_id":0x123,"can_mask":0x7FF}])
    if not accept.accept(bus):
        fail("native","a filter entry without an explicit frame-type key no longer matches the reviewed standard frame; the measured helper treats the absent flag as a match")

def xcp_can_u32(contract,p,value):
    """Encode and dissect one observation with the pinned XCP model and its CAN transport framing."""
    return _exchange_slice(contract,p,value,"xcp_can_u32")

_A2LMODEL = "0.0.2"


def _a2lmodel_pinned():
    """Refuse any a2lmodel other than the pinned A2L description model."""
    import importlib.metadata as metadata
    found = metadata.version("a2lmodel")
    if found != _A2LMODEL:
        fail("native", f"a2lmodel {_A2LMODEL} is the pinned A2L description model, found {found}")


_A2L_ELEMENT_NAMES = ["A2LBlock", "A2LModel", "A2LParser", "AxisPts", "BlockBuilder",
                      "Characteristic", "CompuMethod", "CompuVTab", "DaqConfig", "DaqEvent",
                      "Function", "Group", "Measurement", "MemorySegment", "PageInfo",
                      "ProtocolLayer", "RecordLayout", "SegmentInfo", "XcpOnCanConfig",
                      "XcpOnCanFdConfig"]

_A2L_DICT_KEYS = ["axis_pts", "characteristics", "compu_methods", "compu_vtabs", "daq",
                  "daq_events", "functions", "groups", "measurements", "memory_segments",
                  "module_name", "project_name", "protocol_layer", "raw_blocks",
                  "record_layouts", "xcp_on_can"]


def _a2l_description_text(n):
    """One repository-authored description carrying the observation in every address slot."""
    hx = "0x" + format(n, "x")
    return "\n".join([
        "ASAP2_VERSION 1 61",
        "/begin PROJECT OaifMinimum \"OAIF minimum description\"",
        "/begin HEADER \"0001.00.00\"",
        "/end HEADER",
        "/begin MODULE OaifEcu \"minimum module\"",
        "/begin IF_DATA XCPplus",
        "/begin PROTOCOL_LAYER",
        "1000 1 2 3 4 5 6 7 240 255",
        "BYTE_ORDER_MSBL_FIRST ADDRESS_GRANULARITY_DWORD",
        "OPTIONAL_CMD GET_VERSION",
        "OPTIONAL_CMD SET_MTA",
        "COMMUNICATION_MODE_SUPPORTED MASTER 4 1",
        "/end PROTOCOL_LAYER",
        "/end IF_DATA",
        "/begin IF_DATA XCPplus",
        "/begin DAQ",
        "DYNAMIC 64 32 1",
        "IDENTIFICATION_FIELD_TYPE_2",
        "GRANULARITY_ODT_ENTRY_SIZE_DAQ 1 2",
        "BIT_STIM_SUPPORTED",
        "/begin EVENT",
        "1",
        "\"OaifEvent\"",
        "\"OE\"",
        "DAQ",
        "8 1000 1 0",
        "/end EVENT",
        "/end DAQ",
        "/end IF_DATA",
        "/begin IF_DATA XCPplus",
        "/begin XCP_ON_CAN",
        "100",
        "CAN_ID_BROADCAST 0x457",
        "CAN_ID_MASTER 0x456",
        "CAN_ID_SLAVE 0x455",
        "BAUDRATE 500000",
        "SAMPLE_POINT 87",
        "SAMPLE_RATE_3",
        "BTL_CYCLES 9",
        "SJW 1",
        "SYNC_EDGE_PASSIVE",
        "/begin CAN_FD",
        "MAX_DLC_REQUIRED",
        "MAX_DLC 64",
        "CAN_FD_DATA_TRANSFER_BAUDRATE 2000000",
        "SECONDARY_SAMPLE_POINT 80",
        "TRANSCEIVER_DELAY_COMPENSATION 4",
        "/end CAN_FD",
        "/end XCP_ON_CAN",
        "/end IF_DATA",
        "/begin MOD_PAR",
        "/begin MOD_COMMON \"common\"",
        "BYTE_ORDER_MSBL_FIRST",
        "DEPOSIT ABSOLUTE",
        "/end MOD_COMMON",
        "/begin MEMORY_SEGMENT OaifCode \"code segment\"",
        "CODE FLASH",
        "INTERN " + hx + " 0x1000 -1 -1 -1 -1 -1",
        "/begin IF_DATA",
        "/begin XCPplus",
        "/begin SEGMENT",
        "0 2 0 0 0",
        "/begin CHECKSUM",
        "XCP_CRC_16",
        "/end CHECKSUM",
        "/begin PAGE",
        "0 ECU_ACCESS_READ XCP_READ_ACCESS_ALLOWED XCP_WRITE_ACCESS_DENIED",
        "/end PAGE",
        "/begin PAGE",
        "1 ECU_ACCESS_READ_WRITE XCP_READ_ACCESS_ALLOWED XCP_WRITE_ACCESS_ALLOWED",
        "/end PAGE",
        "/end SEGMENT",
        "/end XCPplus",
        "/end IF_DATA",
        "/end MEMORY_SEGMENT",
        "/end MOD_PAR",
        "/begin RECORD_LAYOUT RL_Oaif",
        "FNC_VALUE 1",
        "NOP 3",
        "REC_LAYOUT_VERSION_4 254",
        "/end RECORD_LAYOUT",
        "/begin COMPU_METHOD CM_IDENT",
        "\"identity\"",
        "IDENTICAL",
        "\"%6.1\"",
        "\"unitless\"",
        "COEFFS 0 1 0 0 0 0",
        "/end COMPU_METHOD",
        "/begin COMPU_VTAB CV_STATE",
        "\"state\"",
        "TAB_VERB",
        "2",
        "0 \"idle\"",
        "1 \"live\"",
        "/end COMPU_VTAB",
        "/begin MEASUREMENT OaifMeas",
        "\"observation value\"",
        "UBYTE",
        "CM_IDENT",
        "1 65535",
        "ECU_ADDRESS " + hx,
        "SYMBOL_LINK \"OaifSymbol\" 2",
        "/end MEASUREMENT",
        "/begin CHARACTERISTIC OaifChar",
        "\"observation parameter\"",
        "VALUE",
        hx,
        "RL_Oaif",
        "0",
        "CM_IDENT",
        "0",
        "4294967295",
        "SYMBOL_LINK \"OaifParam\" 0",
        "/end CHARACTERISTIC",
        "/begin AXIS_PTS OaifAxis",
        "\"observation axis\"",
        hx,
        "OaifMeas",
        "RL_Oaif",
        "4",
        "CM_IDENT",
        "3",
        "0",
        "10",
        "BYTE_ORDER_MSB_FIRST",
        "FORMAT \"%8.2\"",
        "/end AXIS_PTS",
        "/begin GROUP OaifGroup",
        "\"observation group\"",
        "/begin REF_MEASUREMENT",
        "OaifMeas",
        "/end REF_MEASUREMENT",
        "/end GROUP",
        "/begin FUNCTION OaifFunction",
        "\"observation function\"",
        "/begin LOC_MEASUREMENT",
        "OaifMeas",
        "OaifChar",
        "/end LOC_MEASUREMENT",
        "/end FUNCTION",
        "/end MODULE",
        "/end PROJECT",
    ])


def _a2l_description_exchange(n):
    """Carry one observation through the pinned A2L parser, its element tables and its writer."""
    _a2lmodel_pinned()
    from a2lmodel import a2l_model as am
    import json
    hx = "0x" + format(n, "x")
    counted = "305419896"
    text = _a2l_description_text(n)
    parser = am.A2LParser()
    model = parser.parse_text(text)
    if (model.project_name, model.module_name) != ("OaifMinimum", "OaifEcu"):
        fail("native", f"the description header block reports {(model.project_name, model.module_name)} rather than the reviewed project and module names")
    if text.count("\n") + 1 != 142:
        fail("native", f"the authored description is {text.count(chr(10)) + 1} lines rather than the reviewed one hundred forty-two that carry every element")
    if sorted(name for name in _A2L_ELEMENT_NAMES if not hasattr(am, name)):
        fail("native", f"the pinned model no longer publishes {sorted(name for name in _A2L_ELEMENT_NAMES if not hasattr(am, name))} of the reviewed element classes")
    root = model.raw_blocks[0]
    if root.name != "ROOT" or [c.name for c in root.children] != ["PROJECT"] or root.lines != ["ASAP2_VERSION 1 61"]:
        fail("native", f"the block tree root is {root.name} holding {[c.name for c in root.children]} with loose lines {root.lines}; the reviewed tree keeps the version line outside the project block")
    proj = root.get_first_child("PROJECT")
    if proj.args != ["OaifMinimum", "OAIF minimum description"]:
        fail("native", f"the project block arguments are {proj.args!r}; the reviewed tokenizer folds the quoted long identifier into one argument")
    if root.get_first_child("project") is not proj or proj.get_children("NOPE") != [] or proj.get_first_child("NOPE") is not None:
        fail("native", "the reviewed case-insensitive child lookup or the empty answer for an unknown block name changed")
    module = proj.get_first_child("MODULE")
    if [c.name for c in module.children] != ["IF_DATA", "IF_DATA", "IF_DATA", "MOD_PAR",
                                             "RECORD_LAYOUT", "COMPU_METHOD", "COMPU_VTAB",
                                             "MEASUREMENT", "CHARACTERISTIC", "AXIS_PTS",
                                             "GROUP", "FUNCTION"]:
        fail("native", f"the module holds {[c.name for c in module.children]} rather than the twelve reviewed child blocks")
    if proj.get_first_child("HEADER").lines != []:
        fail("native", f"the header block retains {proj.get_first_child('HEADER').lines!r}; the reviewed parser records quoted header text only in the block arguments")
    pl = model.protocol_layer
    if pl is None:
        fail("native", "the pinned parser reports no protocol layer for a description that carries one, so the reviewed XCP configuration is not being read")
    if (pl.version, pl.byte_order, pl.address_granularity) != (1000, "BYTE_ORDER_MSBL_FIRST", "ADDRESS_GRANULARITY_DWORD"):
        fail("native", f"the protocol layer reports {(pl.version, pl.byte_order, pl.address_granularity)} rather than the reviewed version, byte order and address granularity")
    if pl.timing_values != [1, 2, 3, 4, 5, 6, 7, 240, 255]:
        fail("native", f"the timing run reads {pl.timing_values} rather than the nine reviewed integers up to the byte-order keyword")
    if (pl.max_cto, pl.max_dto) != (7, 240):
        fail("native", f"the pinned parser reports the command and data maxima as {(pl.max_cto, pl.max_dto)}; the reviewed reading takes the third and second integers from the end of the run, so the description's final integer 255 is never reported as a maximum")
    if pl.optional_cmds != ["GET_VERSION", "SET_MTA"] or pl.communication_mode != "MASTER" or (pl.master_max_bs, pl.master_min_st) != (4, 1):
        fail("native", f"the optional-command list, communication mode and master pair read {(pl.optional_cmds, pl.communication_mode, pl.master_max_bs, pl.master_min_st)} rather than the reviewed values; the pinned model stores the token following COMMUNICATION_MODE_SUPPORTED, which is the MASTER keyword and not its mode value")
    if len(pl.raw) != 5:
        fail("native", f"the protocol layer keeps {len(pl.raw)} raw lines rather than the reviewed five")
    dq = model.daq
    if dq is None or (dq.mode, dq.max_daq, dq.max_event_channel, dq.min_daq) != ("DYNAMIC", 64, 32, 1):
        fail("native", f"the acquisition configuration reads {None if dq is None else (dq.mode, dq.max_daq, dq.max_event_channel, dq.min_daq)} rather than the reviewed dynamic mode with sixty-four lists, thirty-two channels and one minimum")
    if (dq.identification_field_type, dq.odt_entry_granularity_daq, dq.max_odt_entry_size_daq, dq.max_odt_entry_size_stim, dq.bit_stim_supported) != ("IDENTIFICATION_FIELD_TYPE_2", "GRANULARITY_ODT_ENTRY_SIZE_DAQ", 1, None, True):
        fail("native", f"the acquisition granularity fields read {(dq.identification_field_type, dq.odt_entry_granularity_daq, dq.max_odt_entry_size_daq, dq.max_odt_entry_size_stim, dq.bit_stim_supported)}; the pinned model stores the granularity keyword without its suffix and reads only the DAQ-side entry size")
    if len(model.daq_events) != 1 or model.daq_events is model.daq.events:
        fail("native", f"the event list holds {len(model.daq_events)} entries and is {'the same object' if model.daq_events is model.daq.events else 'a copy'}; the reviewed model copies the acquisition events")
    ev = dq.events[0]
    if (ev.name, ev.short_name, ev.event_channel_number, ev.type, ev.max_daq_list, ev.cycle, ev.time_unit, ev.priority) != ("", None, 1, "DAQ", 8, 1000, 1, 0):
        fail("native", f"the event reads {(ev.name, ev.short_name, ev.event_channel_number, ev.type, ev.max_daq_list, ev.cycle, ev.time_unit, ev.priority)}; the pinned model only accepts a name from a token that still carries its quotes, and the tokenizer removes them first, so an event name is never recorded")
    xc = model.xcp_on_can
    if (xc.version, xc.can_id_broadcast, xc.can_id_master, xc.can_id_slave, xc.baudrate, xc.sample_point, xc.btl_cycles, xc.sjw) != (100, 1111, 1110, 1109, 500000, 87, 9, 1):
        fail("native", f"the CAN layer reads {(xc.version, xc.can_id_broadcast, xc.can_id_master, xc.can_id_slave, xc.baudrate, xc.sample_point, xc.btl_cycles, xc.sjw)} rather than the reviewed identifiers and bit timing")
    if (xc.sample_rate, xc.sync_edge, xc.max_dlc_required, xc.max_bus_load, xc.can_id_get_daq_clock_multicast) != (None, None, False, None, None):
        fail("native", f"the CAN layer reports {(xc.sample_rate, xc.sync_edge, xc.max_dlc_required, xc.max_bus_load, xc.can_id_get_daq_clock_multicast)}; the pinned reader needs a key and a value on one line, so the single-token ASAM keywords SAMPLE_RATE_3, SYNC_EDGE_PASSIVE and MAX_DLC_REQUIRED are not carried")
    fd = xc.can_fd
    if (fd.max_dlc, fd.data_transfer_baudrate, fd.secondary_sample_point, fd.tdc, fd.max_dlc_required, fd.sample_point) != (64, 2000000, 80, "4", False, None):
        fail("native", f"the flexible-data-rate layer reads {(fd.max_dlc, fd.data_transfer_baudrate, fd.secondary_sample_point, fd.tdc, fd.max_dlc_required, fd.sample_point)}; the transceiver delay value is kept as text rather than as a number")
    ms = model.memory_segments[0]
    if (ms.name, ms.long_identifier, ms.class_type, ms.memory_type, ms.size, ms.address) != ("OaifCode", "code segment", "CODE", "FLASH", 4096, n):
        fail("native", f"the memory segment reports {(ms.name, ms.long_identifier, ms.class_type, ms.memory_type, ms.size, ms.address)} rather than the reviewed class, type, size and the observation as its address")
    if ms.attributes != ["-1", "-1", "-1", "-1", "-1"] or not isinstance(ms.address, int):
        fail("native", f"the segment carries {ms.attributes!r} of type {type(ms.address).__name__}; the reviewed surplus reserved tokens stay text")
    si = ms.segment_info
    if si is None:
        fail("native", "the segment reports no nested interface data, so the reviewed page model is not being read")
    if (si.segment_number, si.num_pages, si.address_extension, si.compression_method, si.encryption_method, si.checksum_type) != (0, 2, 0, 0, 0, "XCP_CRC_16"):
        fail("native", f"the segment information reads {(si.segment_number, si.num_pages, si.address_extension, si.compression_method, si.encryption_method, si.checksum_type)} rather than the reviewed five integers and checksum name")
    if len(si.pages) != 2 or (si.pages[0].page_number, si.pages[0].ecu_access, si.pages[0].xcp_read_access, si.pages[0].xcp_write_access) != (0, "ECU_ACCESS_READ", "XCP_READ_ACCESS_ALLOWED", "XCP_WRITE_ACCESS_DENIED"):
        fail("native", f"the page table reads {[(p.page_number, p.ecu_access, p.xcp_read_access, p.xcp_write_access) for p in si.pages]} rather than the reviewed two pages with their three access tokens")
    rl = model.record_layouts[0]
    if rl.entries != ["FNC_VALUE 1", "NOP 3", "REC_LAYOUT_VERSION_4 254"]:
        fail("native", f"the record layout entries are {rl.entries!r}; the reviewed model keeps each whole line as one entry without tokenising it")
    cm = model.compu_methods[0]
    if (cm.name, cm.description, cm.method_type, cm.format_str, cm.unit, cm.coeffs) != ("CM_IDENT", "identity", "IDENTICAL", "%6.1", "unitless", [0.0, 1.0, 0.0, 0.0, 0.0, 0.0]):
        fail("native", f"the computation method reads {(cm.name, cm.description, cm.method_type, cm.format_str, cm.unit, cm.coeffs)} rather than the reviewed identity method with six floating-point coefficients")
    cv = model.compu_vtabs[0]
    if (cv.tab_type, cv.entries) != ("TAB_VERB", [(0, "idle"), (1, "live")]):
        fail("native", f"the verbal table reads {(cv.tab_type, cv.entries)} rather than the reviewed two counted pairs")
    me = model.measurements[0]
    if (me.name, me.description, me.datatype, me.compu_method, me.params, me.address, me.symbol_link) != ("OaifMeas", "observation value", "UBYTE", "CM_IDENT", [], None, ("OaifSymbol", 2)):
        fail("native", f"the measurement reads {(me.name, me.description, me.datatype, me.compu_method, me.params, me.address, me.symbol_link)} rather than the reviewed typed measurement with its symbol link")
    if me.ecu_address != n or (me.lower_limit, me.upper_limit) != (1.0, 65535.0):
        fail("native", f"the measurement carries {me.ecu_address} with limits {(me.lower_limit, me.upper_limit)} rather than the observation at an ECU address and the reviewed floating-point limit pair")
    ch = model.characteristics[0]
    if (ch.name, ch.char_type, ch.address, ch.record_layout, ch.compu_method, ch.max_diff, ch.symbol_link) != ("OaifChar", "VALUE", n, "RL_Oaif", "CM_IDENT", 0.0, ("OaifParam", 0)):
        fail("native", f"the characteristic reads {(ch.name, ch.char_type, ch.address, ch.record_layout, ch.compu_method, ch.max_diff, ch.symbol_link)} rather than the reviewed value characteristic at the observation address")
    if (ch.lower_limit, ch.upper_limit) != (0.0, 4294967295.0):
        fail("native", f"the characteristic limits read {(ch.lower_limit, ch.upper_limit)}; the reviewed parser takes one value per line for a characteristic, unlike the measurement pair on a single line")
    ax = model.axis_pts[0]
    if (ax.address, ax.input_quantity, ax.record_layout, ax.deposit, ax.compu_method, ax.max_axis_points, ax.format_str) != (n, "OaifMeas", "RL_Oaif", 4, "CM_IDENT", 3, "%8.2"):
        fail("native", f"the axis reads {(ax.address, ax.input_quantity, ax.record_layout, ax.deposit, ax.compu_method, ax.max_axis_points, ax.format_str)} rather than the reviewed axis at the observation address")
    if (ax.lower_limit, ax.upper_limit, ax.byte_order) != (0.0, 10.0, None):
        fail("native", f"the axis reports {(ax.lower_limit, ax.upper_limit, ax.byte_order)}; the reviewed byte-order keyword on its own is not read because the model needs the ASAM form written as a key and a value")
    if model.groups[0].ref_measurements != ["OaifMeas"] or model.functions[0].loc_measurements != ["OaifMeas", "OaifChar"]:
        fail("native", f"the reference lists read {(model.groups[0].ref_measurements, model.functions[0].loc_measurements)} rather than the reviewed references")
    if [len(model.measurements), len(model.characteristics), len(model.compu_methods), len(model.compu_vtabs), len(model.record_layouts), len(model.groups), len(model.functions), len(model.axis_pts), len(model.memory_segments), len(model.raw_blocks)] != [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]:
        fail("native", f"the element counts are {[len(model.measurements), len(model.characteristics), len(model.compu_methods), len(model.compu_vtabs), len(model.record_layouts), len(model.groups), len(model.functions), len(model.axis_pts), len(model.memory_segments), len(model.raw_blocks)]} rather than one of each reviewed element")
    written = model.to_a2l()
    if "\n" in written or written.count("\r") < 100:
        fail("native", f"the writer joins its lines with {written.count(chr(13))} carriage returns and {written.count(chr(10))} newlines rather than the reviewed bare carriage returns")
    head = written.split("\r")
    if head[0] != "ASAP2_VERSION 1 70" or head[2] != "/begin PROJECT OaifMinimum\"\"":
        fail("native", f"the re-serialised description opens with {head[0]!r} and {head[2]!r}; the reviewed writer always states version 1 70 whatever the input declares and leaves no space before the project long identifier")
    if "\t/begin A2ML" not in written or "\t/begin IF_DATA XCPplus" not in written:
        fail("native", "the writer no longer emits the reviewed empty interface-description block or the XCPplus interface tag it writes for the protocol layer")
    if [line.strip() for line in head if "0x" in line] != ["INTERN " + hx + " 0x1000", hx, "ECU_ADDRESS " + hx, hx]:
        fail("native", f"the observation is written to {sorted(line.strip() for line in head if '0x' in line)} rather than the four reviewed address positions")
    again = parser.parse_text(written)
    if (again.measurements[0].ecu_address, again.characteristics[0].address, again.memory_segments[0].address, again.axis_pts[0].address) != (n, n, n, n):
        fail("native", f"the observation survives re-serialisation in {(again.measurements[0].ecu_address, again.characteristics[0].address, again.memory_segments[0].address, again.axis_pts[0].address)} rather than in all four address positions")
    if again.xcp_on_can is not None or again.daq is None or again.daq.max_odt_entry_size_daq is not None or again.daq.identification_field_type is not None:
        fail("native", f"the re-read description reports the CAN layer as {again.xcp_on_can is not None} and the acquisition detail as {(None if again.daq is None else again.daq.identification_field_type, None if again.daq is None else again.daq.max_odt_entry_size_daq)}; the reviewed writer emits no CAN layer and drops the acquisition granularity tokens")
    if again.memory_segments[0].segment_info is not None or again.memory_segments[0].long_identifier is not None or again.memory_segments[0].attributes != []:
        fail("native", "the re-read segment keeps the reviewed page detail, long identifier or reserved attributes that the writer does not emit")
    if again.measurements[0].symbol_link is not None or again.characteristics[0].symbol_link is not None:
        fail("native", "the re-read description keeps a symbol link; the reviewed writer never emits one")
    if again.characteristics[0].upper_limit is not None:
        fail("native", f"the re-read characteristic upper limit is {again.characteristics[0].upper_limit}; the writer puts both limits on one line, which the characteristic reader consumes as its single lower value")
    if (again.protocol_layer.max_cto, again.protocol_layer.max_dto, again.protocol_layer.optional_cmds, again.protocol_layer.communication_mode) != (255, 7, [], None):
        fail("native", f"the re-read protocol layer reports {(again.protocol_layer.max_cto, again.protocol_layer.max_dto, again.protocol_layer.optional_cmds, again.protocol_layer.communication_mode)} rather than the reviewed drift: the writer appends the two maxima to the timing run and emits neither the optional commands nor the communication mode")
    third = parser.parse_text(again.to_a2l())
    if (third.protocol_layer.max_cto, third.protocol_layer.max_dto) != (240, 255):
        fail("native", f"a third pass reports the maxima as {(third.protocol_layer.max_cto, third.protocol_layer.max_dto)}; the reviewed reading drifts back to the description's own pair rather than settling")
    payload = model.to_dict()
    if sorted(payload) != _A2L_DICT_KEYS:
        fail("native", f"the mapping exposes {sorted(payload)} rather than the sixteen reviewed keys")
    if json.loads(json.dumps(payload))["project_name"] != "OaifMinimum" or payload["measurements"][0]["ecu_address"] != n or len(payload["raw_blocks"]) != 1:
        fail("native", "the model no longer survives a JSON round trip with the observation at the measurement address")
    if payload["measurements"][0]["symbol_link"] != ("OaifSymbol", 2):
        fail("native", f"the exported symbol link is {payload['measurements'][0]['symbol_link']!r}; the reviewed mapping keeps the stored pair as a tuple and only the JSON encoding turns it into a list")
    if json.loads(json.dumps(payload))["measurements"][0]["symbol_link"] != ["OaifSymbol", 2]:
        fail("native", f"the re-encoded symbol link is {json.loads(json.dumps(payload))['measurements'][0]['symbol_link']!r} rather than a two-element list")
    if am.to_int("0x12345678") != 305419896 or am.to_int(counted) != 305419896 or am.to_int("0XABC") != 2748 or am.to_int("+7") != 7 or am.to_int("1_0") != 10:
        fail("native", f"the integer reader now treats {(am.to_int('0x12345678'), am.to_int(counted), am.to_int('0XABC'), am.to_int('+7'), am.to_int('1_0'))} rather than three hundred and five million four hundred nineteen thousand eight hundred and ninety-six twice, 2748, seven and ten; hexadecimal, upper-case prefix, signed and underscore forms are all accepted")
    if am.to_int(hx) != n:
        fail("native", f"the observation read back from its own hexadecimal spelling is {am.to_int(hx)} rather than {n}")
    if (am.to_int("1.5"), am.to_int("abc"), am.to_int("")) != (None, None, None):
        fail("native", f"the integer reader reports {(am.to_int('1.5'), am.to_int('abc'), am.to_int(''))} rather than nothing for a fractional, a lettered and an empty token")
    if am.to_float("2.5") != 2.5 or am.to_float("0x10") is not None or am.to_float("inf") != float("inf") or am.to_float("x") is not None:
        fail("native", f"the decimal reader now treats a hexadecimal token as {am.to_float('0x10')!r} and an infinity as {am.to_float('inf')!r}; the reviewed reader never reads a hexadecimal as a decimal")
    if am.strip_block_comments("a /* b\nc */ d") != "a  d" or am.strip_block_comments("a /* b") != "a /* b":
        fail("native", f"the comment stripper reports {am.strip_block_comments('a /* b')!r} for an unterminated comment and {am.strip_block_comments('a /* b c */ d')!r} for a terminated one; the reviewed rule spans lines, removes the comment and leaves both surrounding spaces")
    if am.tokenize_line('NAME "Long Description" VALUE') != ["NAME", "Long Description", "VALUE"]:
        fail("native", f"the tokenizer returns {am.tokenize_line('NAME ' + chr(34) + 'Long Description' + chr(34) + ' VALUE')!r} rather than grouping a quoted long name into one token")
    if am.unquote('"x"') != "x" or am.unquote("'x'") != "x" or am.unquote("x") != "x" or am.unquote('"') != '"':
        fail("native", f"the quote remover reports {(am.unquote(chr(34) + 'x' + chr(34)), am.unquote(chr(39) + 'x' + chr(39)), am.unquote(chr(34)))} rather than the reviewed behaviour of leaving a lone quote in place")
    unbalanced = "accepted"
    try:
        unbalanced = f"accepted as {am.tokenize_line('NAME \"unclosed')!r}"
    except ValueError as err:
        unbalanced = str(err)
    if unbalanced != "No closing quotation":
        fail("native", f"a line with an unterminated quote now reports {unbalanced!r}; the reviewed tokenizer raises the standard library's own message")
    builder = am.BlockBuilder()
    for line in ("/begin ALPHA", "text", "/end BETA", "/end", "loose"):
        builder.feed_line(line)
    closed = builder.get_root()
    if [c.name for c in closed.children] != ["ALPHA"] or closed.lines != ["loose"]:
        fail("native", f"the builder that was fed a closing directive naming a different block yields {[(c.name, c.lines) for c in closed.children]} with loose lines {closed.lines!r}; the reviewed builder closes whatever block is open without checking its name")
    nested = am.BlockBuilder()
    for line in ("/begin NESTED", "/begin INNER", "deep", "/end INNER", "shallow", "/end NESTED"):
        nested.feed_line(line)
    if nested.get_root().children[0].lines != ["shallow"] or nested.get_root().children[0].children[0].lines != ["deep"]:
        fail("native", f"the nested builder reports {[c.lines for c in nested.get_root().children]} with children {[c.lines for c in nested.get_root().children[0].children]}; the reviewed parent keeps only its own lines even though the field is documented as including children")
    upper = am.BlockBuilder()
    for line in ("/BEGIN GAMMA", "content", "/END GAMMA"):
        upper.feed_line(line)
    if [c.name for c in upper.get_root().children] != ["GAMMA"]:
        fail("native", f"uppercase directives yield {[c.name for c in upper.get_root().children]}; the reviewed directives are matched case-insensitively while the block name is kept as written")
    at_root = am.BlockBuilder()
    at_root.feed_line("/end")
    at_root.feed_line("/begin")
    if len(at_root.stack) != 1 or at_root.get_root().lines != ["/begin"]:
        fail("native", f"a closing directive at the root leaves a stack of {len(at_root.stack)} and loose lines {at_root.get_root().lines!r}; the reviewed builder never empties the root and records a bare opening directive as content")
    empty = parser.parse_text("")
    if (empty.project_name, empty.module_name, empty.protocol_layer, empty.daq, empty.xcp_on_can, empty.memory_segments, len(empty.raw_blocks)) != (None, None, None, None, None, [], 1):
        fail("native", f"an empty description parses to {(empty.project_name, empty.module_name, empty.protocol_layer, empty.daq, empty.xcp_on_can, empty.memory_segments, len(empty.raw_blocks))}; the reviewed model reports nothing but still keeps a root block")
    inline = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin MEASUREMENT X \"long name\" UBYTE CM 0 1\nECU_ADDRESS 0x10\n/end MEASUREMENT\n/end MODULE\n/end PROJECT")
    if (inline.measurements[0].description, inline.measurements[0].datatype, inline.measurements[0].compu_method, inline.measurements[0].ecu_address) != ("ECU_ADDRESS 0x10", "", "", None):
        fail("native", f"a measurement written with its attributes on the opening line reads {(inline.measurements[0].description, inline.measurements[0].datatype, inline.measurements[0].compu_method, inline.measurements[0].ecu_address)}; the reviewed element readers take their fields from the lines after the opening directive, so attributes written on that line shift every field")
    tagged = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin IF_DATA XCP\n/begin PROTOCOL_LAYER\n1 2 3\n/end PROTOCOL_LAYER\n/end IF_DATA\n/end MODULE\n/end PROJECT")
    if tagged.protocol_layer is not None:
        fail("native", "an interface-data block tagged with the ASAM keyword XCP reports a protocol layer; the reviewed parser reads only the tag spelled XCPplus, so the standard keyword is not recognised at all")
    lower = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin IF_DATA xcpplus\n/begin PROTOCOL_LAYER\n1 2 3\n/end PROTOCOL_LAYER\n/end IF_DATA\n/end MODULE\n/end PROJECT")
    if lower.protocol_layer is not None:
        fail("native", "an interface-data tag in lower case is read; the reviewed tag comparison is exact while block names are matched case-insensitively")
    stray = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/end NOTHING\n/begin MEASUREMENT X\n\"d\"\nUBYTE\ncm\n0 1\n/end MEASUREMENT\n/end MODULE\n/end PROJECT")
    if len(stray.measurements) != 0 or stray.module_name != "M":
        fail("native", f"a closing directive naming nothing leaves {len(stray.measurements)} measurements with module {stray.module_name!r}; the reviewed builder let that stray directive close the module and detached the following element from it")
    misplaced = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin MEMORY_SEGMENT S \"d\"\nCODE FLASH\nINTERN 0x1 0x2\n/end MEMORY_SEGMENT\n/end MODULE\n/end PROJECT")
    if len(misplaced.memory_segments) != 0:
        fail("native", f"a segment written outside the module parameters is read {len(misplaced.memory_segments)} times; the reviewed parser looks only inside the module-parameters block")
    apostrophe = "\n".join(["/begin PROJECT P \"\"", "/begin MODULE M \"\"", "/begin MEASUREMENT X",
                            "\"won't end\"", "UBYTE", "cm", "0 1", "/end MEASUREMENT",
                            "/end MODULE", "/end PROJECT"])
    if parser.parse_text(apostrophe).measurements[0].description != "won't end":
        fail("native", f"a quoted long name holding an apostrophe reads back as {parser.parse_text(apostrophe).measurements[0].description!r} rather than the reviewed spelling with its apostrophe kept")
    unterminated = "\n".join(["/begin PROJECT P \"\"", "/begin MODULE M \"\"", "/begin MEASUREMENT X",
                              "\"unterminated name", "UBYTE", "cm", "0 1", "/end MEASUREMENT",
                              "/end MODULE", "/end PROJECT"])
    escaped = "accepted"
    try:
        escaped = f"accepted as {parser.parse_text(unterminated).measurements[0].description!r}"
    except ValueError as err:
        escaped = f"refused as {err}"
    if escaped != "refused as No closing quotation":
        fail("native", f"a long name whose closing quote is missing now reports {escaped!r}; the reviewed tokenizer aborts the whole parse with the standard library's own message")
    upper_text = text.replace(hx, "0x" + format(n, "X"))
    upper = parser.parse_text(upper_text)
    if (upper.measurements[0].ecu_address, upper.characteristics[0].address, upper.memory_segments[0].address) != (n, n, n):
        fail("native", f"the observation written with capital hexadecimal digits reads back as {(upper.measurements[0].ecu_address, upper.characteristics[0].address, upper.memory_segments[0].address)} rather than {n} in each address; the reviewed reader lowercases the hexadecimal prefix before converting")
    if "0X" in upper.to_a2l() or ("0x" + format(n, "x")) not in upper.to_a2l():
        fail("native", "the writer no longer normalises an address to the lower-case hexadecimal spelling Python prints, so a round trip changes how the observation is written")
    missing = "accepted"
    try:
        missing = f"accepted as {parser.parse_file('/nonexistent/oaif.a2l')}"
    except FileNotFoundError as err:
        missing = str(err)
    if not missing.startswith("[Errno 2] No such file or directory"):
        fail("native", f"a missing description file now reports {missing!r} rather than the operating system's own message")


def a2l_description_u32(contract,p,value):
    """Parse, write and re-parse one A2L description carrying the observation in its addresses."""
    return _exchange_slice(contract,p,value,"a2l_description_u32")


# The AIS-140 slice carries one observation through the pinned parser's sentence framing, header
# tables, positional dissection and checksum helper. Nothing outside this process is involved: no
# device, SIM, server, short message, uplink or file is touched. A passing slice is therefore
# evidence about the parser's framing rules as pinned here, and is not evidence about any
# telematics unit, network path or regulatory conformance.

_AIS140="1.0.0"

def _ais140_pinned():
    """Refuse any ais140-parser other than the pinned AIS-140 sentence parser."""
    import importlib.metadata as metadata
    found=metadata.version("ais140-parser")
    if found!=_AIS140:
        fail("native",f"ais140-parser {_AIS140} is the pinned AIS-140 sentence parser, found {found}")

# The reviewed thirty-five field tracking sentence. Position 33 is the cell-identity field,
# which carries the observation as decimal text; the pinned model checks no width and no range.
_AIS140_FIELDS=("$PKT","VID1234","FW1.2.3","OA","1","N","123456789012345","KA01AB1234","100","22","0",
                "06042025","143015","12.971598","N","77.594566","E","48.5","270.0","10","920.0","1.8",
                "0.9","Airtel","1","1","12.6","0","0","000123","404","45","5678","OBS","25")
_AIS140_LABELS=("Header","vendor_id","firmware_version","Packet type","gps_fix","vehicle_mode","imei",
                "vehicle_registration_number","alert_id","gps_signal_strength","packet_status","date",
                "time","latitude","lat_direction","longitude","long_direction","speed","heading",
                "satellites","altitude","pdop","hdop","network_operator","ignition","main_power_status",
                "battery_voltage","emergency_status","tamper_alert","frame_number","mcc","mnc","lac",
                "cell_id","signal_strength")
_AIS140_HEALTH=("$PKT","VID","FW","HL","123456789012345","KA01AB1234","06042025","143015","12.5","12.6",
                "30.2","1","1","90")
_AIS140_LOGGING=("$PKT","VID","FW","LG","123456789012345","KA01AB1234","06042025143015")
_AIS140_LOGGING_LABELS=("Header","vendor_id","firmware_version","imei","vehicle_registration_number",
                        "log_timestamp","log_data")
# The first example sentence of the parser's own shipped test module, measured verbatim.
_AIS140_EXAMPLE=("$Header,VendorId,VC4.40,OA,12,L,123456789012345,MH01AB1234,1,06042025,120100,28.6139,N,"
                 "77.2090,E,45.0,303,12,194.0,0.00,1.38,airtel,0,0,0.0,3.7,0,C,24,404,10,93e,96d640b,186,"
                 "ffff,137,174,ffff,84,0,0,0,0,0,0,000000,1111,002958,0.0,0.0,0.0,0,(domain.com:12345,115,1)")
_AIS140_LENGTHS={0:175,1:175,305419896:183,4294967295:184}
_AIS140_CHECKSUMS={0:"7C",1:"7D",305419896:"71",4294967295:"41"}

def _ais140_sentence(n):
    """The reviewed tracking sentence with the observation as the cell-identity field."""
    return ",".join(_AIS140_FIELDS[:33]+(str(n),)+_AIS140_FIELDS[34:])

def _ais140_exchange(n):
    """Carry one observation through the pinned AIS-140 parser, its header tables, positional dissection and checksum helper."""
    _ais140_pinned()
    from ais140 import parser as m
    from ais140 import kpi as km
    import functools, math, operator, warnings
    parser=m.AIS140Parser(); twin=m.AIS140Parser()
    if len(parser.tracking_headers)!=35 or tuple(parser.tracking_headers)!=_AIS140_LABELS:
        fail("native",f"the pinned tracking table now holds {len(parser.tracking_headers)} labels beginning {list(parser.tracking_headers)[:4]} rather than the reviewed thirty-five in order")
    if len(parser.health_headers)!=14:
        fail("native",f"the pinned health table now holds {len(parser.health_headers)} labels rather than fourteen")
    if tuple(parser.logging_headers)!=_AIS140_LOGGING_LABELS:
        fail("native",f"the pinned logging table now reports {list(parser.logging_headers)} rather than the reviewed seven labels")
    if parser.tracking_headers is twin.tracking_headers:
        fail("native","two freshly built parsers now share one tracking list, so the reviewed widening would leak between observations")
    if not issubclass(m.AIS140ParserError,Exception):
        fail("native",f"the pinned error type now derives from {m.AIS140ParserError.__bases__} rather than Exception, which changes what the batch call catches")
    body=_ais140_sentence(n)
    if len(body)!=174+len(str(n)):
        fail("native",f"the tracking sentence carrying the observation is {len(body)} characters rather than {174+len(str(n))}")
    if n in _AIS140_LENGTHS and len(body)!=_AIS140_LENGTHS[n]:
        fail("native",f"the sentence for this observation is {len(body)} characters rather than the measured {_AIS140_LENGTHS[n]}")
    if len(body.encode("ascii"))!=len(body):
        fail("native","the reviewed sentence is no longer pure ASCII, so its character count and its octet count diverge")
    xor="%02X"%functools.reduce(operator.xor,(ord(c) for c in body),0)
    cs=parser.calculate_checksum(body)
    if cs!=xor:
        fail("native",f"the checksum helper reports {cs} rather than the exclusive-or of the sentence character codes, {xor}")
    if n in _AIS140_CHECKSUMS and cs!=_AIS140_CHECKSUMS[n]:
        fail("native",f"the checksum helper reports {cs} for this sentence rather than the measured {_AIS140_CHECKSUMS[n]}")
    if len(cs)!=2 or cs!=cs.upper():
        fail("native",f"the checksum helper now renders {cs} outside the reviewed two uppercase hexadecimal characters")
    if (parser.calculate_checksum(""),parser.calculate_checksum("A"),parser.calculate_checksum("AB"))!=("00","41","03"):
        fail("native",f"the helper now reports {(parser.calculate_checksum(''),parser.calculate_checksum('A'),parser.calculate_checksum('AB'))} for no character, one character and the two characters AB rather than the reviewed 00, 41 and 03")
    if "%02X"%(sum(ord(c) for c in "AB")%256)!="83" or parser.calculate_checksum("AB")=="83":
        fail("native","the helper no longer differs from a running adder on the two characters AB, so the reviewed exclusive-or semantics changed")
    seen=[]
    for code,packet,reviewed in (("OA",body,"tracking"),
                                ("NR",",".join(_AIS140_FIELDS[:3]+("NR",)+_AIS140_FIELDS[4:]),"tracking"),
                                ("HL",",".join(_AIS140_HEALTH),"health"),
                                ("LG",",".join(_AIS140_LOGGING),"logging")):
        _,kind=parser.parse_packet(packet)
        seen.append(kind)
        if kind!=reviewed:
            fail("native",f"a packet whose fourth field is {code} now dissects as {kind} rather than the reviewed {reviewed}")
    if seen!=["tracking","tracking","health","logging"]:
        fail("native",f"the four reviewed packet types now categorise as {seen}")
    observation,_=parser.parse_packet(body)
    if observation["cell_id"]!=str(n) or int(observation["cell_id"])!=n:
        fail("native",f"the cell-identity field no longer yields the observation; it reports {observation['cell_id']!r}")
    if len(observation)!=35 or list(observation)!=list(_AIS140_LABELS):
        fail("native",f"the dissected tracking packet now labels {len(observation)} fields beginning {list(observation)[:4]} rather than the reviewed thirty-five in table order")
    if {type(v).__name__ for v in observation.values()}!={"str"}:
        fail("native",f"the pinned parser now coerces at least one field out of text: {sorted({type(v).__name__ for v in observation.values()})}")
    if observation["Packet type"]!="OA" or observation["imei"]!="123456789012345":
        fail("native",f"the reviewed labels no longer land on the packet-type and device-identity fields: {observation['Packet type']!r} and {observation['imei']!r}")
    if observation["date"]!="06042025" or observation["speed"]!="48.5" or observation["mcc"]!="404":
        fail("native","the reviewed date, speed and mobile-country labels no longer hold the fields the sentence places under them")
    if parser.parse_packet(_ais140_sentence(10**20))[0]["cell_id"]!=str(10**20):
        fail("native","the parser no longer carries a cell identity wider than any numeric field verbatim")
    if parser.parse_packet(_ais140_sentence(-5))[0]["cell_id"]!="-5":
        fail("native",f"a negative cell identity now dissects as {parser.parse_packet(_ais140_sentence(-5))[0]['cell_id']!r} rather than being carried verbatim")
    starred=parser.parse_packet(body+"*00")[0]
    wrong=parser.parse_packet(body+"*FF")[0]
    unsigned=parser.parse_packet(body)[0]
    if starred!=wrong or starred!=unsigned:
        fail("native","the pinned parser now discriminates on the trailing checksum, which the measured release never reads")
    if list(starred.values())[-1]!="25" or cs in starred.values():
        fail("native",f"the dissected fields now end with {list(starred.values())[-1]!r} rather than the reviewed signal strength, so the checksum split changed")
    clipped=body.replace("12.6","1*2.6",1)
    if len(clipped.split("*")[0].split(","))!=27:
        fail("native",f"an asterisk inside a field now leaves {len(clipped.split('*')[0].split(','))} fields rather than the reviewed twenty-seven")
    clipped_outcome=None
    try:
        clipped_outcome=f"accepted as {len(parser.parse_packet(clipped+'*68')[0])} fields"
    except m.AIS140ParserError as err:
        clipped_outcome=str(err)
    if clipped_outcome!="Invalid tracking packet format":
        fail("native",f"a sentence truncated by an asterisk inside a field now reports {clipped_outcome!r} rather than the reviewed refusal")
    health,health_kind=parser.parse_packet(",".join(_AIS140_HEALTH))
    if health_kind!="health" or len(health)!=14 or health["imei"]!="HL":
        fail("native",f"the fourteen-field health packet now dissects as {health_kind} with {len(health)} labels and the device identity {health['imei']!r}; the measured table has no packet-type column, so the fourth field lands on the device identity")
    if health["vehicle_registration_number"]!="123456789012345" or health["date"]!="KA01AB1234":
        fail("native",f"the reviewed health labels no longer sit one position behind the sentence fields: {health['vehicle_registration_number']!r} and {health['date']!r}")
    logged,logging_kind=parser.parse_packet(",".join(_AIS140_LOGGING))
    if logging_kind!="logging" or len(logged)!=7 or logged["imei"]!="LG":
        fail("native",f"the seven-field logging packet now dissects as {logging_kind} with {len(logged)} labels and the device identity {logged['imei']!r}")
    if logged["log_data"]!="06042025143015" or logged["log_timestamp"]!="KA01AB1234":
        fail("native",f"the logging payload labels now hold {logged['log_data']!r} and {logged['log_timestamp']!r} rather than the reviewed timestamp text and registration number")
    health_short=None
    try:
        health_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_HEALTH[:13]))[0])} fields"
    except m.AIS140ParserError as err:
        health_short=str(err)
    if health_short!="Invalid health packet format":
        fail("native",f"a thirteen-field health packet now reports {health_short!r} rather than the reviewed refusal")
    logging_short=None
    try:
        logging_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_LOGGING[:6]))[0])} fields"
    except m.AIS140ParserError as err:
        logging_short=str(err)
    if logging_short!="Invalid logging packet format":
        fail("native",f"a six-field logging packet now reports {logging_short!r} rather than the reviewed refusal")
    tracking_short=None
    try:
        tracking_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_FIELDS[:34]))[0])} fields"
    except m.AIS140ParserError as err:
        tracking_short=str(err)
    if tracking_short!="Invalid tracking packet format":
        fail("native",f"a thirty-four-field tracking packet now reports {tracking_short!r} rather than the reviewed refusal")
    lowered=None
    try:
        lowered=f"accepted as {parser.parse_packet(body.replace(',OA,',',oa,',1))[1]}"
    except m.AIS140ParserError as err:
        lowered=str(err)
    if lowered!="Unknown packet type: oa":
        fail("native",f"a lower-case packet type now reports {lowered!r} rather than the reviewed case-sensitive refusal")
    unmapped=None
    try:
        unmapped=f"accepted as {parser.parse_packet(body.replace(',OA,',',XX,',1))[1]}"
    except m.AIS140ParserError as err:
        unmapped=str(err)
    if unmapped!="Unknown packet type: XX":
        fail("native",f"an unlisted packet type now reports {unmapped!r} rather than the reviewed refusal naming it")
    blank=None
    try:
        blank=f"accepted as {parser.parse_packet(body.replace(',OA,',',,',1))[1]}"
    except m.AIS140ParserError as err:
        blank=str(err)
    if blank!="Unknown packet type: ":
        fail("native",f"an empty packet type now reports {blank!r} rather than the reviewed refusal with its trailing space")
    unprefixed=None
    try:
        unprefixed=f"accepted as {parser.parse_packet(body[1:])[1]}"
    except m.AIS140ParserError as err:
        unprefixed=str(err)
    if unprefixed!="Invalid AIS-140 message format":
        fail("native",f"a sentence without the leading dollar sign now reports {unprefixed!r} rather than the reviewed refusal")
    nothing=None
    try:
        nothing=f"accepted as {parser.parse_packet('')[1]}"
    except m.AIS140ParserError as err:
        nothing=str(err)
    if nothing!="Invalid AIS-140 message format":
        fail("native",f"an empty message now reports {nothing!r} rather than the reviewed refusal")
    thin=None
    try:
        thin=f"accepted as {parser.parse_packet('$OA')[1]}"
    except Exception as err:
        thin=f"{type(err).__name__}: {err}"
    if thin!="IndexError: list index out of range":
        fail("native",f"a one-field sentence now reports {thin!r}; the measured release reads the fourth field blindly and lets the index error escape its own error type")
    dollar=None
    try:
        dollar=f"accepted as {parser.parse_packet('$')[1]}"
    except Exception as err:
        dollar=f"{type(err).__name__}: {err}"
    if dollar!="IndexError: list index out of range":
        fail("native",f"a bare dollar sign now reports {dollar!r} rather than the reviewed escaping index error")
    typed=None
    try:
        typed=f"accepted as {parser.parse_packet(body.encode('ascii'))[1]}"
    except Exception as err:
        typed=f"{type(err).__name__}: {err}"
    if typed!="TypeError: startswith first arg must be bytes or a tuple of bytes, not str":
        fail("native",f"a byte string message now reports {typed!r} rather than the reviewed type error from the text comparison")
    absent=None
    try:
        absent=f"accepted as {parser.parse_packet(None)[1]}"
    except Exception as err:
        absent=f"{type(err).__name__}: {err}"
    if absent!="AttributeError: 'NoneType' object has no attribute 'startswith'":
        fail("native",f"a missing message now reports {absent!r} rather than the reviewed attribute error")
    widened=m.AIS140Parser()
    wide,_=widened.parse_packet(body+",EXTRA1,EXTRA2")
    if [x for x in wide if x.startswith("unknown")]!=["unknown1","unknown2"]:
        fail("native",f"two surplus fields now label as {[x for x in wide if x.startswith('unknown')]} rather than unknown1 and unknown2")
    if len(widened.tracking_headers)!=37 or len(twin.tracking_headers)!=35:
        fail("native",f"the widened parser now carries {len(widened.tracking_headers)} tracking labels while the untouched instance carries {len(twin.tracking_headers)}")
    narrower=None
    try:
        narrower=f"accepted as {len(widened.parse_packet(body)[0])} fields"
    except m.AIS140ParserError as err:
        narrower=str(err)
    if narrower!="Invalid tracking packet format":
        fail("native",f"the sentence that dissected before the wide packet now reports {narrower!r}; the measured instance keeps the widened table and refuses the ordinary packet afterwards")
    if len(m.AIS140Parser().tracking_headers)!=35:
        fail("native",f"a newly constructed parser now starts from {len(m.AIS140Parser().tracking_headers)} tracking labels rather than the reviewed thirty-five")
    batch=parser.parse_packets([body+"*00","$PKT,VID,FW,XX,1",",".join(_AIS140_HEALTH)+"*00",",".join(_AIS140_LOGGING)+"*00"])
    if len(batch)!=4 or [type(f).__name__ for f in batch]!=["DataFrame","DataFrame","DataFrame","DataFrame"]:
        fail("native",f"the batch call now returns {len(batch)} results of kinds {[type(f).__name__ for f in batch]} rather than four data frames")
    if [tuple(f.shape) for f in batch]!=[(1,35),(1,14),(1,7),(1,1)]:
        fail("native",f"the four reviewed frames now have shapes {[tuple(f.shape) for f in batch]}")
    if list(batch[3].columns)!=["raw_packet"] or batch[3]["raw_packet"].tolist()!=["$PKT,VID,FW,XX,1"]:
        fail("native",f"the unknown bucket now holds {batch[3]['raw_packet'].tolist()} under {list(batch[3].columns)} rather than the refused sentence under raw_packet")
    if batch[0]["cell_id"].tolist()!=["%s"%n]:
        fail("native",f"the frame column under the cell-identity label holds {batch[0]['cell_id'].tolist()} rather than the observation text")
    idle=parser.parse_packets([])
    if [tuple(f.shape) for f in idle]!=[(0,35),(0,14),(0,7),(0,1)]:
        fail("native",f"an empty batch now yields shapes {[tuple(f.shape) for f in idle]} rather than four labelled but empty frames")
    escaped=None
    try:
        escaped=f"accepted as {len(parser.parse_packets(['$OA'])[0])} rows"
    except Exception as err:
        escaped=f"{type(err).__name__}: {err}"
    if escaped!="IndexError: list index out of range":
        fail("native",f"the batch call now reports {escaped!r} for a one-field sentence; the measured release catches only its own error type, so the index error aborts the whole batch")
    held=parser.parse_packets(["nope"])
    if held[3]["raw_packet"].tolist()!=["nope"] or tuple(held[0].shape)!=(0,35):
        fail("native",f"a sentence without the leading dollar sign now batches to {held[3]['raw_packet'].tolist()} and shape {tuple(held[0].shape)}")
    unpacked=None
    try:
        first,second=parser.parse_packets([body+"*00"])
        unpacked=f"accepted as {type(first).__name__}"
    except ValueError as err:
        unpacked=str(err)
    if unpacked!="too many values to unpack (expected 2)":
        fail("native",f"unpacking the batch result into two names now reports {unpacked!r} rather than the measured error that shows the shipped test is out of sync with the four frames")
    example=m.AIS140Parser()
    example_row,example_kind=example.parse_packet(_AIS140_EXAMPLE+"*68")
    if example_kind!="tracking" or len(example_row)!=55:
        fail("native",f"the shipped fifty-five field example now dissects as {example_kind} with {len(example_row)} labels")
    if list(example_row)[-1]!="unknown20" or example_row["cell_id"]!="186" or example_row["date"]!="28.6139":
        fail("native",f"the reviewed example labels now run to {list(example_row)[-1]!r} with cell identity {example_row['cell_id']!r} and date {example_row['date']!r}")
    if len(example.tracking_headers)!=55 or len(m.AIS140Parser().tracking_headers)!=35:
        fail("native",f"the example widened its parser to {len(example.tracking_headers)} labels and a new parser starts at {len(m.AIS140Parser().tracking_headers)}")
    if example.calculate_checksum(_AIS140_EXAMPLE)!="22":
        fail("native",f"the helper now derives {example.calculate_checksum(_AIS140_EXAMPLE)} for the parser's own example sentence rather than the measured 22, which the 68 the example carries already contradicts")
    frames=parser.parse_packets([body+"*"+cs])
    kpi=km.AIS140KPI(frames[0])
    if kpi.total_devices()!=1:
        fail("native",f"the device count for the observation packet is {kpi.total_devices()} rather than one")
    if float(kpi.average_speed())!=48.5:
        fail("native",f"the average speed over the reviewed sentence is {float(kpi.average_speed())} rather than 48.5")
    if kpi.overspeeding_devices(speed_limit=60)!=0 or kpi.overspeeding_devices(speed_limit=10)!=1:
        fail("native",f"the over-speed count now reports {kpi.overspeeding_devices(speed_limit=60)} at a limit of 60 and {kpi.overspeeding_devices(speed_limit=10)} at a limit of 10 rather than zero and one")
    boundary=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:17]+("60.0",)+_AIS140_FIELDS[18:])+"*00"])[0])
    if boundary.overspeeding_devices(speed_limit=60)!=0 or boundary.overspeeding_devices(speed_limit=59)!=1:
        fail("native",f"a sentence whose speed equals the limit now counts {boundary.overspeeding_devices(speed_limit=60)} at that limit and {boundary.overspeeding_devices(speed_limit=59)} one below, so the comparison is no longer strict")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        online=kpi.online_devices(threshold_minutes=5)
    offline=kpi.offline_devices(threshold_minutes=5)
    if (online,offline)!=(0,1):
        fail("native",f"the reviewed device counts now report {online} online and {offline} offline against a five minute threshold rather than zero and one")
    if [w.category.__name__ for w in caught]!=["DeprecationWarning"]:
        fail("native",f"the online-device count now raises {[w.category.__name__ for w in caught]} rather than the single deprecation warning the measured release emits from its naive universal-time call")
    places=kpi.current_locations()
    if tuple(places.shape)!=(1,3) or list(places.columns)!=["imei","latitude","longitude"]:
        fail("native",f"the location frame now has shape {tuple(places.shape)} and columns {list(places.columns)} rather than one row under the device identity, latitude and longitude")
    if places["latitude"].tolist()!=["12.971598"] or places["longitude"].tolist()!=["77.594566"]:
        fail("native",f"the reviewed latitude and longitude no longer reach the location frame: {places['latitude'].tolist()} and {places['longitude'].tolist()}")
    if str(kpi.tracking_df["timestamp"].dtype)!="datetime64[us]":
        fail("native",f"the derived timestamp column now has dtype {kpi.tracking_df['timestamp'].dtype} rather than the measured microsecond datetime")
    if str(kpi.tracking_df["timestamp"].iloc[0])!="2025-04-06 14:30:15":
        fail("native",f"the reviewed date and time fields now combine to {str(kpi.tracking_df['timestamp'].iloc[0])!r} rather than the measured instant, so the day-first reading changed")
    if len(kpi.tracking_df.columns)!=36:
        fail("native",f"the device-figures frame now carries {len(kpi.tracking_df.columns)} columns rather than the reviewed thirty-five labels plus the derived timestamp")
    if str(kpi.tracking_df["speed"].dtype)!="float64" or str(kpi.tracking_df["imei"].dtype)!="str":
        fail("native",f"the coerced columns now report {kpi.tracking_df['speed'].dtype} and {kpi.tracking_df['imei'].dtype} rather than the measured float64 and string dtypes")
    if sorted(kpi.get_all_kpis())!=["Average Speed","Current Locations","Health Status Summary","Logging Events Summary",
                                    "Offline Devices","Online Devices","Over-speeding Devices","Total Devices"]:
        fail("native",f"the figures summary now reports the keys {sorted(kpi.get_all_kpis())}")
    if kpi.get_health_status_summary()!="No health data available" or kpi.get_logging_events_summary()!="No logging data available":
        fail("native",f"the empty-frame summaries now return {kpi.get_health_status_summary()!r} and {kpi.get_logging_events_summary()!r} rather than the reviewed sentences")
    figures=km.AIS140KPI(frames[0],parser.parse_packets([",".join(_AIS140_HEALTH)+"*00"])[1],
                          parser.parse_packets([",".join(_AIS140_LOGGING)+"*00"])[2])
    health_summary=None
    try:
        health_summary=f"accepted as {figures.get_health_status_summary()}"
    except KeyError as err:
        health_summary=f"KeyError: {err}"
    if health_summary!="KeyError: 'engine_status'":
        fail("native",f"a populated health frame now reports {health_summary!r} rather than the measured missing column that the reviewed header table never produces")
    logging_summary=None
    try:
        logging_summary=f"accepted as {figures.get_logging_events_summary()}"
    except KeyError as err:
        logging_summary=f"KeyError: {err}"
    if logging_summary!="KeyError: 'event'":
        fail("native",f"a populated logging frame now reports {logging_summary!r} rather than the measured missing event column")
    coerced=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:17]+("fast",)+_AIS140_FIELDS[18:])+"*00"])[0])
    if not math.isnan(float(coerced.average_speed())):
        fail("native",f"a non-numeric speed now averages to {float(coerced.average_speed())} rather than the measured not-a-number")
    if coerced.overspeeding_devices(speed_limit=10)!=0:
        fail("native",f"a non-numeric speed now counts {coerced.overspeeding_devices(speed_limit=10)} devices over a limit of 10")
    stale=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:11]+("32042025",)+_AIS140_FIELDS[12:])+"*00"])[0])
    if int(stale.tracking_df["timestamp"].isna().sum())!=1:
        fail("native",f"an impossible day of the month now yields {int(stale.tracking_df['timestamp'].isna().sum())} missing timestamps rather than the measured one")
    if stale.total_devices()!=1 or stale.online_devices(threshold_minutes=5)!=0:
        fail("native",f"a packet with a missing timestamp now counts {stale.total_devices()} devices and {stale.online_devices(threshold_minutes=5)} online rather than one and zero")
    pair=parser.parse_packets([body+"*00",",".join(_AIS140_FIELDS[:6]+("999999999999999",)+_AIS140_FIELDS[7:])+"*00"])[0]
    if tuple(pair.shape)!=(2,35) or km.AIS140KPI(pair).total_devices()!=2:
        fail("native",f"two sentences from two device identities now yield shape {tuple(pair.shape)} and the count {km.AIS140KPI(pair).total_devices()}")
    repeat=parser.parse_packets([body+"*00",body.replace(",100,",",101,",1)+"*00"])[0]
    if tuple(repeat.shape)!=(2,35) or km.AIS140KPI(repeat).total_devices()!=1:
        fail("native",f"two sentences from one device identity now yield shape {tuple(repeat.shape)} and the count {km.AIS140KPI(repeat).total_devices()}")

def ais140_packet_u32(contract,p,value):
    """Encode and dissect one observation as the cell identity of an AIS-140 tracking sentence through the pinned parser."""
    return _exchange_slice(contract,p,value,"ais140_packet_u32")


# The TSN slice adds no pin block of its own. It reuses the _SCAPY constant and the
# _scapy_pinned() guard already shared by the SOME/IP, EtherCAT, PTPv2, EtherNet/IP, PROFINET and
# Bluetooth LE slices, and requirements-verification.txt carries the matching scapy pin. One guard
# for every scapy-backed slice keeps a single version authority instead of letting each slice
# restate, and drift, the same bound. The cost is that the guard's own refusal sentence names only
# SOME/IP and EtherCAT, so a scapy version drift found here is reported in those words.

def _tsn_8021q_frame_exchange(n):
    """Carry one observation through the pinned IEEE 802.1Q priority-tagged frame model, its 802.1ad and 802.1ah tag variants and the IEEE 802.1AB LLDP bridge TLVs."""
    _scapy_pinned()
    from scapy.config import conf
    from scapy.layers.l2 import Ether,Dot1Q,Dot1AD,Dot1AH
    from scapy.contrib import lldp
    from scapy.contrib.lldp import LLDPDU,LLDPDUChassisID,LLDPDUPortID,LLDPDUTimeToLive,LLDPDUSystemName,LLDPDUEndOfLLDPDU
    NEAREST="01:80:c2:00:00:0e";CUSTOMER="01:80:c2:00:00:00";NON_TPMR="01:80:c2:00:00:03";SRC="aa:bb:cc:dd:ee:ff"
    tag=n&0xFFFF;prio=(n>>13)&7;dei=(n>>12)&1;vid=n&0xFFF
    isid=n&0xFFFFFF;bprio=(n>>27)&7;bdei=(n>>26)&1;bnca=(n>>25)&1;ttl=n&0xFFFF
    if (conf.ethertypes[0x8100],conf.ethertypes[0x88A8],conf.ethertypes[0x88E7],conf.ethertypes[0x88CC])!=("n_802_1Q","802_1AD","802_1AH","LLDP"):
        fail("native","the pinned ethertype table no longer names the three 802.1 tag ethertypes and the LLDP ethertype as measured, so the frames below are not the reviewed frames")
    if [getattr(f,"sz",None) for f in Dot1Q.fields_desc[:3]]!=[0.375,0.125,1.5]:
        fail("native",f"the priority-code-point, drop-preferred and identifier fields now report {[getattr(f,'sz',None) for f in Dot1Q.fields_desc[:3]]} octet widths rather than three, one and twelve bits")
    if len(bytes(Dot1Q()))!=4 or int(Dot1Q().type)!=0:
        fail("native",f"a bare tag is {len(bytes(Dot1Q()))} octets with its own ethertype field reading {int(Dot1Q().type):#06x}; the measured tag is four octets whose type field stays zero until Ethernet supplies it")
    if (Dot1Q().prio,Dot1Q().dei,Dot1Q().vlan)!=(0,0,1):
        fail("native",f"the tag defaults now report {(Dot1Q().prio,Dot1Q().dei,Dot1Q().vlan)} rather than priority zero, drop-preferred zero and identifier one")
    frame=Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=prio,dei=dei,vlan=vid)
    blob=bytes(frame)
    if len(blob)!=18:
        fail("native",f"the priority-tagged frame is {len(blob)} octets rather than the eighteen octets the reviewed tag adds to an fourteen-octet Ethernet header")
    if blob[12:14]!=b"\x81\x00":
        fail("native",f"the tagged frame carries ethertype {blob[12:14].hex()} rather than the 802.1Q tag ethertype 8100")
    if blob[14:16]!=tag.to_bytes(2,"big"):
        fail("native",f"the tag control information encodes to {blob[14:16].hex()} rather than the observation reduced to sixteen big-endian bits")
    if int(frame.type)!=0x8100:
        fail("native",f"the Ethernet header under the tag reports {int(frame.type):#06x}; the measured binding sets it to the 802.1Q ethertype")
    cut=Ether(blob)
    if (cut[Dot1Q].prio,cut[Dot1Q].dei,cut[Dot1Q].vlan)!=(prio,dei,vid):
        fail("native",f"the dissected tag reports {(cut[Dot1Q].prio,cut[Dot1Q].dei,cut[Dot1Q].vlan)} rather than the reviewed split of the observation into three, one and twelve bits")
    if bytes(cut)!=blob:
        fail("native","the dissected priority-tagged frame does not re-serialise byte-for-byte")
    if (cut.dst,cut.src)!=(NEAREST,SRC):
        fail("native","the IEEE 802.1 bridge-group destination address does not survive dissection")
    for label,kw,shown in (("the reserved identifier zero",{"vlan":0},b"\x00\x00"),
                           ("the highest identifier",{"vlan":4095},b"\x0f\xff"),
                           ("one past the identifier field",{"vlan":4096},b"\x00\x00"),
                           ("twice past the identifier field",{"vlan":8192},b"\x00\x00")):
        wide=bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(**kw))
        if wide[14:16]!=shown:
            fail("native",f"{label} encodes to {wide[14:16].hex()} rather than {shown.hex()}; the measured twelve-bit field masks silently and offers no reservation check")
    if bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=8))[14:16]!=b"\x00\x01":
        fail("native",f"priority eight encodes to {bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=8))[14:16].hex()}; the measured three-bit field masks it to the lowest class rather than refusing it")
    if bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=-1))[14:16]!=b"\xe0\x01":
        fail("native",f"a negative priority encodes to {bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=-1))[14:16].hex()}; the measured three-bit field masks minus one to the highest class seven")
    if int(Ether(bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(dei=2)))[Dot1Q].dei)!=0:
        fail("native","the one-bit drop-preferred field no longer masks a value of two down to zero; the reviewed tagging offers no range refusal")
    service=Ether(dst=NEAREST,src=SRC)/Dot1AD(prio=prio,vlan=vid)
    sbin=bytes(service)
    if sbin[12:14]!=b"\x88\xa8" or len(sbin)!=18:
        fail("native",f"the service tag carries ethertype {sbin[12:14].hex()} in {len(sbin)} octets rather than 88a8 in eighteen")
    qin=Ether(dst=NEAREST,src=SRC)/Dot1AD(prio=1,vlan=7)/Dot1Q(prio=6,vlan=9)
    qbin=bytes(qin)
    if (len(qbin),qbin[12:20].hex())!=(22,"88a820078100c009"):
        fail("native",f"the stacked provider and customer tags encode to {qbin.hex()} in {len(qbin)} octets rather than the reviewed twenty-two octets opening 88a8 2007 8100 c009")
    if (qin[Dot1AD].type,qin[Dot1Q].type)!=(0x8100,0):
        fail("native",f"the stacked tags report inner ethertypes {(hex(qin[Dot1AD].type),hex(qin[Dot1Q].type))}; the measured binding points the service tag at the customer tag and leaves the innermost type zero")
    dq=Ether(qbin)
    if (dq[Dot1AD].vlan,dq[Dot1Q].vlan,dq[Dot1AD].prio,dq[Dot1Q].prio)!=(7,9,1,6) or bytes(dq)!=qbin:
        fail("native","the stacked tags do not dissect back to the reviewed identifiers and priorities")
    back=Ether(dst=NEAREST,src=SRC)/Dot1AH(prio=bprio,dei=bdei,nca=bnca,isid=isid)
    bbin=bytes(back)
    if bbin[12:14]!=b"\x88\xe7" or len(bbin)!=18:
        fail("native",f"the backbone tag carries ethertype {bbin[12:14].hex()} in {len(bbin)} octets rather than 88e7 in eighteen")
    if bbin[14:18]!=bytes([((bprio<<5)|(bdei<<4)|(bnca<<3))])+isid.to_bytes(3,"big"):
        fail("native",f"the backbone tag control information encodes to {bbin[14:18].hex()} rather than the reviewed priority, drop-preferred and not-capable bits followed by the twenty-four-bit service identifier")
    da=Ether(bbin)
    if (da[Dot1AH].prio,da[Dot1AH].dei,da[Dot1AH].nca,da[Dot1AH].isid)!=(bprio,bdei,bnca,isid) or bytes(da)!=bbin:
        fail("native","the dissected backbone tag does not report the reviewed bit split of the observation")
    if bytes(Dot1AH(isid=0x1000000))!=bytes(4):
        fail("native",f"a service identifier one bit too wide encodes to {bytes(Dot1AH(isid=0x1000000)).hex()}; the measured twenty-four-bit field masks it to zero rather than refusing it")
    if int(Ether(bytes(Ether(dst=NEAREST,src=SRC)/Dot1AH(nca=2)))[Dot1AH].nca)!=0:
        fail("native","the one-bit not-capable-of-being-forwarded field no longer masks a value of two to zero")
    if (lldp.LLDP_ETHER_TYPE,lldp.LLDP_NEAREST_BRIDGE_MAC,lldp.LLDP_NEAREST_CUSTOMER_BRIDGE_MAC,lldp.LLDP_NEAREST_NON_TPMR_BRIDGE_MAC)!=(0x88CC,NEAREST,CUSTOMER,NON_TPMR):
        fail("native",f"the pinned model no longer publishes the reviewed bridge-group addresses and LLDP ethertype, reporting {hex(lldp.LLDP_ETHER_TYPE)} with {lldp.LLDP_NEAREST_BRIDGE_MAC}, {lldp.LLDP_NEAREST_CUSTOMER_BRIDGE_MAC} and {lldp.LLDP_NEAREST_NON_TPMR_BRIDGE_MAC}")
    if len(LLDPDU.TYPES)!=10 or sorted(LLDPDU.TYPES)!=[0,1,2,3,4,5,6,7,8,127]:
        fail("native",f"the TLV type table now offers {sorted(LLDPDU.TYPES)} rather than the reviewed ten type numbers")
    if [LLDPDU.TYPES[k] for k in (0,1,2,3,5,127)]!=["end of LLDPDU","chassis id","port id",
                                                     "time to live","system name","organisation specific TLV"]:
        fail("native",f"the TLV type table now names the reviewed identifiers {[LLDPDU.TYPES[k] for k in (0,1,2,3,5,127)]}")
    if conf.contribs["LLDP"].strict_mode() is not True:
        fail("native","the pinned LLDP configuration no longer defaults to strict mode, so the reviewed refusals below would not fire")
    def _du(dst,ttl_value):
        pkt=Ether(dst=dst,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")
        pkt=pkt/LLDPDUPortID(subtype=6,id="eth0")
        pkt=pkt/LLDPDUTimeToLive(ttl=ttl_value)
        pkt=pkt/LLDPDUSystemName(system_name="tsn-bridge")
        return pkt/LLDPDUEndOfLLDPDU()
    pdu=_du(NEAREST,ttl)
    pbin=bytes(pdu)
    if len(pbin)!=60:
        fail("native",f"the discovery frame is {len(pbin)} octets rather than the sixty octets the pinned model pads it to")
    if pbin[14:16]!=b"\x02\x07" or pbin[23:26]!=b"\x04\x05\x06":
        fail("native",f"the chassis and port TLV headers encode to {pbin[14:16].hex()} and {pbin[23:26].hex()} rather than the reviewed type-one length-seven opening and type-two length-five port with subtype six")
    if pbin[30:34]!=b"\x06\x02"+ttl.to_bytes(2,"big"):
        fail("native",f"the time-to-live TLV encodes to {pbin[30:34].hex()} rather than type three, length two and the observation as sixteen big-endian bits")
    if pbin[34:36]!=b"\x0a\x0a" or pbin[46:48]!=b"\x00\x00":
        fail("native",f"the system-name and terminal TLV headers read {pbin[34:36].hex()} and {pbin[46:48].hex()} rather than type five with a ten-octet length and the two zero octets")
    dp=Ether(pbin)
    if dp[LLDPDUTimeToLive].ttl!=ttl or bytes(dp)!=pbin:
        fail("native","the dissected time-to-live does not report the observation or re-serialise byte-for-byte")
    if dp[LLDPDUChassisID].id!="00:11:22:33:44:55" or dp[LLDPDUPortID].id!=b"eth0":
        fail("native","the dissected chassis and port identifiers do not report the reviewed values")
    if dp[LLDPDUSystemName].system_name!=b"tsn-bridge":
        fail("native",f"the dissected system name reports {dp[LLDPDUSystemName].system_name!r} rather than the reviewed bridge name")
    if int(dp.type)!=0x88CC:
        fail("native",f"the Ethernet header under the TLV chain reports {int(dp.type):#06x}; the measured binding sets the LLDP ethertype")
    if len(bytes(_du(CUSTOMER,ttl)))!=60 or len(bytes(_du(NON_TPMR,ttl)))!=60:
        fail("native",f"the customer and non-TPMR bridge-group frames are {len(bytes(_du(CUSTOMER,ttl)))} and {len(bytes(_du(NON_TPMR,ttl)))} octets rather than both padded to sixty")
    if int(LLDPDUTimeToLive().ttl)!=20:
        fail("native",f"the time-to-live field now defaults to {int(LLDPDUTimeToLive().ttl)} rather than the reviewed twenty seconds")
    if bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUEndOfLLDPDU())[14:16]!=b"\x00\x00":
        fail("native","the terminal TLV no longer encodes as two zero octets")
    swapped=bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")/LLDPDUPortID(subtype=6,id="eth0")/LLDPDUSystemName(system_name="tsn-bridge")/LLDPDUTimeToLive(ttl=ttl)/LLDPDUEndOfLLDPDU())
    ordered=None
    try:
        ordered=f"accepted as {Ether(swapped)[LLDPDUTimeToLive].ttl}"
    except lldp.LLDPInvalidFrameStructure as err:
        ordered=str(err)
    if ordered!="Invalid frame structure.\ngot: LLDPDUChassisID LLDPDUPortID LLDPDUSystemName LLDPDUTimeToLive LLDPDUEndOfLLDPDU\nexpected: LLDPDUChassisID LLDPDUPortID LLDPDUTimeToLive <...>":
        fail("native",f"a discovery frame with the system name before the time-to-live now reports {ordered!r}; the reviewed refusal names the received and expected sequences")
    missing=None
    try:
        missing=f"accepted as {Ether(bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id='00:11:22:33:44:55')/LLDPDUPortID(subtype=6,id='eth0')/LLDPDUEndOfLLDPDU()))[LLDPDUChassisID].id}"
    except lldp.LLDPInvalidFrameStructure as err:
        missing=str(err)
    if "LLDPDUTimeToLive <...>" not in missing:
        fail("native",f"a frame with no time-to-live TLV now reports {missing!r} rather than the reviewed expectation")
    lonely=None
    try:
        lonely=f"accepted as {bytes(LLDPDUTimeToLive(ttl=7)).hex()}"
    except lldp.LLDPMissingLowerLayer as err:
        lonely=str(err)
    if lonely!="No lower layer (Ethernet or Dot1Q) provided.":
        fail("native",f"a TLV built outside a frame now reports {lonely!r}; the reviewed refusal names the two acceptable lower layers")
    def _three(ttl_value):
        return bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")
                     /LLDPDUPortID(subtype=6,id="eth0")/LLDPDUTimeToLive(ttl=ttl_value))
    clipped=_three(ttl)[:30]
    short=None
    try:
        short=f"accepted as {Ether(clipped)[LLDPDUTimeToLive].ttl}"
    except lldp.LLDPInvalidFrameStructure as err:
        short=str(err)
    if short!="Invalid frame structure.\ngot: LLDPDUChassisID LLDPDUPortID\nexpected: LLDPDUChassisID LLDPDUPortID LLDPDUTimeToLive <...>":
        fail("native",f"a discovery frame cut before the time-to-live header now reports {short!r}; the reviewed refusal names the received pair and the expected sequence")
    three=_three(ttl)
    if len(three)!=60:
        fail("native",f"a three-TLV discovery frame is {len(three)} octets rather than the sixty the pinned model pads it to")
    keeper=Ether(three)
    if keeper[LLDPDUTimeToLive].ttl!=ttl:
        fail("native","a discovery frame with no system-name or terminal TLV no longer carries the observation")
    if list(LLDPDU.LAYER_STACK)!=["LLDPDUChassisID","LLDPDUPortID","LLDPDUTimeToLive","LLDPDUEndOfLLDPDU"]:
        fail("native",f"the pinned model reports the accepted TLV sequence as {list(LLDPDU.LAYER_STACK)}; the measured class attribute is rewritten by every dissection to hold only the classes of the most recent frame, including the terminal TLV the zero padding supplies, rather than the five-step order its refusal message quotes")
    empty=bytes(Ether(dst=NEAREST,src=SRC))
    if len(empty)!=14 or Ether(empty).haslayer(LLDPDUTimeToLive):
        fail("native",f"a frame carrying no TLV is {len(empty)} octets and reports a time-to-live layer as {Ether(empty).haslayer(LLDPDUTimeToLive)}; the measured frame is fourteen octets with no TLV dissected")
    for label,bad in (("a negative time-to-live",-1),("a seventeen-bit time-to-live",0x10000)):
        refused=None
        try:
            refused=f"accepted as {bytes(_du(NEAREST,bad))[29:33].hex()}"
        except ValueError as err:
            refused=str(err)
        if "'H' format requires 0 <= number <= 65535" not in refused:
            fail("native",f"{label} now reports {refused!r}; the measured sixteen-bit field refuses with a struct range error rather than masking, unlike the three-bit priority field")

    if [f.name for f in Dot1Q.fields_desc]!=["prio","dei","vlan","type"] or len(Dot1AH.fields_desc)!=6:
        fail("native",f"the tag layers now expose {[f.name for f in Dot1Q.fields_desc]} and {len(Dot1AH.fields_desc)} fields; the measured model carries no queue, selection, gating or reservation field, which is what bounds this slice to the tagging layer")
    if not hasattr(lldp,"LLDPDUGenericOrganisationSpecific") or hasattr(lldp,"LLDPDU8021Qci"):
        fail("native","the pinned LLDP model no longer offers only the generic organisation-specific TLV container; a first-class per-stream-filtering TLV would change what this slice is able to exercise")
    if [f.name for f in LLDPDUTimeToLive.fields_desc]!=["_type","_length","ttl"]:
        fail("native",f"the time-to-live TLV now exposes {[f.name for f in LLDPDUTimeToLive.fields_desc]} rather than the reviewed packed type, length and seconds triple")
    header=bytes(Ether(dst=NEAREST,src=SRC))
    if header.hex()!="0180c200000eaabbccddeeff9000" or len(header)!=14:
        fail("native",f"the bare Ethernet header serialises to {len(header)} octets as {header.hex()}; the measured frame is fourteen octets whose unfilled type field keeps the default 9000, and only the TLV chain pads it out")
    if len(blob)!=18 or blob[:12].hex()!="0180c200000eaabbccddeeff":
        fail("native",f"the priority-tagged frame is {len(blob)} octets opening {blob[:12].hex()} rather than eighteen octets behind the reviewed twelve address octets")

def tsn_8021q_frame_u32(contract,p,value):
    """Encode and dissect one observation as an IEEE 802.1Q priority tag, an 802.1ah backbone tag and an IEEE 802.1AB LLDP bridge TLV chain."""
    return _exchange_slice(contract,p,value,"tsn_8021q_frame_u32")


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

def matter_tlv_u32(contract,p,value):
    """Encode and dissect one observation with the pinned Matter TLV codec and its generated cluster model."""
    return _exchange_slice(contract,p,value,"matter_tlv_u32")


# The CUDA host-binding slice below pins only cuda-bindings, through _CUDA_BINDINGS and the guard
# that follows. cuda-pathfinder is deliberately left unpinned by requirements-verification.txt, which
# records that resolution is deferred to pip, so this slice asserts no version bound for it either.
# What the slice does hold are the exact refusal texts below: they are measured driver-absence
# messages, and they are what proves the exchange stays inside the binding layer with no CUDA
# library loaded.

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

def cuda_host_bindings_u32(contract,p,value):
    """Encode and dissect one observation in the pinned CUDA binding layer's host-side tables, which refuse every device-facing call."""
    return _exchange_slice(contract,p,value,"cuda_host_bindings_u32")


# The ROCm host-binding slice pins both distributions of the same release: _ROCM_BINDINGS is checked
# against rocm-bindings-hip and rocm-bindings-core in the guard below, because the core package is
# constrained to the HIP package's own release and either one can drift on its own. The two refusal
# texts that follow are measured dlopen failures; they are what shows the exchange stays in the
# binding layer with no ROCm runtime installed.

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

def rocm_host_bindings_u32(contract,p,value):
    """Encode and dissect one observation in the pinned HIP binding layer's host-side tables, which refuse every runtime-facing call."""
    return _exchange_slice(contract,p,value,"rocm_host_bindings_u32")


# The ROS 2 slice drives rosbags alone: one interface definition is parsed, its generated Python
# dataclass is populated, a value is encoded into a CDR encapsulation buffer and dissected again. No
# node, topic, service, action server, daemon, executor, discovery, transport or network endpoint is
# created or contacted, so what follows says nothing about DDS wire compatibility or a running
# ROS 2 system.

_ROS2 = "0.11.11"

_ROS2_OBSERVATION = "oaif/msg/Observation"

_ROS2_DEFINITIONS = {
    "oaif/msg/Leaf": "uint32 data\n",
    "oaif/msg/Nested": "oaif/msg/Leaf leaf\nuint32 data\n",
    "oaif/msg/Padded": "uint8 head\nuint32 data\n",
    "oaif/msg/Tail": "uint32 data\nuint8 tail\n",
    "oaif/msg/Mixed": "uint32 data\nuint8 gap\nuint16 after\n",
    "oaif/msg/Labeled": "uint32 data\nstring label\n",
    "oaif/msg/Vectored": "uint32[] values\nuint32 data\n",
    "oaif/msg/Fixed": "uint32[3] triple\nuint32 data\n",
    "oaif/msg/Bounded": "uint32[<=3] few\nuint32 data\n",
    "oaif/msg/Nothing": "",
    "oaif/msg/Flagged": "uint32 FIXED=7\nuint32 data\n",
    "oaif/msg/Chartered": "char ch\nuint32 data\n",
    "oaif/msg/Octet": "byte bp\nuint32 data\n",
    "oaif/msg/Wide": "wchar ch\nuint32 data\n",
}

_ROS2_WIDTHS = (("int8", -129, 128, 127, "7f000000"), ("uint8", -1, 256, 255, "ff000000"),
                ("int16", -32769, 32768, 32767, "ff7f0000"), ("uint16", -1, 65536, 65535, "ffff0000"),
                ("int32", -2147483649, 2147483648, 2147483647, "ffffff7f"),
                ("uint32", -1, 4294967296, 4294967295, "ffffffff"),
                ("uint64", -1, 18446744073709551616, 18446744073709551615, "ffffffffffffffff"))

_ROS2_LIMITS = {
    "int8": "error: 'b' format requires -128 <= number <= 127",
    "uint8": "error: 'B' format requires 0 <= number <= 255",
    "int16": "error: 'h' format requires -32768 <= number <= 32767",
    "uint16": "error: 'H' format requires 0 <= number <= 65535",
    "int32": "error: 'i' format requires -2147483648 <= number <= 2147483647",
    "uint32": "error: 'I' format requires 0 <= number <= 4294967295",
    "uint64": "error: 'Q' format requires 0 <= number <= 18446744073709551615",
}

_ROS2_STORE_COUNTS = (("EMPTY", 2), ("LATEST", 163), ("ROS1_NOETIC", 164), ("ROS2_DASHING", 141),
                      ("ROS2_ELOQUENT", 141), ("ROS2_FOXY", 147), ("ROS2_GALACTIC", 147),
                      ("ROS2_HUMBLE", 150), ("ROS2_IRON", 159), ("ROS2_JAZZY", 162),
                      ("ROS2_KILTED", 163), ("ROS2_LYRICAL", 171))

_ROS2_TIME_HASH = "RIHS01_b106235e25a4c5ed35098aa0a61a3ee9c9b18d197f398b0e4206cea9acf9c197"

_ROS2_MARKER = bytes([0, 1, 0, 0])
_ROS2_MARKER_BE = bytes([0, 0, 0, 0])


def _rosbags_pinned():
    """Refuse any rosbags other than the pinned ROS 2 interface model."""
    import importlib.metadata as metadata
    found = metadata.version("rosbags")
    if found != _ROS2:
        fail("native", f"rosbags {_ROS2} is the pinned ROS 2 interface model, found {found}")


def _ros2_outcome(action):
    """Record how the pinned model answered: the value it accepted or the refusal it reported."""
    try:
        return f"accepted as {action()!r}"
    except Exception as err:  # noqa: BLE001 - the reported type and text are the observation here
        return f"{type(err).__name__}: {err}"


def _ros2_cdr_exchange(n):
    """Carry one observation through the pinned ROS 2 typestore: definitions, CDR framing, dissection."""
    _rosbags_pinned()
    import numpy as np
    from rosbags.typesys import Stores, get_typestore, get_types_from_msg, get_types_from_idl
    le = n.to_bytes(4, "little")
    big = n.to_bytes(4, "big")
    flipped = int.from_bytes(le, "big")
    store = get_typestore(Stores.LATEST)
    if len(store.types) != 163 or "std_msgs/msg/UInt32" not in store.types:
        fail("native", f"the pinned ROS 2 type store now holds {len(store.types)} interfaces without std_msgs/msg/UInt32, so the reviewed interface set is not the one measured")
    for name in ("builtin_interfaces/msg/Time", "std_msgs/msg/Header", "action_msgs/msg/GoalStatus", "geometry_msgs/msg/Accel"):
        if name not in store.types:
            fail("native", f"the pinned ROS 2 type store no longer holds {name}, so the reviewed time, header, action-status and geometry interfaces are not all present")
    if len(get_typestore(Stores.EMPTY).types) != 2:
        fail("native", f"the pinned empty type store now holds {len(get_typestore(Stores.EMPTY).types)} interfaces rather than the reviewed two")
    counts = tuple((entry.name, len(get_typestore(entry).types)) for entry in Stores)
    if counts != _ROS2_STORE_COUNTS:
        fail("native", f"the pinned per-distribution interface counts now report {counts} rather than the reviewed {_ROS2_STORE_COUNTS}; the reviewed store contents need re-measurement")
    store.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION))
    for name in _ROS2_DEFINITIONS:
        store.register(get_types_from_msg(_ROS2_DEFINITIONS[name], name))
    if len(store.types) != 178:
        fail("native", f"registering the reviewed definitions now yields {len(store.types)} interfaces rather than the reviewed one hundred seventy-eight")
    if store.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION)) is not None:
        fail("native", "re-registering an identical definition no longer returns nothing; the measured store treats it as a silent no-op")
    if len(store.types) != 178:
        fail("native", f"an identical re-registration changed the interface count to {len(store.types)}")
    again = _ros2_outcome(lambda: store.register(get_types_from_msg("uint8 data\n", _ROS2_OBSERVATION)))
    if again != f"TypesysError: Type '{_ROS2_OBSERVATION}' is already present with different definition.":
        fail("native", f"a second definition of one interface name now reports {again} rather than the reviewed refusal, so a stale review could be accepted silently")
    if len(get_typestore(Stores.LATEST).types) != 163 or _ROS2_OBSERVATION in get_typestore(Stores.LATEST).types:
        fail("native", "registering a reviewed interface leaked into a freshly requested type store; the measured stores are independent")
    if _ROS2_OBSERVATION in get_typestore(Stores.ROS2_LYRICAL).types:
        fail("native", "a reviewed interface reached another distribution store; the measured stores are separate")
    bare = get_typestore(Stores.EMPTY)
    bare.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION))
    if bytes(bare.serialize_cdr(bare.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != _ROS2_MARKER + le:
        fail("native", "the empty store no longer encodes the reviewed definition identically to the full one, so the interface set is not what frames the observation")
    names = [list(get_types_from_msg("uint32 data\n", given)) for given in ("std_msgs/UInt32", "x", "oaif/msg")]
    if names != [["std_msgs/msg/UInt32"], ["msg/x"], ["oaif/msg/msg"]]:
        fail("native", f"the pinned parser now normalises interface names to {names} rather than the reviewed ROS 2 three-part form")
    plain = get_types_from_msg("uint32 data\n", "oaif/msg/Plain")["oaif/msg/Plain"]
    commented = get_types_from_msg("# lead\nuint32 data # trail\n", "oaif/msg/Commented")["oaif/msg/Commented"]
    if commented != plain:
        fail("native", f"a commented definition parses to {commented} rather than the reviewed single unsigned thirty-two-bit field {plain}")
    bogus = get_types_from_msg("notatype x\n", "oaif/msg/Bogus")
    if list(bogus) != ["oaif/msg/Bogus"] or "oaif/msg/notatype" not in str(bogus):
        fail("native", f"an unlisted field type now reports {bogus}; the measured parser defers it as a scoped interface name and only the later lookup can fail")
    optional = _ros2_outcome(lambda: get_types_from_msg("uint32? none\nuint32 data\n", "oaif/msg/Optional"))
    if not optional.startswith("TypesysError: Could not parse:"):
        fail("native", f"an optional field now reports {optional}; the measured parser refuses it before any type exists")
    spaced = _ros2_outcome(lambda: get_types_from_msg("uint32 data\n", "bad name"))
    if not spaced.startswith("TypesysError: Could not parse:"):
        fail("native", f"an interface name holding a space is no longer refused by the parser; it reports {spaced}")
    blob = bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION))
    if len(blob) != 8 or blob[:4] != _ROS2_MARKER or blob[4:] != le:
        fail("native", f"the observation encodes to {blob.hex()} rather than eight octets with the little-endian encapsulation marker 0x00010000 first and the observation last")
    wide = bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION, little_endian=False))
    if len(wide) != 8 or wide[:4] != _ROS2_MARKER_BE or wide[4:] != big:
        fail("native", f"the big-endian encoding reports {wide.hex()} rather than the marker 0x00000000 followed by the observation in reverse octet order; the measured model marks the byte order in the second encapsulation octet")
    if int(store.deserialize_cdr(blob, _ROS2_OBSERVATION).data) != n:
        fail("native", "the dissected little-endian buffer does not report the observation")
    if int(store.deserialize_cdr(wide, _ROS2_OBSERVATION).data) != n:
        fail("native", "the dissected big-endian buffer does not report the observation")
    if store.deserialize_cdr(blob, _ROS2_OBSERVATION).__msgtype__ != _ROS2_OBSERVATION:
        fail("native", "the dissected value no longer names the interface it was defined in")
    if type(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)).__name__ != "memoryview":
        fail("native", f"the encoder now returns a {type(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)).__name__} rather than the reviewed buffer view")
    if len(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != 8:
        fail("native", "the buffer view no longer spans the whole frame; the measured payload width is that span minus the marker")
    if bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != blob:
        fail("native", "two encodings of one value no longer agree octet for octet")
    if store.get_msgdef(_ROS2_OBSERVATION).size_cdr != 4 or store.get_msgdef(_ROS2_OBSERVATION).size_ros1 != 4:
        fail("native", "the reviewed interface no longer reports a four-octet payload in both encodings; the measured marker is separate from that size")
    if store.deserialize_cdr(blob + b"\x00", _ROS2_OBSERVATION).data != n:
        fail("native", "a buffer with one spare trailing octet no longer dissects to the observation; the measured decoder ignores octets past the definition")
    if store.deserialize_cdr(b"\x00" * 8, _ROS2_OBSERVATION).data != 0:
        fail("native", "an all-zero buffer no longer dissects to zero; the measured model reads the marker 0x00000000 as big-endian and finds nothing")
    reversed_le = store.deserialize_cdr(_ROS2_MARKER_BE + le, _ROS2_OBSERVATION).data
    fourth = store.deserialize_cdr(bytes([0, 1, 0, 1]) + big, _ROS2_OBSERVATION).data
    if reversed_le != flipped or fourth != flipped:
        fail("native", f"the encoder and decoder no longer disagree in the reviewed way: a big-endian marker carrying a little-endian payload reports {reversed_le} and a marker whose fourth octet is one reports {fourth}, both measured as the observation read in the opposite order, so the fourth encapsulation octet is ignored")
    if store.deserialize_cdr(bytes([0, 1, 0, 1]) + le, _ROS2_OBSERVATION).data != n:
        fail("native", "a marker whose fourth octet is one no longer reads a little-endian payload as little-endian")
    for short in (b"", b"\x00", b"\x00\x01\x00"):
        brief = _ros2_outcome(lambda s=short: store.deserialize_cdr(s, _ROS2_OBSERVATION))
        if brief != "SerdeError: Invalid or unsupported CDR encapsulation.":
            fail("native", f"a buffer of {len(short)} octets reports {brief} rather than the reviewed refusal of the encapsulation marker")
    for forged in (_ROS2_MARKER[:1] + b"\x02\x00\x00" + le, b"\x09\x01\x00\x00" + le,
                   b"\x01\x00\x00\x00" + le, b"\xff\xff\x00\x00" + le, b"\x12\x34\x56\x78" + le):
        lying = _ros2_outcome(lambda f=forged: store.deserialize_cdr(f, _ROS2_OBSERVATION))
        if lying != "SerdeError: Invalid or unsupported CDR encapsulation.":
            fail("native", f"the forged encapsulation {forged[:4].hex()} reports {lying} rather than the reviewed refusal")
    for cut, size in ((4, 0), (5, 1), (7, 3)):
        text = (f"SerdeError: Could not deserialize '{_ROS2_OBSERVATION}': unpack_from requires a buffer of at least "
                f"4 bytes for unpacking 4 bytes at offset 0 (actual buffer size is {size})")
        truncated = _ros2_outcome(lambda c=cut: store.deserialize_cdr(blob[:c], _ROS2_OBSERVATION))
        if truncated != text:
            fail("native", f"a payload truncated to {cut} octets reports {truncated} rather than the reviewed buffer-size refusal")
    mapping = _ros2_outcome(lambda: store.serialize_cdr({"data": n}, _ROS2_OBSERVATION))
    if mapping != "AttributeError: 'dict' object has no attribute 'data'":
        fail("native", f"a plain mapping in place of the generated class reports {mapping}; the measured encoder only touches the field name, so it never validates the object type")
    stranger = _ros2_outcome(lambda: store.serialize_cdr(object(), _ROS2_OBSERVATION))
    if stranger != "AttributeError: 'object' object has no attribute 'data'":
        fail("native", f"an unrelated object reports {stranger} rather than the reviewed attribute error on the field")
    for label, action in (("serialising", lambda: store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), "oaif/msg/Nope")),
                          ("dissecting", lambda: store.deserialize_cdr(blob, "oaif/msg/Nope")),
                          ("hashing", lambda: store.hash_rihs01("oaif/msg/Nope"))):
        absent = _ros2_outcome(action)
        if absent != "KeyError: 'oaif/msg/Nope'":
            fail("native", f"{label} an interface the store does not hold now reports {absent} rather than the reviewed lookup failure")
    extra = _ros2_outcome(lambda: store.types[_ROS2_OBSERVATION](data=n, extra=1))
    if extra != f"TypeError: oaif__msg__Observation.__init__() got an unexpected keyword argument 'extra'":
        fail("native", f"a field the definition does not declare now reports {extra}; the generated class no longer refuses it")
    text_value = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data="x"), _ROS2_OBSERVATION)))
    if text_value != "error: required argument is not an integer":
        fail("native", f"a text value in the observation field reports {text_value} rather than the reviewed format refusal")
    real = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=1.5), _ROS2_OBSERVATION)))
    if real != "error: required argument is not an integer":
        fail("native", f"a real value in the observation field reports {real} rather than the reviewed format refusal")
    for bad in (-1, 4294967296):
        outside = _ros2_outcome(lambda v=bad: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=v), _ROS2_OBSERVATION)))
        if outside != "error: 'I' format requires 0 <= number <= 4294967295":
            fail("native", f"the observation field no longer bounds {bad} to the unsigned thirty-two-bit range; it reports {outside}")
    if bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=np.uint32(n)), _ROS2_OBSERVATION)) != blob:
        fail("native", "an unsigned thirty-two-bit array scalar no longer encodes as the same buffer; the measured model accepts it in place of a plain integer")
    if store.types[_ROS2_OBSERVATION](data=n) != store.types[_ROS2_OBSERVATION](data=n):
        fail("native", "two generated values carrying the same observation are no longer equal; the reviewed round trips compare them")
    positional = _ros2_outcome(lambda: store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION, True))
    if positional != "TypeError: Typestore.serialize_cdr() takes 3 positional arguments but 4 were given":
        fail("native", f"the encoder now accepts a positional byte order and reports {positional}; the measured signature keeps it keyword-only")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Padded"](head=1, data=n), "oaif/msg/Padded")) != _ROS2_MARKER + b"\x01\x00\x00\x00" + le:
        fail("native", f"an eight-bit field ahead of the observation no longer forces three reserved octets of alignment; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Padded'](head=1, data=n), 'oaif/msg/Padded')).hex()}")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Tail"](data=n, tail=1), "oaif/msg/Tail")) != _ROS2_MARKER + le + b"\x01":
        fail("native", "an observation ahead of an eight-bit field is no longer nine octets; the measured model adds no trailing alignment octet")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Mixed"](data=n, gap=1, after=2), "oaif/msg/Mixed")) != _ROS2_MARKER + le + b"\x01\x00\x02\x00":
        fail("native", f"the sixteen-bit field behind an eight-bit gap no longer sits after one reserved octet; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Mixed'](data=n, gap=1, after=2), 'oaif/msg/Mixed')).hex()}")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Mixed"](data=n, gap=1, after=2), "oaif/msg/Mixed", little_endian=False)) != _ROS2_MARKER_BE + big + b"\x01\x00\x00\x02":
        fail("native", "the big-endian layout no longer reverses only the multi-octet fields; the measured model leaves the reserved octet in place")
    if [store.get_msgdef(x).size_cdr for x in ("oaif/msg/Tail", "oaif/msg/Padded", "oaif/msg/Mixed")] != [5, 0, 0]:
        fail("native", "the reviewed fixed-size reports changed: the measured model gives five octets to the trailing eight-bit case and zero, meaning no fixed size, to the two aligned cases")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="count"), "oaif/msg/Labeled")) != _ROS2_MARKER + le + (6).to_bytes(4, "little") + b"count\x00":
        fail("native", f"a five-character label no longer encodes as six octets including the terminator; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Labeled'](data=n, label='count'), 'oaif/msg/Labeled')).hex()}")
    if len(bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label=""), "oaif/msg/Labeled"))) != 13:
        fail("native", "an empty label no longer costs a four-octet length and the terminator octet alone; the measured model adds no trailing alignment")
    accent = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="é"), "oaif/msg/Labeled"))
    if accent != _ROS2_MARKER + le + (3).to_bytes(4, "little") + b"\xc3\xa9\x00" or len(accent) != 15:
        fail("native", f"a two-octet non-ascii character no longer encodes in utf-8 with its terminator and no trailing pad; the buffer is {accent.hex()} of {len(accent)} octets")
    nul = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="a\x00b"), "oaif/msg/Labeled"))
    if store.deserialize_cdr(nul, "oaif/msg/Labeled").label != "a\x00b":
        fail("native", f"an embedded terminator no longer survives the round trip; the dissected label is {store.deserialize_cdr(nul, 'oaif/msg/Labeled').label!r}")
    if store.get_msgdef("oaif/msg/Labeled").size_cdr != 0:
        fail("native", "a string-bearing interface is now reported as fixed-size; the measured model gives it no fixed size")
    seq = bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([n, 1, 2], dtype=np.uint32), data=n), "oaif/msg/Vectored"))
    if seq != _ROS2_MARKER + (3).to_bytes(4, "little") + le + (1).to_bytes(4, "little") + (2).to_bytes(4, "little") + le:
        fail("native", f"a three-element sequence no longer prefixes its element count; the buffer is {seq.hex()}")
    if len(bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([], dtype=np.uint32), data=n), "oaif/msg/Vectored"))) != 12:
        fail("native", "an empty sequence no longer costs its four-octet count before the observation")
    dissected = store.deserialize_cdr(seq, "oaif/msg/Vectored")
    if list(dissected.values) != [n, 1, 2] or int(dissected.data) != n:
        fail("native", "the dissected sequence does not report the observation in its first element and in its field")
    if type(dissected.values).__name__ != "ndarray":
        fail("native", f"the dissected sequence is now a {type(dissected.values).__name__}; the measured decoder hands back an array of the declared width")
    wide_element = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([n], dtype=np.int64), data=n), "oaif/msg/Vectored")))
    if wide_element != "ValueError: memoryview assignment: lvalue and rvalue have different structures":
        fail("native", f"a sixty-four-bit sequence element now reports {wide_element} rather than the reviewed structure mismatch")
    wrong_width = bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([1.5], dtype=np.float32), data=n), "oaif/msg/Vectored"))
    if wrong_width != _ROS2_MARKER + (1).to_bytes(4, "little") + b"\x00\x00\xc0\x3f" + le:
        fail("native", f"a thirty-two-bit float in an unsigned thirty-two-bit sequence is no longer copied bit for bit; the buffer is {wrong_width.hex()} and the measured model neither converts the value nor refuses it")
    for shape in ([n, 1], (n,)):
        refused = _ros2_outcome(lambda g=shape: bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=g, data=n), "oaif/msg/Vectored")))
        if refused != f"AttributeError: '{type(shape).__name__}' object has no attribute 'view'":
            fail("native", f"a plain {type(shape).__name__} in a sequence field now reports {refused}; the measured encoder only accepts an object that can expose a buffer view")
    arr = bytes(store.serialize_cdr(store.types["oaif/msg/Fixed"](triple=np.array([1, 2, 3], dtype=np.uint32), data=n), "oaif/msg/Fixed"))
    if arr != _ROS2_MARKER + (1).to_bytes(4, "little") + (2).to_bytes(4, "little") + (3).to_bytes(4, "little") + le or len(arr) != 20:
        fail("native", f"a three-element fixed array no longer encodes without a length prefix; the buffer is {arr.hex()} of {len(arr)} octets")
    if store.get_msgdef("oaif/msg/Fixed").size_cdr != 16:
        fail("native", f"the fixed-array interface no longer reports a sixteen-octet payload; it reports {store.get_msgdef('oaif/msg/Fixed').size_cdr}")
    for wrong, count in ((np.array([1], dtype=np.uint32), "one"), (np.array([1, 2, 3, 4], dtype=np.uint32), "four")):
        misaligned = _ros2_outcome(lambda w=wrong: bytes(store.serialize_cdr(store.types["oaif/msg/Fixed"](triple=w, data=n), "oaif/msg/Fixed")))
        if misaligned != "SerdeError: Unexpected array length":
            fail("native", f"a fixed array given {count} elements reports {misaligned} rather than the reviewed refusal")
    bounded = bytes(store.serialize_cdr(store.types["oaif/msg/Bounded"](few=np.array([1, 2, 3, 4], dtype=np.uint32), data=n), "oaif/msg/Bounded"))
    if len(bounded) != 28 or bounded[4:8] != (4).to_bytes(4, "little"):
        fail("native", f"a sequence declared with an upper bound of three now encodes {bounded.hex()}; the measured model keeps accepting four elements, so the bound is documentary only")
    if store.get_msgdef("oaif/msg/Bounded").size_cdr != 0:
        fail("native", "a bounded sequence is now reported as fixed-size; the measured model gives it no fixed size")
    if store.fielddefs["oaif/msg/Bounded"][1][0][1][1][1] != 3:
        fail("native", f"the declared bound is no longer kept in the field description; it reports {store.fielddefs['oaif/msg/Bounded'][1][0][1][1][1]}")
    empty_blob = bytes(store.serialize_cdr(store.types["oaif/msg/Nothing"](), "oaif/msg/Nothing"))
    if empty_blob != _ROS2_MARKER + b"\x00" or store.get_msgdef("oaif/msg/Nothing").size_cdr != 1:
        fail("native", f"an interface with no declared field no longer encodes to five octets with one filler payload octet; it reports {empty_blob.hex()} with size {store.get_msgdef('oaif/msg/Nothing').size_cdr}")
    if "structure_needs_at_least_one_member" not in repr(store.deserialize_cdr(empty_blob, "oaif/msg/Nothing")):
        fail("native", "the generated class for a fieldless interface no longer carries the reviewed filler member that keeps the encoding non-empty")
    alone = _ros2_outcome(lambda: store.deserialize_cdr(_ROS2_MARKER, "oaif/msg/Nothing"))
    if alone != ("SerdeError: Could not deserialize 'oaif/msg/Nothing': unpack_from requires a buffer of at least 1 bytes "
                 "for unpacking 1 bytes at offset 0 (actual buffer size is 0)"):
        fail("native", f"the marker alone for a fieldless interface now reports {alone} rather than the reviewed refusal of the missing filler octet")
    const = bytes(store.serialize_cdr(store.types["oaif/msg/Flagged"](data=n), "oaif/msg/Flagged"))
    if const != blob or getattr(store.types["oaif/msg/Flagged"], "FIXED", None) != 7:
        fail("native", f"a declared constant is no longer kept off the wire; the buffer is {const.hex()} and the attribute reports {getattr(store.types['oaif/msg/Flagged'], 'FIXED', None)!r}")
    if "FIXED" not in list(store.types["oaif/msg/Flagged"].__dataclass_fields__):
        fail("native", "the generated class no longer exposes the constant as a class member")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Chartered"](ch=65, data=n), "oaif/msg/Chartered")) != _ROS2_MARKER + b"A\x00\x00\x00" + le:
        fail("native", "a character given as a code point no longer occupies one payload octet followed by three reserved ones")
    chared = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Chartered"](ch="A", data=n), "oaif/msg/Chartered")))
    if chared != "error: required argument is not an integer":
        fail("native", f"a one-character text in a character field now reports {chared}; the measured encoder wants a code point, not a string")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Octet"](bp=-1, data=n), "oaif/msg/Octet")) != _ROS2_MARKER + b"\xff\x00\x00\x00" + le:
        fail("native", "an eight-bit field given minus one no longer encodes as the single octet 0xff")
    top = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Octet"](bp=255, data=n), "oaif/msg/Octet")))
    if top != "error: 'b' format requires -128 <= number <= 127":
        fail("native", f"the unsigned eight-bit maximum now reports {top}; the measured model encodes the ROS 2 byte type with a signed format code, so the top half of its range is unreachable")
    wid = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Wide"](ch="A", data=n), "oaif/msg/Wide")))
    if wid != "KeyError: 'oaif/msg/wchar'":
        fail("native", f"a wide character now reports {wid}; the measured parser scopes it as an interface type name the store does not hold, so it cannot be encoded at all")
    if store.fielddefs["oaif/msg/Wide"][1][0][1][1] != "oaif/msg/wchar":
        fail("native", f"the wide character no longer becomes the scoped name oaif/msg/wchar in the field description; it reports {store.fielddefs['oaif/msg/Wide'][1][0][1][1]}")
    for width, low, high, top_value, top_hex in _ROS2_WIDTHS:
        name = f"oaif/msg/Width_{width}"
        store.register(get_types_from_msg(f"{width} x\nuint32 data\n", name))
        for bad in (low, high):
            outside = _ros2_outcome(lambda k=name, v=bad: bytes(store.serialize_cdr(store.types[k](x=v, data=n), k)))
            if outside != _ROS2_LIMITS[width]:
                fail("native", f"{width} no longer bounds {bad} with the reviewed format refusal; it reports {outside}")
        if bytes(store.serialize_cdr(store.types[name](x=top_value, data=n), name)) != _ROS2_MARKER + bytes.fromhex(top_hex) + le:
            fail("native", f"{width} at its maximum no longer occupies its reviewed payload width inside the aligned buffer")
    nested = bytes(store.serialize_cdr(store.types["oaif/msg/Nested"](leaf=store.types["oaif/msg/Leaf"](data=n), data=n), "oaif/msg/Nested"))
    if nested != _ROS2_MARKER + le + le:
        fail("native", f"a nested interface no longer carries the observation twice inline without a length or a second marker; the buffer is {nested.hex()}")
    if store.deserialize_cdr(nested, "oaif/msg/Nested").leaf.data != n:
        fail("native", "the dissected nested value does not report the observation in its member")
    member = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Nested"](leaf=n, data=n), "oaif/msg/Nested")))
    if member != "AttributeError: 'int' object has no attribute 'data'":
        fail("native", f"an integer in place of the member interface now reports {member}; the measured encoder only touches the member's field")
    if store.hash_rihs01(_ROS2_OBSERVATION) != "RIHS01_39b8ec9afa19b57de7098da6aa827ff83bef31fc86f24fa81e966ba0b27dcfce":
        fail("native", f"the reviewed type hash for the observation interface is now {store.hash_rihs01(_ROS2_OBSERVATION)}, so the definition text or the hashing rule changed and every recorded hash needs re-measurement")
    if store.hash_rihs01("oaif/msg/Leaf") == store.hash_rihs01(_ROS2_OBSERVATION):
        fail("native", "two identically defined interfaces with different names now share one hash; the measured hash covers the interface name")
    time_hash = store.hash_rihs01("builtin_interfaces/msg/Time")
    if time_hash[:7] != "RIHS01_" or len(time_hash) != 71:
        fail("native", f"the reviewed hash is no longer the RIHS01 prefix with sixty-four hexadecimal characters; it reports {time_hash!r} of {len(time_hash)}")
    if [get_typestore(getattr(Stores, s)).hash_rihs01("builtin_interfaces/msg/Time") for s in ("ROS2_DASHING", "ROS2_HUMBLE", "ROS2_LYRICAL")] != [_ROS2_TIME_HASH] * 3:
        fail("native", "the time interface no longer hashes identically across the reviewed distributions, so its definition text changed in one of them")
    goal = store.hash_rihs01("action_msgs/msg/GoalStatus")
    if goal != "RIHS01_32f4cfd717735d17657e1178f24431c1ce996c878c515230f6c5b3476819dbb9" or [f[0] for f in store.fielddefs["action_msgs/msg/GoalStatus"][1]] != ["goal_info", "status"]:
        fail("native", f"the reviewed action-status interface now reports {goal} and {[f[0] for f in store.fielddefs['action_msgs/msg/GoalStatus'][1]]}, so the action type the observation was compared against is not the measured one")
    if store.get_msgdef("action_msgs/msg/GoalStatus").size_cdr != 0:
        fail("native", "the action-status interface is now reported as fixed-size; the measured model gives it no fixed size")
    if [f[0] for f in store.fielddefs["builtin_interfaces/msg/Time"][1]] != ["sec", "nanosec"] or store.get_msgdef("builtin_interfaces/msg/Time").size_cdr != 8:
        fail("native", "the reviewed time interface no longer holds seconds and nanoseconds in eight payload octets")
    if [f[0] for f in store.fielddefs["std_msgs/msg/Header"][1]] != ["stamp", "frame_id"]:
        fail("native", f"the reviewed header now declares {[f[0] for f in store.fielddefs['std_msgs/msg/Header'][1]]}; the measured ROS 2 header has no sequence member")
    seq_member = _ros2_outcome(lambda: store.types["std_msgs/msg/Header"](seq=1))
    if seq_member != "TypeError: std_msgs__msg__Header.__init__() got an unexpected keyword argument 'seq'":
        fail("native", f"a sequence member in the header now reports {seq_member}; the measured class refuses the ROS 1 shape")
    stamped = store.types["builtin_interfaces/msg/Time"](sec=0, nanosec=n)
    header = bytes(store.serialize_cdr(store.types["std_msgs/msg/Header"](stamp=stamped, frame_id="count"), "std_msgs/msg/Header"))
    if len(header) != 22 or header[8:12] != le:
        fail("native", f"the observation in a real ROS 2 header timestamp no longer sits at payload octets eight to twelve of a twenty-two octet buffer; it is {header.hex()} of {len(header)}")
    if store.deserialize_cdr(header, "std_msgs/msg/Header").stamp.nanosec != n:
        fail("native", "the dissected header timestamp does not report the observation")
    over = _ros2_outcome(lambda: bytes(store.serialize_cdr(
        store.types["builtin_interfaces/msg/Time"](sec=2147483648, nanosec=0), "builtin_interfaces/msg/Time")))
    if over != "error: 'i' format requires -2147483648 <= number <= 2147483647":
        fail("native", f"a stamp beyond the signed thirty-two-bit second range now reports {over}; the measured ROS 2 timestamp keeps signed seconds, so an unsigned observation belongs in its nanosecond member")
    if bytes(store.cdr_to_ros1(blob, _ROS2_OBSERVATION)) != le:
        fail("native", "the encapsulation-stripping conversion no longer returns the payload alone")
    if bytes(store.ros1_to_cdr(le, _ROS2_OBSERVATION)) != blob:
        fail("native", "the conversion back no longer restores the reviewed encapsulation marker")
    direct = _ros2_outcome(lambda: bytes(store.cdr_to_ros1(wide, _ROS2_OBSERVATION)))
    if direct != "SerdeError: Direct CDR conversion requires little-endian CDR encapsulation.":
        fail("native", f"a big-endian buffer now reports {direct} rather than the reviewed refusal of the direct conversion")
    brief_conversion = _ros2_outcome(lambda: bytes(store.cdr_to_ros1(b"\x00\x00", _ROS2_OBSERVATION)))
    if brief_conversion != "SerdeError: Direct CDR conversion requires little-endian CDR encapsulation.":
        fail("native", f"a two-octet buffer now reports {brief_conversion}; the measured converter inspects the marker before the length, so a short buffer is described by its byte order")
    label = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="count"), "oaif/msg/Labeled"))
    if bytes(store.cdr_to_ros1(label, "oaif/msg/Labeled")) != le + (5).to_bytes(4, "little") + b"count":
        fail("native", f"the converted string no longer drops the terminator from its length; it reports {bytes(store.cdr_to_ros1(label, 'oaif/msg/Labeled')).hex()}")
    if store.max_sequence_length != 4294967295 or store.max_ros1_zero_size_elements != 65536:
        fail("native", f"the reviewed element limits are now {store.max_sequence_length} and {store.max_ros1_zero_size_elements}; the sequence prefix is unsigned thirty-two-bit and the fieldless-message limit is a separate constant")
    defined = store.gendefhash(_ROS2_OBSERVATION, 2)
    if defined != ("uint32 data\n", "304a39449588c7f8ce2df6e8001c5fce"):
        fail("native", f"the regenerated definition and its digest now report {defined}; the measured round trip yields the reviewed text and the classic digest")
    if [store.gendefhash(_ROS2_OBSERVATION, v) for v in (1, 2, 3)] != [defined] * 3:
        fail("native", "the regenerated definition now depends on the requested ROS version; the measured model ignores the argument for this interface")
    if store.generate_msgdef("oaif/msg/Padded", 2) != ("uint8 head\nuint32 data\n", "080a98905f1f779913a2cc5743be81ad"):
        fail("native", f"the padded interface regenerates to {store.generate_msgdef('oaif/msg/Padded', 2)} rather than the reviewed text and digest")
    idl = get_types_from_idl("module oaif {\n struct Observation {\n unsigned long data;\n };\n};\n")
    if list(idl) != ["oaif/Observation"] or "unsigned long" in str(idl):
        fail("native", f"the pinned IDL reader now reports {idl}; the measured model maps unsigned long onto the thirty-two-bit unsigned base type")
    if idl["oaif/Observation"][1][0][1][1][0] != "uint32":
        fail("native", f"the IDL field no longer resolves to uint32; it reports {idl['oaif/Observation'][1][0][1]}")
    store.register(idl)
    if bytes(store.serialize_cdr(store.types["oaif/Observation"](data=n), "oaif/Observation")) != blob:
        fail("native", f"the interface parsed from IDL now encodes to {bytes(store.serialize_cdr(store.types['oaif/Observation'](data=n), 'oaif/Observation')).hex()} rather than the same buffer as the interface parsed from the message definition; the measured models agree")
    if store.hash_rihs01("oaif/Observation") != "RIHS01_3a27516a7fd62ab03af1af033f92f221fb64a183125c4f78f422c9355ae9d857":
        fail("native", f"the IDL-defined interface now hashes to {store.hash_rihs01('oaif/Observation')}; the reviewed value differs from the message-definition form of the same structure, so the name is part of the hash")
    if list(get_types_from_idl("struct T {\n unsigned long data;\n};\n")) != ["T"]:
        fail("native", "an IDL struct with no enclosing module no longer resolves to the bare name the measured parser reports")
    lonely = _ros2_outcome(lambda: get_types_from_idl("module oaif;\n"))
    if not lonely.startswith("TypesysError: Could not parse:"):
        fail("native", f"a module declaration with no body now reports {lonely}; the measured parser refuses it")


def ros2_cdr_u32(contract,p,value):
    """Encode and dissect one observation with the pinned ROS 2 typestore and its CDR framing."""
    return _exchange_slice(contract,p,value,"ros2_cdr_u32")


# The Franca IDL slice depends on nothing this module does not already provide: fail, _refused,
# check_plan, checked_value and _result. It is therefore exercised through the same refusal and
# value-checking path as every other native slice, rather than through a parser-specific harness.

_FRANCA="0.1.11"

def _franca_idl_pinned():
    """Refuse any franca-idl other than the pinned Franca IDL parser."""
    import importlib.metadata as metadata
    found=metadata.version("franca-idl")
    if found!=_FRANCA:
        fail("native",f"franca-idl {_FRANCA} is the pinned Franca IDL parser, found {found}")

def _franca_text(n):
    """One review interface and one support type collection carrying the observation in their literals."""
    dec=str(n)
    return ("package oaif.review\n"
            "<** @description: one synthetic uint32 observation **>\n"
            "interface Observation\n"
            "{\n"
            "    version\n"
            "    {\n"
            "        major "+dec+"\n"
            "        minor "+dec+"\n"
            "    }\n"
            "    attribute UInt32 value\n"
            "    attribute UInt32[] values\n"
            "    attribute oaif.review.Observation nested\n"
            "    typedef counterType is UInt32\n"
            "    typedef counterArray is UInt32[]\n"
            "    struct sample\n"
            "    {\n"
            "        UInt32 counter\n"
            "        Boolean available\n"
            "    }\n"
            "    method read\n"
            "    {\n"
            "        in\n"
            "        {\n"
            "            UInt32 request\n"
            "        }\n"
            "        out\n"
            "        {\n"
            "            UInt32 value\n"
            "            availability state\n"
            "        }\n"
            "    }\n"
            "    enumeration availability\n"
            "    {\n"
            "        DECIMAL = "+dec+"\n"
            "        HEXIMAL = 0x"+format(n,"X")+"\n"
            "        BINARY = 0b"+format(n,"b")+"\n"
            "        UNSPECIFIED\n"
            "    }\n"
            "}\n"
            "typeCollection support\n"
            "{\n"
            "    version { major "+dec+" minor "+dec+" }\n"
            "    typedef label is String\n"
            "}\n")

def _franca_read(text):
    """Parse a source string, answering with the file or with the exact refusal the pinned parser gave."""
    from franca_idl import FidlFile
    try:
        return FidlFile.new_from_string(text)
    except Exception as err:
        return f"refused as {type(err).__name__}: {err}"

def _franca_open(path):
    """Parse a path, answering with the file or with the exact refusal the pinned parser gave."""
    from franca_idl import FidlFile
    try:
        return FidlFile(str(path))
    except Exception as err:
        return f"refused as {type(err).__name__}: {err}"

def _franca_first(outcome):
    """The refusal text the pinned parser gave, or the marker that the source was accepted."""
    return outcome if isinstance(outcome,str) else "accepted"

def _franca_idl_exchange(n):
    """Carry one observation through the pinned Franca IDL model: package, version, members, literals and refusals."""
    _franca_idl_pinned()
    import franca_idl
    from franca_idl import FidlFile, load_fidl_project
    import tempfile
    from pathlib import Path
    dec=str(n)
    f=_franca_read(_franca_text(n))
    if isinstance(f,str):
        fail("native",f"the pinned parser refused the review interface, so the observation never reached the model: {f}")
    if sorted(franca_idl.__all__)!=sorted(("_respond_42","load_fidl_project","FidlFile","FidlTypeCollection",
                                            "FidlInterface","FidlVersion","FidlAnnotation","FidlAttribute","FidlStructure",
                                            "FidlVariableDeclaration","FidlTypeDef","FidlMethod","FidlEnumeration",
                                            "FidlEnumValue","FidlImportModel","FidlImportNamespace","FidlPackage")):
        fail("native",f"the pinned module now exports {sorted(franca_idl.__all__)} rather than the reviewed seventeen names")
    if int(franca_idl._respond_42())!=42:
        fail("native","the self-test helper the pinned module still exports no longer answers forty-two")
    if len(f.interfaces)!=1 or f.interfaces[0].name!="Observation":
        fail("native",f"the reviewed interface no longer arrives alone and named Observation; the file reports {[x.name for x in f.interfaces]}")
    if f.package.path!=["oaif","review"]:
        fail("native",f"the dotted package name now splits into {f.package.path} rather than the two segments oaif and review")
    if f.namespaces or f.import_models:
        fail("native",f"a source that declares no imports now reports {len(f.namespaces)} namespaces and {len(f.import_models)} imported models")
    if f.file_path is not None:
        fail("native",f"a source read from text still records a file path: {f.file_path!r}")
    iface=f.interfaces[0]
    if [(a.name,a.contents) for a in iface.annotations]!=[("description"," one synthetic uint32 observation ")]:
        fail("native",f"the annotation block now reads {[(a.name,a.contents) for a in iface.annotations]}; the measured model keeps the spaces around the content text")
    ver=iface.version
    if ver is None or ver.major!=n or ver.minor!=n:
        fail("native",f"the observation does not round-trip through the version block, which reports {None if ver is None else (ver.major,ver.minor)}")
    if type(ver.major) is not int or type(ver.minor) is not int:
        fail("native",f"the version fields now answer {type(ver.major).__name__} and {type(ver.minor).__name__} rather than integers")
    if [a.name for a in iface.attributes]!=["value","values","nested"]:
        fail("native",f"the attribute names now read {[a.name for a in iface.attributes]}")
    if [a.type_name for a in iface.attributes]!=["UInt32","UInt32[]","oaif.review.Observation"]:
        fail("native",f"the attribute types now read {[a.type_name for a in iface.attributes]}")
    if hasattr(iface.attributes[1],"is_array"):
        fail("native","an attribute now carries an array flag; the measured model keeps inline brackets inside the attribute type-name text alone")
    if [(t.name,t.type_name,t.is_array) for t in iface.typedefs]!=[("counterType","UInt32",False),("counterArray","UInt32",True)]:
        fail("native",f"the typedefs now read {[(t.name,t.type_name,t.is_array) for t in iface.typedefs]}; the measured model moves the inline brackets into the flag and keeps the bare type name")
    if [s.name for s in iface.structures]!=["sample"]:
        fail("native",f"the interface now holds the structures {[s.name for s in iface.structures]}")
    if [(c.name,c.type_name,c.is_array) for c in iface.structures[0].contents]!=[("counter","UInt32",False),("available","Boolean",False)]:
        fail("native",f"the structure members now read {[(c.name,c.type_name,c.is_array) for c in iface.structures[0].contents]}")
    if len(iface.methods)!=1 or iface.methods[0].name!="read":
        fail("native",f"the reviewed method no longer arrives alone and named read; the interface reports {[m.name for m in iface.methods]}")
    method=iface.methods[0]
    if [(p.name,p.type_name,p.is_array) for p in method.input_parameters]!=[("request","UInt32",False)]:
        fail("native",f"the input parameters now read {[(p.name,p.type_name,p.is_array) for p in method.input_parameters]}")
    if [(p.name,p.type_name,p.is_array) for p in method.output_parameters]!=[("value","UInt32",False),("state","availability",False)]:
        fail("native",f"the output parameters now read {[(p.name,p.type_name,p.is_array) for p in method.output_parameters]}")
    if [e.name for e in iface.enumerations]!=["availability"]:
        fail("native",f"the enumeration names now read {[e.name for e in iface.enumerations]}")
    values={v.name:v.value for v in iface.enumerations[0].values}
    if list(values)!=["DECIMAL","HEXIMAL","BINARY","UNSPECIFIED"]:
        fail("native",f"the enumeration members now read {list(values)} rather than the four reviewed names")
    if values["DECIMAL"]!=n or values["HEXIMAL"]!=n or values["BINARY"]!=n:
        fail("native",f"the three literal spellings of the observation no longer agree: {values}")
    if values["UNSPECIFIED"] is not None:
        fail("native",f"an enumeration member written without a value now reports {values['UNSPECIFIED']}; the measured model leaves it unset rather than counting from the member before it")
    if type(values["DECIMAL"]) is not int:
        fail("native",f"an enumeration literal now answers {type(values['DECIMAL']).__name__} rather than an integer")
    if len(f.type_collections)!=1:
        fail("native",f"the file now holds {len(f.type_collections)} type collections")
    coll=f.type_collections[0]
    if coll.name!="support" or coll.version is None or coll.version.major!=n or coll.version.minor!=n:
        fail("native",f"the support type collection no longer carries the observation in its version block: {coll.name}, {None if coll.version is None else (coll.version.major,coll.version.minor)}")
    if [(t.name,t.type_name) for t in coll.typedefs]!=[("label","String")]:
        fail("native",f"the type collection typedefs now read {[(t.name,t.type_name) for t in coll.typedefs]}")
    rendered=str(iface)
    if 'name: "Observation"' not in rendered or 'type_name: "UInt32[]"' not in rendered:
        fail("native","the debug text of the parsed interface no longer names it or no longer spells the inline-array attribute type it carries")
    if [a for a in dir(iface) if not a.startswith("_")]!=["annotations","attributes","enumerations","methods","name","structures","typedefs","version"]:
        fail("native",f"the parsed interface now exposes {[a for a in dir(iface) if not a.startswith('_')]} rather than the eight reviewed readers")
    if not _refused(lambda: setattr(iface,"name","altered"),"franca_idl"):
        fail("native","a parsed interface accepted a rewritten name; the measured model hands out read-only views of the parse")
    frozen=None
    try:
        setattr(iface,"name","altered")
    except AttributeError as err:
        frozen=str(err)
    if frozen!="attribute 'name' of 'franca_idl.FidlInterface' objects is not writable":
        fail("native",f"writing through a parsed interface now reports {frozen!r} rather than the reviewed refusal")
    wrong=None
    try:
        FidlFile.new_from_string(5)
    except TypeError as err:
        wrong=str(err)
    if wrong!="argument 'file_string': 'int' object cannot be converted to 'PyString'":
        fail("native",f"a source handed over as a number now reports {wrong!r} rather than the reviewed conversion refusal")
    if _franca_first(_franca_read(""))!='refused as ValueError: Could not parse source string: ""':
        fail("native",f"an empty source is now answered with {_franca_first(_franca_read(''))!r}")
    for label,src in (("a version block holding only a major","interface V { version { major "+dec+" } }"),
                      ("a version block holding only a minor","interface V { version { minor "+dec+" } }"),
                      ("a version block written minor first","interface V { version { minor 1 major 2 } }"),
                      ("an empty version block","interface V { version { } }"),
                      ("a version written in hexadecimal","interface V { version { major 0x10 minor 0 } }"),
                      ("a version written with a leading plus","interface V { version { major +7 minor 1 } }"),
                      ("the lower-case type collection keyword","typecollection T { }"),
                      ("a broadcast member","interface A { broadcast B { out UInt32 x } }"),
                      ("a field member","interface A { field UInt32 x }"),
                      ("a delegate member","interface A { delegate UInt32 x }"),
                      ("an interface extension","interface A { } interface B extends A { }"),
                      ("a fire-and-forget method","interface A { method m { fireandforget { UInt32 x } } }"),
                      ("a version block inside a structure","interface A { struct S { version { major 1 minor 0 } UInt32 x } }"),
                      ("a semicolon after a block","interface A { };"),
                      ("an unclosed block","interface A { "),
                      ("a name starting with a digit","interface 1A { }"),
                      ("an attribute without a name","interface A { attribute UInt32 }"),
                      ("an output block written before the input block","interface A { method m { out { UInt32 b } in { UInt32 a } } }"),
                      ("an import written after an interface",'interface A { }\nimport model "x.fidl"'),
                      ("an import list separated by commas",'import T,U from "x/y.fidl"\ninterface A { }'),
                      ("an unquoted imported model","import model x.fidl\ninterface A { }"),
                      ("an annotation block without a colon","<** @desc **>\ninterface A { }"),
                      ("a marker-style annotation","@md\nhello\ninterface A { }")):
        if not isinstance(_franca_read("package p\n"+src),str):
            fail("native",f"the pinned parser now accepts {label}, which was measured as outside the reviewed subset")
    if not isinstance(_franca_read("interface NoPackage { }"),str):
        fail("native","a source with no package declaration now parses; the measured grammar requires the package line before any block")
    lower=_franca_read("package p\ntypeCollection T { version { major "+dec+" minor "+dec+" } }")
    if isinstance(lower,str) or lower.type_collections[0].name!="T":
        fail("native",f"the camel-cased type collection spelling no longer parses to a named collection: {_franca_first(lower)}")
    noname=_franca_first(_franca_read("package p\ntypeCollection { }"))
    if noname.splitlines()[0]!="refused as ValueError: The Type collection requires a name":
        fail("native",f"a nameless type collection now reports {noname.splitlines()[0]!r} rather than the reviewed refusal")
    if noname.splitlines()[1:3]!=["package p","typeCollection { }"]:
        fail("native",f"the nameless-collection refusal no longer goes on to echo the offending source: {noname.splitlines()[1:3]!r}")
    echoed=_franca_first(_franca_read("package p\ninterface A { };"))
    if echoed!='refused as ValueError: Could not parse source string: "package p\\ninterface A { };"':
        fail("native",f"the grammar refusal no longer quotes the whole source on a single line with the newlines escaped: {echoed!r}")
    for label,major,expected in (("one past the uint32 ceiling",str(2**32),0),
                                 ("six past the uint32 ceiling",str(2**32+6),6),
                                 ("the widest unsigned sixty-four-bit value",str(2**64-1),2**32-1)):
        over=_franca_read("package p\ninterface V { version { major "+major+" minor 0 } }")
        if isinstance(over,str):
            fail("native",f"a version written as {label} is now refused ({over}) rather than narrowed to the stored width")
        if over.interfaces[0].version.major!=expected:
            fail("native",f"a version written as {label} now reads back as {over.interfaces[0].version.major} rather than the measured {expected}")
    overflow=None
    try:
        FidlFile.new_from_string("package p\ninterface V { version { major "+str(2**64)+" minor 0 } }")
    except Exception as err:
        overflow=f"{type(err).__name__}: {err}"
    if overflow!=f"ValueError: Could not convert '{2**64}' to an Integer.":
        fail("native",f"a version wider than sixty-four bits now reports {overflow!r} rather than the reviewed conversion refusal")
    padded=_franca_read("package p\ninterface V { version { major 0000012 minor 0000034 } }")
    if isinstance(padded,str) or (padded.interfaces[0].version.major,padded.interfaces[0].version.minor)!=(12,34):
        fail("native",f"zero-padded version digits now read {_franca_first(padded)} rather than twelve and thirty-four")
    widest=_franca_read("package p\ninterface E { enumeration S { A = 0xFFFFFFFFFFFFFFFF } }")
    if isinstance(widest,str) or widest.interfaces[0].enumerations[0].values[0].value!=2**64-1:
        fail("native",f"the widest enumeration literal now reads {_franca_first(widest)} rather than the full unsigned sixty-four-bit maximum the measured field holds")
    for lit in (str(2**64),"1.5","1e3","-1","0x1FFFFFFFFFFFFFFFF",
                "0b10000000000000000000000000000000000000000000000000000000000000000"):
        refused=_franca_first(_franca_read("package p\ninterface E { enumeration S { A = "+lit+" } }"))
        if refused!="refused as ValueError: Could not convert '"+lit+"' to an Integer.":
            fail("native",f"an enumeration written {lit} now reports {refused!r} rather than the reviewed conversion refusal")
    oddcase=_franca_read("package p\ninterface E { enumeration S { A = 0XFF } }")
    if isinstance(oddcase,str):
        fail("native",f"an enumeration written with a capital hexadecimal marker is now refused ({oddcase}); the measured parser accepts it and loses the value")
    split=[(v.name,v.value) for v in oddcase.interfaces[0].enumerations[0].values]
    if split!=[("A",0),("XFF",None)]:
        fail("native",f"the capital hexadecimal marker now reads back as {split} rather than the measured zero plus a phantom member named XFF holding nothing")
    badhex=_franca_read("package p\ninterface E { enumeration S { A = 0xZZ } }")
    if isinstance(badhex,str) or [(v.name,v.value) for v in badhex.interfaces[0].enumerations[0].values]!=[("A",0),("xZZ",None)]:
        fail("native",f"an unreadable hexadecimal literal now reads {_franca_first(badhex)} rather than the measured zero plus a phantom member holding nothing")
    dotted=_franca_read("package p\ninterface A { attribute NoSuchType x }")
    if isinstance(dotted,str) or dotted.interfaces[0].attributes[0].type_name!="NoSuchType":
        fail("native","an attribute whose type is declared nowhere is now refused; the measured parser records the name without resolving it")
    commented=_franca_read("package p\ninterface A { // line\n/* block */ attribute UInt32 x }")
    if isinstance(commented,str) or [(a.name,a.type_name) for a in commented.interfaces[0].attributes]!=[("x","UInt32")]:
        fail("native",f"the comment forms the reviewed parser skipped now read {_franca_first(commented)}")
    named=_franca_read("package p\ninterface A1_b { }")
    if isinstance(named,str) or named.interfaces[0].name!="A1_b":
        fail("native",f"a name holding digits and an underscore now reads {_franca_first(named)}")
    bare=_franca_read("package p\ninterface A { method m { } }")
    if isinstance(bare,str) or (len(bare.interfaces[0].methods[0].input_parameters),len(bare.interfaces[0].methods[0].output_parameters))!=(0,0):
        fail("native",f"a method with no parameter blocks now reads {_franca_first(bare)} rather than two empty lists")
    half=_franca_read("package p\ninterface A { method m { in { UInt32[] a } } }")
    if isinstance(half,str):
        fail("native",f"an input-only method holding an inline array is now refused: {half}")
    param=half.interfaces[0].methods[0]
    if [(p.name,p.type_name,p.is_array) for p in param.input_parameters]!=[("a","UInt32",True)] or param.output_parameters!=[]:
        fail("native",f"the input-only method now reads {[(p.name,p.type_name,p.is_array) for p in param.input_parameters]} and {param.output_parameters}")
    modelled=_franca_read('package p\nimport model "x/y.fidl"\ninterface A { }')
    if isinstance(modelled,str) or [str(m.file_path) for m in modelled.import_models]!=["x/y.fidl"]:
        fail("native",f"the imported model path now reads {_franca_first(modelled)} rather than the quoted path the source gave")
    scoped=_franca_read('package p\nimport T.* from "x/y.fidl"\ninterface A { }')
    if isinstance(scoped,str) or [(str(ns.from_),ns.imports,ns.wildcard) for ns in scoped.namespaces]!=[("x/y.fidl",["T"],True)]:
        fail("native",f"the wildcard import now reads {_franca_first(scoped)} rather than the measured source path, one name and the wildcard flag")
    for label,src,first in (("two interfaces of one name","interface A { }\ninterface A { }","refused as ValueError: The Interface: 'TODO' already exists!"),
                            ("two attributes of one name","interface A { attribute UInt32 x\nattribute UInt32 x }","refused as ValueError: The attribute: 'TODO' already exists."),
                            ("two typedefs of one name","interface A { typedef T is UInt32\ntypedef T is UInt16 }","refused as ValueError: The typedef: 'TODO' already exists."),
                            ("two enumerations of one name","interface A { enumeration E { A }\nenumeration E { B } }","refused as ValueError: The Enumeration: 'TODO' already exists."),
                            ("two members of one name in one enumeration","interface A { enumeration E { A = 1\nA = 2 } }","refused as ValueError: The Enum Value: 'TODO' already exists."),
                            ("two methods of one name","interface A { method m { }\nmethod m { } }","refused as ValueError: The Method: 'TODO' already exists.")):
        outcome=_franca_first(_franca_read("package p\n"+src))
        if not outcome.startswith(first):
            fail("native",f"{label} now reports {outcome.splitlines()[0]!r} rather than the reviewed placeholder text {first!r}")
    method_dump=_franca_first(_franca_read("package p\ninterface A { method m { }\nmethod m { } }"))
    if method_dump.splitlines()[1:2]!=["First Struct"]:
        fail("native",f"the duplicate-method refusal now opens its dump with {method_dump.splitlines()[1:2]}; the measured text labels the method dumps as structures")
    attribute_dump=_franca_first(_franca_read("package p\ninterface A { attribute UInt32 x\nattribute UInt32 x }"))
    if "type_n:" not in attribute_dump:
        fail("native","the duplicate-attribute dump no longer spells the attribute type field by its internal name, which the parsed reader does not use")
    with tempfile.TemporaryDirectory() as td:
        hold=Path(td)
        written=hold/"observation.fidl"
        written.write_text(_franca_text(n),encoding="utf-8")
        (hold/"loose.txt").write_text("package loose\ninterface NotFranca { }",encoding="utf-8")
        bypath=_franca_open(written)
        if isinstance(bypath,str):
            fail("native",f"the review file written for this observation no longer parses by path: {bypath}")
        if bypath.file_path!=str(written):
            fail("native",f"the file parsed by path reports {bypath.file_path!r} rather than the path it was given")
        if bypath.interfaces[0].version.major!=n or bypath.import_models:
            fail("native","the parse by path and the parse from text no longer carry the same observation")
        if [Path(x.file_path).name for x in load_fidl_project(str(hold))]!=["observation.fidl"]:
            fail("native",f"the project scan of the review directory now returns {[Path(x.file_path).name for x in load_fidl_project(str(hold))]} rather than the single Franca source in it")
        loose=_franca_open(hold/"loose.txt")
        if isinstance(loose,str) or [x.name for x in loose.interfaces]!=["NotFranca"]:
            fail("native",f"a source named outside the extension the project scan filters on now reads {_franca_first(loose)}")
        missing=_franca_first(_franca_open(hold/"missing.fidl"))
        if 'Could not read file: Os { code: 2, kind: NotFound' not in missing:
            fail("native",f"a missing source file now reports {missing!r} rather than the operating-system not-found text the measured parser carries")
        directory=_franca_first(_franca_open(hold))
        if 'Could not read file: Os { code: 21, kind: IsADirectory' not in directory:
            fail("native",f"a directory handed to the file constructor now reports {directory!r} rather than the measured is-a-directory refusal")
        broken=hold/"broken.fidl"
        broken.write_text("this is not franca",encoding="utf-8")
        scan=None
        try:
            scan=f"accepted as {len(load_fidl_project(str(hold)))} files"
        except Exception as err:
            scan=f"refused as {type(err).__name__}: {err}"
        if scan!=f'refused as ValueError: Could not parse file: "{broken}"':
            fail("native",f"a project holding one unparseable source now answers {scan!r}; the measured scan abandons the whole directory")
        absent=load_fidl_project(str(hold/"nowhere"))
        if absent!=[]:
            fail("native",f"scanning a directory that does not exist now returns {len(absent)} files; the measured scan answers with an empty list rather than a refusal")

def franca_idl_u32(contract,p,value):
    """Carry one observation through the pinned Franca IDL parser: version block, members, literals and refusals."""
    return _exchange_slice(contract,p,value,"franca_idl_u32")


# The OSI slice introduces no new dependency: it uses the pinned grpcio-tools compiler and protobuf
# runtime that requirements-verification.txt already carries. The schema text below is
# repository-authored and is NOT the published ASAM OSI schema, so these checks show shaped data
# being encoded, dissected and re-rendered through a pinned protobuf model, and they are not evidence
# of ASAM OSI conformance. Everything is in-process: no socket, peer or simulator is contacted.

_OSI_TOOLS = "1.86.1"
_OSI_PROTOBUF = "7.37.1"

OSI_MINIMUM_PROTO = (
    'syntax = "proto2";\n'
    "package oaif.osi.minimum;\n"
    "\n"
    "message Timestamp { optional int64 sec = 1; optional uint32 nanosec = 2; }\n"
    "\n"
    "message Header {\n"
    "  optional Timestamp timestamp = 1;\n"
    '  optional string version = 2;\n'
    "  optional int32 revision = 3;\n"
    "}\n"
    "\n"
    "message Identifier { optional string name = 1; optional uint32 value = 2; }\n"
    "\n"
    "message Vector3d { optional double x = 1; optional double y = 2; optional double z = 3; }\n"
    "\n"
    "message MountingPosition { optional Vector3d position = 1; optional Vector3d orientation = 2; }\n"
    "\n"
    "message TrafficParticipantVirtual {\n"
    "  optional Identifier id = 1;\n"
    "  optional Vector3d position = 2;\n"
    "  optional double linear_velocity = 3;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "message LaneBoundary { repeated Vector3d position = 1; }\n"
    "\n"
    "message StationaryObject { optional Identifier id = 1; optional Vector3d position = 2; }\n"
    "\n"
    "message GroundTruth {\n"
    "  optional Header header = 1;\n"
    "  repeated TrafficParticipantVirtual traffic_participant = 2;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "extend GroundTruth { repeated LaneBoundary lane_boundary = 1001; }\n"
    "\n"
    "extend TrafficParticipantVirtual { optional StationaryObject host_reference = 1002; }\n"
    "\n"
    "message Detection {\n"
    "  optional Identifier id = 1;\n"
    "  optional Vector3d position = 2;\n"
    "  optional double range = 3;\n"
    "  oneof classification { uint32 moving_object = 4; string generic_object = 5; }\n"
    "}\n"
    "\n"
    "message SensorView {\n"
    "  optional Header header = 1;\n"
    "  optional Identifier id = 2;\n"
    "  optional MountingPosition mounting_position = 3;\n"
    "  repeated TrafficParticipantVirtual traffic_participant = 4;\n"
    "  optional uint64 cycle_count = 5;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "message SensorData {\n"
    "  optional Header header = 1;\n"
    "  optional uint64 cycle_count = 2;\n"
    "  optional Identifier sensor_id = 3;\n"
    "  repeated Detection detection = 4;\n"
    "  required string sensor_type = 5;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
)


def _osi_models_pinned():
    """Refuse any compiler or runtime other than the pinned protobuf pair."""
    import importlib.metadata as metadata
    tools = metadata.version("grpcio-tools")
    if tools != _OSI_TOOLS:
        fail("native", f"grpcio-tools {_OSI_TOOLS} is the pinned schema compiler, found {tools}")
    runtime = metadata.version("protobuf")
    if runtime != _OSI_PROTOBUF:
        fail("native", f"protobuf {_OSI_PROTOBUF} is the pinned message runtime, found {runtime}")
    from google.protobuf.internal import api_implementation
    if api_implementation.Type() != "upb":
        fail("native", f"the pinned runtime reports the {api_implementation.Type()} implementation rather than the measured upb one")


def _osi_sensor_view_exchange(n):
    """Carry one observation through the pinned protobuf compiler, message model and JSON and text renderers."""
    import sys
    import tempfile
    from pathlib import Path
    _osi_models_pinned()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "osi_minimum.proto").write_text(OSI_MINIMUM_PROTO, encoding="utf-8")
        from grpc_tools import protoc
        if protoc.main(["oaif", "-I", str(root), "--python_out=" + str(root),
                        str(root / "osi_minimum.proto")]) != 0:
            fail("native", "the pinned compiler refused the repository-authored simulation-interface description")
        if sorted(p.name for p in root.iterdir()) != ["osi_minimum.proto", "osi_minimum_pb2.py"]:
            fail("native", f"the compiler left {sorted(p.name for p in root.iterdir())} in the working directory rather than the description and one generated module")
        sys.path.insert(0, str(root))
        try:
            import osi_minimum_pb2 as osi
            file = osi.DESCRIPTOR
            if file.package != "oaif.osi.minimum" or file.name != "osi_minimum.proto":
                fail("native", f"the compiled description reports package {file.package!r} and file name {file.name!r} rather than the reviewed ones")
            if sorted(file.message_types_by_name) != ["Detection", "GroundTruth", "Header", "Identifier",
                                                     "LaneBoundary", "MountingPosition", "SensorData",
                                                     "SensorView", "StationaryObject",
                                                     "Timestamp", "TrafficParticipantVirtual", "Vector3d"]:
                fail("native", f"the description compiles to {sorted(file.message_types_by_name)} rather than the twelve reviewed messages")
            if sorted(file.extensions_by_name) != ["host_reference", "lane_boundary"]:
                fail("native", f"the description publishes {sorted(file.extensions_by_name)} rather than the two reviewed extensions")
            if len(file.services_by_name) != 0 or len(file.dependencies) != 0 or len(file.serialized_pb) != 1685:
                fail("native", f"the compiled description carries {len(file.services_by_name)} services, {len(file.dependencies)} imports and {len(file.serialized_pb)} descriptor bytes rather than none, none and sixteen hundred eighty-five")
            if [x.name for x in osi.SensorData.DESCRIPTOR.fields] != ["header", "cycle_count", "sensor_id", "detection", "sensor_type"]:
                fail("native", f"the sensor-data message exposes {[x.name for x in osi.SensorData.DESCRIPTOR.fields]} rather than the reviewed five fields in declaration order")
            if [(x.name, x.number) for x in osi.SensorView.DESCRIPTOR.fields] != [("header", 1), ("id", 2), ("mounting_position", 3), ("traffic_participant", 4), ("cycle_count", 5)]:
                fail("native", f"the sensor view exposes {[(x.name, x.number) for x in osi.SensorView.DESCRIPTOR.fields]} rather than the reviewed numbers")
            cycle = osi.SensorData.DESCRIPTOR.fields_by_name["cycle_count"]
            if (cycle.full_name, cycle.json_name, cycle.number, cycle.type, cycle.cpp_type) != ("oaif.osi.minimum.SensorData.cycle_count", "cycleCount", 2, cycle.TYPE_UINT64, cycle.CPPTYPE_UINT64):
                fail("native", f"the cycle field descriptor reads {(cycle.full_name, cycle.json_name, cycle.number, cycle.type, cycle.cpp_type)} rather than the reviewed sixty-four-bit unsigned number rendered in camel case")
            if (cycle.has_default_value, cycle.default_value, cycle.is_repeated, cycle.is_required, cycle.message_type, cycle.enum_type) != (False, 0, False, False, None, None):
                fail("native", f"the cycle field reports default {(cycle.has_default_value, cycle.default_value)} and repetition {cycle.is_repeated}; a proto2 optional scalar carries no declared default yet answers zero")
            required = osi.SensorData.DESCRIPTOR.fields_by_name["sensor_type"]
            if (required.type, required.is_required, required.has_presence) != (required.TYPE_STRING, True, True):
                fail("native", f"the sensor-type field reads {(required.type, required.is_required, required.has_presence)} rather than a required string with presence")
            if hasattr(required, "label"):
                fail("native", "the pinned descriptor regained a label attribute; the measured runtime dropped it and keeps is_required and is_repeated instead")
            if osi.SensorData.DESCRIPTOR.fields_by_name["detection"].message_type.name != "Detection":
                fail("native", "the detection field no longer names its message type")
            if hasattr(file, "extension_ranges"):
                fail("native", "the pinned file descriptor regained an extension_ranges attribute; the measured runtime publishes the open number blocks only on the message descriptors")
            if [tuple(r) for r in osi.SensorData.DESCRIPTOR.extension_ranges] != [(1000, 2000)]:
                fail("native", f"the sensor-data extension range reads {[tuple(r) for r in osi.SensorData.DESCRIPTOR.extension_ranges]} rather than the reviewed open number block reported with an exclusive upper bound")
            if hasattr(osi.SensorData.DESCRIPTOR.extension_ranges[0], "start"):
                fail("native", "the extension range regained named bounds; the measured runtime yields plain integer pairs")
            if [tuple(r) for r in osi.GroundTruth.DESCRIPTOR.extension_ranges] != [(1000, 2000)]:
                fail("native", f"the ground-truth extension range reads {[tuple(r) for r in osi.GroundTruth.DESCRIPTOR.extension_ranges]}")
            if hasattr(osi.SensorData, "ByteSizeLong") or not hasattr(osi.SensorData(), "ByteSize"):
                fail("native", "the pinned message class no longer offers only the ByteSize helper; the measured runtime removed ByteSizeLong")
            payload = osi.SensorData()
            payload.sensor_type = "oaif.minimum.radar"
            payload.cycle_count = n
            if payload.ByteSize() != len(payload.SerializeToString()):
                fail("native", f"the size helper says {payload.ByteSize()} while the encoding is {len(payload.SerializeToString())} octets long")
            if payload.IsInitialized() is not True or payload.FindInitializationErrors() != []:
                fail("native", "a sensor record with its required field set is not reported as initialised")
            blob = payload.SerializeToString()
            width = 1 + (1 if n >= 128 else 0) + (1 if n >= 16384 else 0) + (1 if n >= 2097152 else 0) + (1 if n >= 268435456 else 0)
            if len(blob) != 1 + width + 2 + 18:
                fail("native", f"the record encodes to {len(blob)} octets rather than one tag, {width} continuation octets, a two-octet string header and eighteen name octets")
            if blob[0] != 16 or blob[1 + width] != 42 or blob[2 + width] != 18 or blob[3 + width:] != b"oaif.minimum.radar":
                fail("native", f"the record is {blob.hex()}; the reviewed layout is tag sixteen for field two, the observation as a base-one-twenty-eight varint, tag forty-two and length eighteen for the sensor type")
            if osi.SensorData.FromString(blob).cycle_count != n:
                fail("native", "the observation does not come back from the encoding the model produced")
            if osi.SensorData.FromString(blob) != payload:
                fail("native", "the dissected record does not compare equal to the record that was encoded")
            bare = osi.SensorData()
            refused = "accepted"
            try:
                refused = f"accepted as {bare.SerializeToString().hex()}"
            except Exception as err:
                refused = f"{type(err).__name__}: {err}"
            if refused != "EncodeError: Message oaif.osi.minimum.SensorData is missing required fields: sensor_type":
                fail("native", f"a record without its required field now reports {refused!r}; the reviewed runtime raises its own error naming the message and the field")
            if bare.FindInitializationErrors() != ["sensor_type"] or bare.IsInitialized() is not False:
                fail("native", f"an empty record reports {(bare.FindInitializationErrors(), bare.IsInitialized())} rather than the missing field and an uninitialised state")
            zeroed = osi.SensorData(sensor_type="x", cycle_count=0)
            if zeroed.SerializeToString() != b"\x10\x00\x2a\x01x":
                fail("native", f"a cycle count set to zero encodes to {zeroed.SerializeToString().hex()}; the reviewed description keeps an explicitly present zero rather than eliding it")
            if not zeroed.HasField("cycle_count"):
                fail("native", "an explicitly zero cycle count lost its presence")
            absent = osi.SensorData()
            if absent.HasField("cycle_count") or absent.cycle_count != 0 or absent.sensor_type != "":
                fail("native", f"an unset field answers {(absent.HasField('cycle_count'), absent.cycle_count, absent.sensor_type)} rather than absence, zero and an empty string")
            if osi.Detection().range != 0.0 or osi.Timestamp().nanosec != 0:
                fail("native", "an unset double or unsigned scalar no longer answers zero")
            wide = osi.SensorData(sensor_type="x", cycle_count=2 ** 64 - 1)
            if len(wide.SerializeToString()) != 1 + 10 + 2 + 1:
                fail("native", f"a full-width unsigned value encodes to {len(wide.SerializeToString())} octets rather than the reviewed eleven plus three")
            over = "accepted"
            try:
                over = f"accepted as {osi.SensorData(sensor_type='x', cycle_count=2 ** 64).cycle_count}"
            except ValueError as err:
                over = f"refused as {err}"
            if over != "refused as Value out of range: 18446744073709551616":
                fail("native", f"a value one past the unsigned ceiling now reports {over!r}")
            negative = "accepted"
            try:
                negative = f"accepted as {osi.Identifier(value=-1).value}"
            except ValueError as err:
                negative = f"refused as {err}"
            if negative != "refused as Value out of range: -1":
                fail("native", f"a negative unsigned value now reports {negative!r}")
            textual = "accepted"
            try:
                textual = f"accepted as {osi.Timestamp(sec='abc').sec!r}"
            except TypeError as err:
                textual = f"refused as {err}"
            if textual != "refused as 'str' object cannot be interpreted as an integer":
                fail("native", f"a string in an integer field now reports {textual!r}")
            unknown_kw = "accepted"
            try:
                unknown_kw = f"accepted as {osi.SensorData(sensor_type='x', nope=1)!r}"
            except ValueError as err:
                unknown_kw = f"refused as {err}"
            if unknown_kw != 'refused as Protocol message SensorData has no "nope" field.':
                fail("native", f"an unknown constructor keyword now reports {unknown_kw!r}")
            ragged = b"\x10" + b"\xff\xff"
            corrupt = "accepted"
            try:
                corrupt = f"accepted as {osi.SensorData.FromString(ragged).cycle_count}"
            except Exception as err:
                corrupt = f"refused as {type(err).__name__}: {err}"
            if corrupt != "refused as DecodeError: Error parsing message with type 'oaif.osi.minimum.SensorData': Wire format was corrupt":
                fail("native", f"a truncated varint now reports {corrupt!r}")
            truncated = osi.SensorData()
            truncated.ParseFromString(b"\x08" + b"\xff\xff\xff\xff\x0f")
            if (truncated.cycle_count, truncated.IsInitialized()) != (0, False):
                fail("native", f"field one, which the record does not declare, parsed to {(truncated.cycle_count, truncated.IsInitialized())}; the reviewed model ignores the stray tag and stays uninitialised")
            host = osi.SensorData(sensor_type="x", cycle_count=n)
            host.MergeFromString(b"\xf0\x07\x2a")
            kept = host.SerializeToString()
            plain = osi.SensorData(sensor_type="x", cycle_count=n).SerializeToString()
            if kept == plain or not kept.endswith(b"\xf0\x07\x2a"):
                fail("native", f"the record with the stray tag pair is {kept.hex()} rather than the reviewed encoding {plain.hex()} carrying the undeclared octets through")
            if host.cycle_count != n:
                fail("native", "carrying an undeclared tag discarded the observation")
            accessor = "accepted"
            try:
                accessor = f"accepted as {bytes(host.UnknownFields()).hex()}"
            except NotImplementedError as err:
                accessor = f"refused as {err}"
            if accessor != "refused as unknown field accessor":
                fail("native", f"the unknown-field accessor now reports {accessor!r}; the measured runtime keeps the octets but refuses to show them")
            if host.DiscardUnknownFields() is not None:
                fail("native", f"discarding the undeclared octets now returns {host.DiscardUnknownFields()!r}")
            if host.SerializeToString() != plain:
                fail("native", f"after the discard the record is {host.SerializeToString().hex()} rather than {plain.hex()}")
            view = osi.SensorView()
            view.id.name = "oaif-sensor"
            view.id.value = 7
            view.cycle_count = n
            view.mounting_position.position.x = 1.5
            view.mounting_position.position.y = float(n)
            first = view.traffic_participant.add()
            first.id.value = 1
            first.position.z = 2.25
            second = view.traffic_participant.add()
            second.id.value = 2
            if len(view.traffic_participant) != 2 or [p.id.value for p in view.traffic_participant] != [1, 2]:
                fail("native", f"the participant list holds {[p.id.value for p in view.traffic_participant]} rather than the two reviewed entries in order")
            if not view.mounting_position.HasField("position") or not view.HasField("mounting_position"):
                fail("native", "a nested position set through a dotted path did not mark its parents present")
            if view.mounting_position.position.y != float(n) or int(view.mounting_position.position.y) != n:
                fail("native", f"the observation did not survive the sixty-four-bit float path ({view.mounting_position.position.y!r})")
            copy = osi.SensorView()
            copy.CopyFrom(view)
            if copy != view or copy.SerializeToString() != view.SerializeToString():
                fail("native", "the copied view neither compares equal nor re-encodes to the same octets")
            copy.ClearField("mounting_position")
            if copy.HasField("mounting_position") or not copy.HasField("id") or copy.cycle_count != n:
                fail("native", f"clearing the mounting position left {copy.HasField('mounting_position')}, {copy.HasField('id')} and {copy.cycle_count}")
            view.traffic_participant.remove(second)
            if len(view.traffic_participant) != 1:
                fail("native", f"removing the last participant left {len(view.traffic_participant)}")
            view.traffic_participant[0].SetInParent()
            assignment = "accepted"
            try:
                view.traffic_participant = [osi.TrafficParticipantVirtual()]
            except AttributeError as err:
                assignment = f"refused as {err}"
            if assignment != 'refused as Assignment not allowed to map, or repeated field "traffic_participant" in protocol message object.':
                fail("native", f"assigning a list to a repeated field now reports {assignment!r}")
            duplicating = osi.SensorData(sensor_type="x", cycle_count=n)
            if duplicating.SerializeToString(deterministic=True) != duplicating.SerializeToString():
                fail("native", "the deterministic flag changed the encoding of a single-scalar record")
            merged = osi.SensorData.FromString(blob)
            merged.MergeFrom(osi.SensorData(sensor_type="y", cycle_count=127))
            if (merged.cycle_count, merged.sensor_type) != (127, "y"):
                fail("native", f"merging a second record produced {(merged.cycle_count, merged.sensor_type)} rather than overwriting both scalars")
            if merged.MergeFromString(b"") != 0 or merged.cycle_count != 127:
                fail("native", "an empty merge no longer reports zero octets consumed and leaves the record alone")
            one = osi.Detection()
            one.range = 12.5
            one.moving_object = 3
            if one.WhichOneof("classification") != "moving_object":
                fail("native", f"the choice reports {one.WhichOneof('classification')}")
            one.generic_object = "g"
            if one.WhichOneof("classification") != "generic_object" or one.HasField("moving_object"):
                fail("native", f"setting the alternative member left {(one.WhichOneof('classification'), one.HasField('moving_object'))} rather than clearing the first")
            if osi.Detection().WhichOneof("classification") is not None:
                fail("native", "an untouched choice reports a member")
            if hasattr(one, "ClearOneof"):
                fail("native", "the message regained a ClearOneof helper that the measured runtime does not publish")
            if [o.name for o in osi.Detection.DESCRIPTOR.oneofs] != ["classification"] or [x.name for x in osi.Detection.DESCRIPTOR.oneofs[0].fields] != ["moving_object", "generic_object"]:
                fail("native", f"the choice group reports {[o.name for o in osi.Detection.DESCRIPTOR.oneofs]} with {[x.name for x in osi.Detection.DESCRIPTOR.oneofs[0].fields]}")
            truth = osi.GroundTruth()
            truth.header.timestamp.sec = 1700000000
            truth.header.timestamp.nanosec = 500
            lane = truth.Extensions[osi.lane_boundary].add()
            lane.position.add().x = 4.5
            if len(truth.Extensions[osi.lane_boundary]) != 1 or truth.Extensions[osi.lane_boundary][0].position[0].x != 4.5:
                fail("native", "the reviewed repeated extension did not accept and hold a boundary")
            read_back = osi.GroundTruth.FromString(truth.SerializeToString())
            if len(read_back.Extensions[osi.lane_boundary]) != 1 or read_back.Extensions[osi.lane_boundary][0].position[0].x != 4.5:
                fail("native", "the extension vanished on the wire; the measured runtime carries it through the declared open number block")
            if (osi.lane_boundary.number, osi.lane_boundary.containing_type.name, osi.lane_boundary.full_name, osi.lane_boundary.is_extension) != (1001, "GroundTruth", "oaif.osi.minimum.lane_boundary", True):
                fail("native", f"the extension handle reads {(osi.lane_boundary.number, osi.lane_boundary.containing_type.name, osi.lane_boundary.full_name, osi.lane_boundary.is_extension)}")
            inner = truth.traffic_participant.add()
            inner.Extensions[osi.host_reference].id.name = "host"
            if osi.GroundTruth.FromString(truth.SerializeToString()).traffic_participant[0].Extensions[osi.host_reference].id.name != "host":
                fail("native", "an extension nested inside a repeated participant did not survive the encoding")
            mismatch = "accepted"
            try:
                osi.SensorData().Extensions[osi.lane_boundary].add()
            except KeyError as err:
                mismatch = f"refused as {err}"
            if mismatch != 'refused as "Extension doesn\'t match (oaif.osi.minimum.SensorData vs oaif.osi.minimum.lane_boundary)"':
                fail("native", f"an extension applied to the wrong message now reports {mismatch!r}")
            from google.protobuf import json_format, text_format
            if json_format.MessageToJson(osi.SensorView()) != "{}":
                fail("native", f"an empty view renders as {json_format.MessageToJson(osi.SensorView())!r}")
            rendered = json_format.MessageToDict(view, preserving_proto_field_name=True)
            if rendered.get("cycle_count") != str(n) or rendered.get("id") != {"name": "oaif-sensor", "value": 7}:
                fail("native", f"the snake-case rendering reports {rendered.get('cycle_count')!r} and {rendered.get('id')!r}; the reviewed renderer writes a sixty-four-bit number as text")
            if json_format.MessageToDict(osi.Timestamp(sec=5, nanosec=7)) != {"sec": "5", "nanosec": 7}:
                fail("native", f"a signed and an unsigned counter render as {json_format.MessageToDict(osi.Timestamp(sec=5, nanosec=7))!r}; the reviewed renderer writes the signed sixty-four-bit value as text and the unsigned thirty-two-bit one as a number")
            canonical = json_format.MessageToJson(payload)
            if canonical != '{\n  "cycleCount": "' + str(n) + '",\n  "sensorType": "oaif.minimum.radar"\n}':
                fail("native", f"the canonical rendering is {canonical!r} rather than the reviewed camel-case names with the sixty-four-bit observation as text")
            if json_format.Parse(canonical, osi.SensorData()) != payload:
                fail("native", "the canonical rendering does not parse back into an equal record")
            ignoring = json_format.Parse('{"nope":1}', osi.SensorView(), ignore_unknown_fields=True)
            if ignoring.SerializeToString() != b"":
                fail("native", "ignoring an unknown member produced content")
            if json_format.Parse('{"cycle_count": 5}', osi.SensorView()).cycle_count != 5:
                fail("native", "the parser no longer accepts the snake-case spelling as well as the camel-case one")
            rejected = "accepted"
            try:
                json_format.Parse('{"nope":1}', osi.SensorView())
            except Exception as err:
                rejected = f"refused as {type(err).__name__}: {err}"
            wanted = ('refused as ParseError: Message type "oaif.osi.minimum.SensorView" has no field named '
                      '"nope" at "SensorView".\n Available Fields(except extensions): '
                      '"[\'header\', \'id\', \'mountingPosition\', \'trafficParticipant\', \'cycleCount\']"')
            if rejected != wanted:
                fail("native", f"an unknown JSON member now reports {rejected!r} rather than {wanted!r}; the reviewed refusal quotes the message and lists the camel-case names")
            as_text = text_format.MessageToString(truth)
            if as_text.splitlines()[:4] != ["header {", "  timestamp {", "    sec: 1700000000", "    nanosec: 500"]:
                fail("native", f"the text rendering opens with {as_text.splitlines()[:4]}")
            if text_format.Parse(as_text, osi.GroundTruth()) != truth:
                fail("native", "the text rendering does not parse back into an equal description")
            if text_format.MessageToString(payload, as_one_line=True) != 'cycle_count: ' + str(n) + ' sensor_type: "oaif.minimum.radar"':
                fail("native", f"the single-line rendering is {text_format.MessageToString(payload, as_one_line=True)!r}")
            refused_text = "accepted"
            try:
                text_format.Parse("not a field: 1\n", osi.SensorView())
            except Exception as err:
                refused_text = f"refused as {type(err).__name__}: {str(err).splitlines()[0]}"
            if refused_text != 'refused as ParseError: 1:1 : Message type "oaif.osi.minimum.SensorView" has no field named "not".':
                fail("native", f"an unknown text member now reports {refused_text!r}; the reviewed refusal quotes the position and the first token")
            signed = osi.Timestamp(sec=-1)
            if len(signed.SerializeToString()) != 11 or osi.Timestamp.FromString(signed.SerializeToString()).sec != -1:
                fail("native", f"a negative second count encodes to {len(signed.SerializeToString())} octets rather than the reviewed eleven")
            ceiling = osi.Timestamp(sec=2 ** 63 - 1)
            if len(ceiling.SerializeToString()) != 10:
                fail("native", f"the signed ceiling encodes to {len(ceiling.SerializeToString())} octets")
            pool = file.pool
            if pool.FindFileByName("osi_minimum.proto").name != "osi_minimum.proto":
                fail("native", "the default pool no longer resolves the compiled description by name")
            lookup = "accepted"
            try:
                pool.FindFileByName("nope.proto")
            except KeyError as err:
                lookup = f"refused as {err}"
            if lookup != "refused as \"Couldn't find file nope.proto\"":
                fail("native", f"an unknown description file now reports {lookup!r}")
            fraction = osi.Vector3d(x=0.1 + 0.2)
            if osi.Vector3d.FromString(fraction.SerializeToString()).x != 0.30000000000000004:
                fail("native", f"a double round trip reports {osi.Vector3d.FromString(fraction.SerializeToString()).x!r}")
            if osi.Vector3d.FromString(osi.Vector3d(x=1.0).SerializeToString()).SerializeToString()[0] != 9:
                fail("native", "a double is no longer written as field one with the sixty-four-bit wire type")
        finally:
            sys.path.remove(str(root))
            sys.modules.pop("osi_minimum_pb2", None)


def osi_sensor_view_u32(contract,p,value):
    """Encode, dissect and re-render one observation through the pinned simulation-interface message model."""
    return _exchange_slice(contract,p,value,"osi_sensor_view_u32")


_SCENARIOGEN="0.16.7"

def _scenariogeneration_pinned():
    """Refuse any scenariogeneration other than the pinned OpenSCENARIO model."""
    import importlib.metadata as metadata
    found=metadata.version("scenariogeneration")
    if found!=_SCENARIOGEN:
        fail("native",f"scenariogeneration {_SCENARIOGEN} is the pinned OpenSCENARIO model, found {found}")

def _openscenario_exchange(n):
    """Carry one observation through the pinned OpenSCENARIO authoring model, its bundled schemas and its OpenDRIVE road model."""
    _scenariogeneration_pinned()
    import os
    import tempfile
    import warnings
    import xml.etree.ElementTree as ET
    from scenariogeneration import xosc,xodr
    from scenariogeneration.xodr import geometry as geom,lane as ln

    # --- the pinned enumeration tables the reviewed document is written from ---
    if (xosc.XMLNS,xosc.XSI)!=("http://www.w3.org/2001/XMLSchema-instance","OpenScenario.xsd"):
        fail("native",f"the pinned namespace pair is now {(xosc.XMLNS,xosc.XSI)} rather than the reviewed instance namespace and the OpenScenario.xsd hint")
    for name,count in (("VehicleCategory",10),("Rule",6),("ConditionEdge",4),("MiscObjectCategory",17),
                       ("ParameterType",8),("DynamicsShapes",4),("PrecipitationType",3),("Priority",4),
                       ("PedestrianCategory",3),("ReferenceContext",2),("CoordinateSystem",5),("Role",8)):
        table=[m for m in getattr(xosc,name) if not m.startswith("_")] if False else [m for m in dir(getattr(xosc,name)) if not m.startswith("_")]
        if len(table)!=count:
            fail("native",f"the pinned {name} table now holds {len(table)} members {sorted(table)} rather than the reviewed {count}")
    if "grafficIsland" not in dir(xosc.MiscObjectCategory):
        fail("native",f"the misc-object table now reports {sorted(m for m in dir(xosc.MiscObjectCategory) if not m.startswith('_'))}; the reviewed table carries the upstream misspelling grafficIsland where the standard says trafficIsland and the slice text quotes it")
    if xosc.convert_bool(True) is not True:
        fail("native",f"the reviewed boolean helper now reports {xosc.convert_bool(True)!r} for True; it was measured to hand back the python bool rather than the lowercase string its name promises")
    if xosc.convert_float(3.5)!=3.5 or xosc.convert_int(7)!=7:
        fail("native","the reviewed numeric coercion helpers no longer return the value they were given")

    # --- the OpenDRIVE road the scenario is placed on ---
    pv=geom.PlanView();pv.add_geometry(geom.Line(50));pv.add_geometry(geom.Arc(0.01,40))
    section=ln.LaneSection(0,ln.Lane(lane_type=ln.LaneType.none))
    for side,width in (("left",3.6),("right",3.6)):
        rec=ln.Lane(lane_type=ln.LaneType.driving);rec.add_lane_width(width)
        getattr(section,"add_"+side+"_lane")(rec)
    lanes=ln.Lanes();lanes.add_lanesection(section)
    road=xodr.Road(0,pv,lanes,name="oaifroad")
    doc=xodr.OpenDrive("oaifroad");doc.add_road(road)
    bare=doc.get_element()
    if len(list(bare.find("road").find("planView")))!=0:
        fail("native",f"an unadjusted plan view now serialises {len(list(bare.find('road').find('planView')))} geometry records; the reviewed model emits none because the geometries are only stitched by adjust_roads_and_lanes")
    doc.adjust_roads_and_lanes()
    root=doc.get_element()
    geoms=list(root.find("road").find("planView"))
    if [g.tag for g in geoms]!=["geometry","geometry"]:
        fail("native",f"the adjusted plan view now yields {[g.tag for g in geoms]} rather than the reviewed two geometry records")
    if [dict(g.attrib) for g in geoms]!=[{"s":"0","x":"0","y":"0","hdg":"0","length":"50"},{"s":"50","x":"50.0","y":"0.0","hdg":"0","length":"40.0"}]:
        fail("native",f"the stitched geometry records now read {[dict(g.attrib) for g in geoms]}; the reviewed pair starts the arc at the line end with the integer line length kept bare and the arc coordinates widened")
    if root.find("road").attrib.get("length")!="90.0":
        fail("native",f"the road length attribute now reports {root.find('road').attrib.get('length')!r} rather than the reviewed 90.0 summed from the two geometries")
    if len(list(root.find("road").find("lanes").iter("width")))!=4:
        fail("native",f"two lanes given one width each now serialise {len(list(root.find('road').find('lanes').iter('width')))} width records; the reviewed model emits a zero polynomial for the constructor defaults beside the requested one, so the count is four")
    if ET.tostring(root.find("road").find("lanes").find("laneSection").find("center"),encoding="unicode")!="<center><lane id=\"0\" type=\"none\" level=\"false\" /></center>":
        fail("native","the centre lane no longer dissects to the reviewed id, none type and false level attributes")
    if [c.tag for c in root]!=["header","road"]:
        fail("native",f"the road document root now carries {[c.tag for c in root]} rather than the reviewed header and road children")
    unitless=xodr.Signal(20,-3,"DE","1000001",value=60)
    signal_refusal=None
    try:
        signal_refusal=f"accepted as {ET.tostring(unitless.get_element(),encoding='utf-8')!r}"
    except Exception as err:
        signal_refusal=str(err)
    if signal_refusal!="If value is set for a signal, unit has to be added aswell":
        fail("native",f"a signal value without a unit now reports {signal_refusal!r}; the reviewed refusal text is pinned upstream spelling and needs re-measurement")
    road.add_signal(xodr.Signal(20,-3,"DE","1000001",value=60,unit="km/h"))
    if len(list(doc.get_element().find("road").find("signals")))!=1:
        fail("native","the accepted signal with its unit no longer lands as one signal record under the road")

    # --- the scenario document carrying the observation ---
    def build(minor=2):
        params=xosc.ParameterDeclarations()
        params.add_parameter(xosc.Parameter("oaif_observation",xosc.ParameterType.double,str(n)))
        box=xosc.BoundingBox(1.8,4.5,1.5,1.0,0.0,0.75)
        axle=xosc.Axle(0.5,0.68,1.6,2.9,0.4)
        ego=xosc.Vehicle("ego_vehicle",xosc.VehicleCategory.car,box,axle,axle,50.0,9.8,19.6,mass=1200.0)
        ego.add_property("object_id","ego")
        tgt=xosc.Vehicle("target_vehicle",xosc.VehicleCategory.truck,box,axle,axle,50.0,9.8,19.6)
        ents=xosc.Entities()
        ents.add_scenario_object("ego_vehicle",ego)
        ents.add_scenario_object("target_vehicle",tgt)
        init=xosc.Init()
        init.add_init_action("ego_vehicle",xosc.TeleportAction(xosc.WorldPosition(x=n,y=0,z=0,h=0)))
        start=xosc.ValueTrigger("startt",0,xosc.ConditionEdge.rising,xosc.SimulationTimeCondition(0.0,xosc.Rule.greaterThan))
        stop=xosc.ValueTrigger("stopt",0,xosc.ConditionEdge.falling,xosc.SimulationTimeCondition(float(n),xosc.Rule.greaterThan),"stop")
        act=xosc.Act("mainact",start,stop)
        group=xosc.ManeuverGroup("mg",1,False);group.add_actor("ego_vehicle")
        maneuver=xosc.Maneuver("man1")
        event=xosc.Event("ev1",xosc.Priority.overwrite,1)
        event.add_trigger(start)
        event.add_action("keepdist",xosc.LongitudinalDistanceAction("target_vehicle",True,True,None,None,None,float(n)))
        maneuver.add_event(event);group.add_maneuver(maneuver);act.add_maneuver_group(group)
        board=xosc.StoryBoard(init);board.add_act(act)
        network=xosc.RoadNetwork("oaif.xodr","oaif.db")
        network.add_used_area_position(xosc.WorldPosition(0,0,0))
        network.add_used_area_position(xosc.WorldPosition(n,10,0))
        return xosc.Scenario("oaif scenario","OAIF",params,ents,board,network,xosc.Catalog(),osc_minor_version=minor)

    scene=build()
    head=scene.get_element()
    if head.tag!="OpenSCENARIO":
        fail("native",f"the document root is now tagged {head.tag!r} rather than the reviewed OpenSCENARIO")
    if [c.tag for c in head]!=["FileHeader","ParameterDeclarations","CatalogLocations","RoadNetwork","Entities","Storyboard"]:
        fail("native",f"the document now opens with {[c.tag for c in head]} rather than the reviewed six sections in order")
    header=dict(head.find("FileHeader").attrib);header.pop("date",None)
    if header!={"description":"oaif scenario","author":"OAIF","revMajor":"1","revMinor":"2"}:
        fail("native",f"the file header now reads {header} rather than the reviewed description, author and 1.2 revision pair")
    declaration=head.find("ParameterDeclarations").find("ParameterDeclaration").attrib
    if dict(declaration)!={"name":"oaif_observation","parameterType":"double","value":str(n)}:
        fail("native",f"the observation is declared as {dict(declaration)} rather than a double carrying {n} verbatim")
    if len(list(head.iter()))!=70:
        fail("native",f"the document now holds {len(list(head.iter()))} elements rather than the reviewed seventy")
    encoded=ET.tostring(head,encoding="utf-8")
    if not encoded.startswith(b"<OpenSCENARIO ") or b'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"' not in encoded:
        fail("native",f"the serialised root now starts {encoded[:78]!r}; the reviewed element writer emits no XML declaration and carries the instance namespace as a literal xmlns:xsi attribute on the root")
    if b"oaif.xodr" not in encoded:
        fail("native","the serialised document no longer names the road file it was built on")
    position=head.find("Storyboard").find("Init").find("Actions").find("Private").find("PrivateAction").find("TeleportAction").find("Position").find("WorldPosition").attrib
    if position["x"]!=f"{float(n)}":
        fail("native",f"the observation is placed at x={position['x']!r}; the reviewed model widens the integer to a float rather than keeping the decimal text")
    if head.find("Entities").find("ScenarioObject").attrib!={"name":"ego_vehicle"}:
        fail("native",f"the first scenario object now carries {head.find('Entities').find('ScenarioObject').attrib} rather than the reviewed entity name")
    vehicle=head.find("Entities").find("ScenarioObject").find("Vehicle")
    if dict(vehicle.attrib)!={"name":"ego_vehicle","vehicleCategory":"car","mass":"1200.0"}:
        fail("native",f"the vehicle now serialises {dict(vehicle.attrib)} rather than the reviewed name, car category and mass")
    if [c.tag for c in vehicle]!=["BoundingBox","Performance","Axles","Properties"]:
        fail("native",f"the vehicle children are now {[c.tag for c in vehicle]} rather than the reviewed four sections in that order, since a vehicle carrying no parameter still emits no declaration record")
    if [c.tag for c in vehicle.find("Axles")]!=["FrontAxle","RearAxle"]:
        fail("native",f"the axle pair now serialises {[c.tag for c in vehicle.find('Axles')]} rather than the reviewed front and rear tags")
    standalone=xosc.Axle(0.5,0.68,1.6,2.9,0.4).get_element()
    if standalone.tag!="AdditionalAxle":
        fail("native",f"an axle serialised outside a vehicle now takes the tag {standalone.tag!r}; the reviewed model emits AdditionalAxle and only the vehicle wrapper renames it to front and rear")
    if dict(vehicle.find("Performance").attrib)!={"maxSpeed":"50.0","maxDeceleration":"19.6","maxAcceleration":"9.8"}:
        fail("native",f"the performance record now reads {dict(vehicle.find('Performance').attrib)}; the reviewed attribute order is speed, deceleration, acceleration although the constructor takes them in another order")
    if ET.tostring(xosc.AbsoluteSpeed(n).get_element(),encoding="unicode")!="<FinalSpeed><AbsoluteSpeed value=\"%d\" /></FinalSpeed>"%n:
        fail("native",f"the absolute speed element now serialises {ET.tostring(xosc.AbsoluteSpeed(n).get_element(),encoding='unicode')} rather than the reviewed wrapper keeping the observation as integer text")
    sped=xosc.AbsoluteSpeedAction(n,xosc.TransitionDynamics(xosc.DynamicsShapes.step,xosc.DynamicsDimension.time,1.0)).get_element()
    if sped.find("LongitudinalAction").find("SpeedAction").find("SpeedActionTarget").find("AbsoluteTargetSpeed").attrib["value"]!=f"{float(n)}":
        fail("native",f"the speed action target now reads {sped.find('LongitudinalAction').find('SpeedAction').find('SpeedActionTarget').find('AbsoluteTargetSpeed').attrib} where the reviewed action widens the same value the bare element keeps whole")
    env=xosc.Environment("oaifenv",timeofday=xosc.TimeOfDay(False,2024,6,1,10,30,0),
                         weather=xosc.Weather(cloudstate=xosc.FractionalCloudCover.zeroOktas,
                                               sun=xosc.Sun(0.9,1.2,0.7),fog=xosc.Fog(50),
                                               precipitation=xosc.Precipitation(xosc.PrecipitationType.rain,0.3),
                                               wind=xosc.Wind(90.0,4.0)),
                         roadcondition=xosc.RoadCondition(0.8))
    environ=env.get_element()
    if [e.tag for e in head.iter() if e.tag=="Environment"]:
        fail("native","the scenario writer now emits an Environment record; the reviewed model builds the element on its own but Scenario has no environment argument and serialises none of it, so the six-section shape above is what a written scenario holds")
    if [c.tag for c in environ]!=["TimeOfDay","Weather","RoadCondition"]:
        fail("native",f"the environment now serialises {[c.tag for c in environ]} rather than the reviewed time of day, weather and road condition")
    if environ.find("TimeOfDay").attrib["dateTime"]!="2024-06-01T10:30:00":
        fail("native",f"the date-time is now {environ.find('TimeOfDay').attrib.get('dateTime')!r} rather than the reviewed assembled instant")
    if dict(environ.find("Weather").find("Sun").attrib)!={"azimuth":"1.2","illuminance":"0.9","elevation":"0.7"}:
        fail("native",f"the sun record now reads {dict(environ.find('Weather').find('Sun').attrib)}; the reviewed attribute order is azimuth, illuminance, elevation while the constructor is called intensity, azimuth, elevation")
    if environ.find("Weather").find("Fog").attrib["visualRange"]!="50":
        fail("native",f"the fog range is now {environ.find('Weather').find('Fog').attrib['visualRange']!r}; the reviewed model keeps the integer it was handed")
    if dict(environ.find("Weather").find("Precipitation").attrib)!={"precipitationType":"rain","precipitationIntensity":"0.3"}:
        fail("native",f"the precipitation record now reads {dict(environ.find('Weather').find('Precipitation').attrib)} rather than the reviewed type and intensity pair")
    network=head.find("RoadNetwork")
    if [c.tag for c in network]!=["LogicFile","SceneGraphFile","UsedArea"]:
        fail("native",f"the road network now serialises {[c.tag for c in network]} rather than the reviewed logic file, scene graph and used area")
    if len(list(network.find("UsedArea")))!=2:
        fail("native",f"the used area now holds {len(list(network.find('UsedArea')))} positions rather than the reviewed pair")
    trigger=[e for e in head.iter() if e.tag=="StartTrigger"][0]
    if trigger.find("ConditionGroup").find("Condition").attrib["conditionEdge"]!="rising":
        fail("native","the start trigger no longer dissects to the rising edge it was built with")
    if [e.tag for e in head.iter() if e.tag=="StopTrigger"]:
        if len([e for e in head.iter() if e.tag=="StopTrigger"])!=2:
            fail("native",f"the document now carries {len([e for e in head.iter() if e.tag=='StopTrigger'])} stop triggers rather than the reviewed pair")
    event_el=[e for e in head.iter() if e.tag=="Event"][0]
    if dict(event_el.attrib)!={"name":"ev1","priority":"overwrite","maximumExecutionCount":"1"}:
        fail("native",f"the event now serialises {dict(event_el.attrib)} rather than the reviewed name, overwrite priority and execution count")
    action_el=[e for e in head.iter() if e.tag=="LongitudinalDistanceAction"][0]
    if dict(action_el.attrib)!={"entityRef":"target_vehicle","freespace":"true","continuous":"true","distance":f"{float(n)}","coordinateSystem":"entity","displacement":"any"}:
        fail("native",f"the distance action now reads {dict(action_el.attrib)} rather than the reviewed defaults with the observation as its distance")

    # --- the bundled ASAM schemas ---
    sdir=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(xosc.__file__)))),"schemas")
    if not os.path.isdir(sdir):
        fail("native",f"the pinned model no longer ships its schema directory at {sdir}; the reviewed wheel carries the ASAM schemas beside the package")
    sizes={f:os.path.getsize(os.path.join(sdir,f)) for f in os.listdir(sdir)}
    if sizes.get("OpenSCENARIO_1_2.xsd")!=102004 or sizes.get("OpenSCENARIO_1_3_1.xsd")!=106215:
        fail("native",f"the bundled OpenSCENARIO schemas now measure {sizes.get('OpenSCENARIO_1_2.xsd')} and {sizes.get('OpenSCENARIO_1_3_1.xsd')} octets rather than the reviewed 102004 and 106215")
    if sorted(f for f in sizes if f.startswith("opendrive_"))!=["opendrive_17_core.xsd","opendrive_17_junction.xsd","opendrive_17_lane.xsd","opendrive_17_object.xsd","opendrive_17_railroad.xsd","opendrive_17_road.xsd","opendrive_17_signal.xsd"]:
        fail("native",f"the bundled OpenDRIVE schema set is now {sorted(f for f in sizes if f.startswith('opendrive_'))} rather than the reviewed seven core, junction, lane, object, railroad, road and signal files")
    if xosc.validate_schema(ET.ElementTree(ET.fromstring(encoded))) is not True:
        fail("native","the pinned validator no longer accepts the document the reviewed model just serialised")
    tampered=ET.fromstring(encoded.decode().replace('rule="greaterThan"','rule="nope"'))
    if xosc.validate_schema(ET.ElementTree(tampered)) is not False:
        fail("native","the pinned validator accepts a condition rule name the schema does not declare")
    stripped=ET.fromstring(encoded.decode())
    stripped.remove(stripped.find("Entities"))
    if xosc.validate_schema(ET.ElementTree(stripped)) is not False:
        fail("native","the pinned validator accepts a document with the entity section removed")
    later=ET.fromstring(encoded.decode().replace('revMinor="2"','revMinor="4"'))
    gate=None
    try:
        gate=f"accepted as {xosc.validate_schema(ET.ElementTree(later))}"
    except ValueError as err:
        gate=str(err)
    if gate!="OpenSCENARIO version 1.4 does not exist in the schema files provided.":
        fail("native",f"an unlisted revision now reports {gate!r} rather than the reviewed refusal naming the schema files")

    # --- file round trip ---
    work=tempfile.mkdtemp()
    path=os.path.join(work,"oaif.xosc")
    scene.write_xml(path)
    raw=open(path,"rb").read()
    if not raw.startswith(b"<?xml version='1.0' encoding='utf-8'?>\n"):
        fail("native",f"the written document now starts {raw[:38]!r} rather than the reviewed declaration line the file writer adds")
    if len(raw)<=len(encoded):
        fail("native",f"the written file is {len(raw)} octets against {len(encoded)} in memory; the reviewed pretty-printed file is larger than the compact tree")
    again=ET.parse(path).getroot()
    if len(list(again.iter()))!=len(list(head.iter())):
        fail("native",f"the re-parsed document holds {len(list(again.iter()))} elements against the {len(list(head.iter()))} that were written")
    if again.find("ParameterDeclarations").find("ParameterDeclaration").attrib["value"]!=str(n):
        fail("native","the observation read back from the written file is not the value that was put in")
    roundtrip=xosc.Scenario.parse(again)
    rear=ET.tostring(roundtrip.get_element(),encoding="utf-8")
    if len(rear)!=len(encoded):
        fail("native",f"the dissected scenario re-serialises to {len(rear)} octets against the {len(encoded)} it was parsed from")
    if (roundtrip.version_major,roundtrip.version_minor)!=(1,2):
        fail("native",f"the dissected scenario reports version {roundtrip.version_major}.{roundtrip.version_minor} rather than the reviewed 1.2")
    if len(list(roundtrip.entities.get_element().iter("ScenarioObject")))!=2:
        fail("native","the dissected scenario no longer reports the reviewed pair of scenario objects")
    if (scene.version_major,scene.version_minor)!=(1,2) or not scene.isVersion(1,2) or not scene.isVersionEqLarger(1,2) or not scene.isVersionEqLess(1,2):
        fail("native","the reviewed version predicates no longer agree about the 1.2 document")
    from_file=xosc.ParseOpenScenario(path)
    if type(from_file).__name__!="Scenario" or hasattr(from_file,"name"):
        fail("native",f"reading the written file now yields {type(from_file).__name__} carrying {sorted(vars(from_file))}; the reviewed reader returns a Scenario holding no name attribute at all, since the scenario name survives only as the file-header description")
    if (from_file.version_major,from_file.version_minor)!=(1,2):
        fail("native",f"the file reader reports version {from_file.version_major}.{from_file.version_minor} rather than the reviewed 1.2")
    if from_file.parameters.get_element().find("ParameterDeclaration").attrib.get("value")!=str(n):
        fail("native",f"the observation read back through the file reader is {from_file.parameters.get_element().find('ParameterDeclaration').attrib.get('value')!r} rather than {n}")
    stamps=[scene.get_element().find("FileHeader").attrib.get("date") for _ in range(2)]
    if stamps[0]==stamps[1]:
        fail("native",f"the file header date is now stable at {stamps[0]!r}; the reviewed writer regenerates it on every serialisation, which is why no byte-equality claim is made across two renders of the same scenario")
    header_after={k:v for k,v in from_file.get_element().find("FileHeader").attrib.items() if k!="date"}
    if header_after!={"description":"oaif scenario","author":"OAIF","revMajor":"1","revMinor":"2"}:
        fail("native",f"the re-read header now carries {header_after} rather than the reviewed description, author and 1.2 revision pair")
    absent=None
    try:
        absent=f"accepted as {xosc.ParseOpenScenario(os.path.join(work,'nope.xosc'))}"
    except FileNotFoundError as err:
        absent=str(err)
    if not absent.endswith("nope.xosc'") or "No such file" not in absent:
        fail("native",f"a missing scenario file now reports {absent!r} rather than the reviewed operating-system refusal")
    warped=None
    try:
        warped=f"accepted as {xosc.Scenario.parse(ET.fromstring('<Wrong/>'))}"
    except Exception as err:
        warped=f"{type(err).__name__}: {err}"
    if warped!="XMLStructureError: Mandatory field FileHeader not found in Wrong":
        fail("native",f"a foreign root element now reports {warped!r} rather than the reviewed structural refusal naming the missing field")

    # --- version gating and refusals ---
    gate={}
    for minor in (0,1,2,3):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                built=build(minor=minor)
                ET.tostring(built.get_element(),encoding="utf-8")
                outcome=f"accepted {built.version_major}.{built.version_minor}"
            except Exception as err:
                outcome=f"{type(err).__name__}: {err}"
            gate[minor]=(outcome,[str(w.message) for w in caught])
    if gate[0][0]!="OpenSCENARIOVersionError: UsedArea is not supported in OpenSCENARIO V1.0, was introduced in OpenSCENARIO V1.1":
        fail("native",f"a 1.0 document now reports {gate[0][0]!r} rather than the reviewed refusal naming the revision that introduced the feature")
    if [gate[m][0] for m in (1,2,3)]!=["accepted 1.1","accepted 1.2","accepted 1.3"]:
        fail("native",f"the three supported revisions now report {[gate[m][0] for m in (1,2,3)]} rather than the reviewed accepted pair for one, two and three")
    noisy=lambda m:"truth value" in m and "in future versions" in m and "'len(elem)'" in m
    if [any(noisy(m) for m in gate[k][1]) for k in (0,1,2,3)]!=[True,True,True,True]:
        fail("native",f"the truth-value deprecation the model raises about its own element handling is now missing from {[(k, gate[k][1]) for k in (0,1,2,3) if not any(noisy(m) for m in gate[k][1])]}; the reviewed render carries it whatever the revision, and the sentence itself is the interpreter's wording and drifts between patch levels (measured 'will raise an exception' on 3.12.3 and 'will always return True' on 3.14), so only the phrase common to both is pinned")
    deprecated="Priority.overwrite is not part of OpenSCENARIO V1.2, was deprecated in V1.1 and replaced with: override"
    if [deprecated in gate[m][1] for m in (0,1,2,3)]!=[False,False,True,False]:
        fail("native",f"the deprecated priority now warns for revisions {[m for m in (0,1,2,3) if deprecated in gate[m][1]]} rather than for revision two alone")
    if [w for w in gate[3][1] if "Priority.overwrite" in w]!=["Priority.overwrite is not part of OpenSCENARIO V1.3, was deprecated in V1.1 and replaced with: override"]:
        fail("native",f"a 1.3 render now reports {[w for w in gate[3][1] if 'Priority.overwrite' in w]} rather than the reviewed deprecation naming the revision it is rendered against")
    beyond=[]
    for minor in (4,5):
        try:
            build(minor=minor);beyond.append(f"{minor} accepted")
        except Exception as err:
            beyond.append(f"{minor} {err}")
    if beyond!=["4 OpenSCENARIO V1.4 is not supported. Max supported version is V1.3.","5 OpenSCENARIO V1.5 is not supported. Max supported version is V1.3."]:
        fail("native",f"the two unlisted revisions now report {beyond} rather than the reviewed ceiling refusal naming each requested revision")
    if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,3):
        fail("native",f"the refused builds now leave the model at {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor}; the reviewed model keeps the revision of the last document it accepted")
    xosc.VersionBase.setVersion(1,1)
    if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,3):
        fail("native",f"the class level revision setter now reports {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor}; the reviewed call is a plain instance method, so its first argument is consumed as self and the revision does not move")
    xosc.VersionBase.setVersion(None,1,2)
    if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,2):
        fail("native",f"the revision setter called with an explicit self now reports {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor} rather than the reviewed 1.2")
    legacy=None
    try:
        legacy=ET.tostring(xosc.Weather(cloudstate=xosc.CloudState.free).get_element(),encoding="unicode")
    except Exception as err:
        legacy=f"{type(err).__name__}: {err}"
    if legacy!="OpenSCENARIOVersionError: Cloudstate is replaced with FractionalCloudCover for OSC versions > 1.1":
        fail("native",f"the retired cloud record now reports {legacy!r} rather than the reviewed replacement named for revisions above 1.1")
    xosc.VersionBase.setVersion(None,1,1)
    kept=None
    newer=None
    try:
        kept=ET.tostring(xosc.Weather(cloudstate=xosc.CloudState.free).get_element(),encoding="unicode")
    except Exception as err:
        kept=f"{type(err).__name__}: {err}"
    try:
        newer=ET.tostring(xosc.Weather(cloudstate=xosc.FractionalCloudCover.zeroOktas).get_element(),encoding="unicode")
    except Exception as err:
        newer=f"{type(err).__name__}: {err}"
    if kept!='<Weather cloudState="free" />':
        fail("native",f"the retired cloud record at 1.1 now renders {kept!r} rather than the reviewed attribute spelling with a capital second letter")
    if newer!="OpenSCENARIOVersionError: FractionalCloudCover.zeroOktas is not part of OpenSCENARIO V1.1, was introduced in V1.2":
        fail("native",f"a later cloud member offered at 1.1 now reports {newer!r} rather than the reviewed refusal naming the revision that introduced it")
    build(minor=2)
    if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,2):
        fail("native",f"the model rests at {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor} after the reviewed document is rebuilt rather than at the reviewed 1.2")
    wrapped=None
    try:
        xosc.Entities().add_scenario_object("x",xosc.ScenarioObject("y",xosc.Vehicle("v",xosc.VehicleCategory.car,xosc.BoundingBox(1,1,1,0,0,0),xosc.Axle(0,1,1,1,0),xosc.Axle(0,1,1,1,0),10,10,10)))
        wrapped="accepted"
    except TypeError as err:
        wrapped=str(err)
    if not wrapped.startswith("entityobject is not of type CatalogReference, Vehicle"):
        fail("native",f"an entity registration handed an already wrapped object now reports {wrapped!r} rather than the reviewed type refusal")
    single=xosc.RoadNetwork("only.xodr")
    single.add_used_area_position(xosc.WorldPosition(0,0,0))
    narrow=None
    try:
        single.get_element();narrow="accepted"
    except Exception as err:
        narrow=str(err)
    if narrow!='To use "usedArea" more than 1 used_area_position is needed.':
        fail("native",f"a road network with one used-area corner now reports {narrow!r} rather than the reviewed pair requirement")
    if [c.tag for c in xosc.RoadNetwork("only.xodr").get_element()]!=["LogicFile"]:
        fail("native","a road network without a scene graph no longer omits that record")
    loose=None
    try:
        xosc.Parameter("p","nonsense","1");loose="accepted"
    except ValueError as err:
        loose=str(err)
    if loose!="nonsense is not a valid string input for Enumeration type <class 'scenariogeneration.xosc.enumerations.ParameterType'>":
        fail("native",f"an unlisted parameter type now reports {loose!r} rather than the reviewed enumeration refusal naming the class")
    crossed=None
    try:
        xosc.Act("a",xosc.ValueTrigger("t",0,xosc.ConditionEdge.rising,xosc.SimulationTimeCondition(0.0,xosc.Rule.greaterThan)),xosc.ValueTrigger("s",0,xosc.ConditionEdge.falling,xosc.SimulationTimeCondition(1.0,xosc.Rule.greaterThan)))
        crossed="accepted"
    except ValueError as err:
        crossed=str(err)
    if crossed!="the stoptrigger provided is not of type StopTrigger":
        fail("native",f"a start-point trigger used as the act stop now reports {crossed!r} rather than the reviewed refusal")
    forced=None
    try:
        xosc.Init().add_init_action("e",xosc.UserDefinedAction(xosc.CustomCommandAction("x","y")))
        forced="accepted"
    except TypeError as err:
        forced=str(err)
    if forced!="the action provided is a global action, please use add_global_action instead":
        fail("native",f"a global action offered to the init section now reports {forced!r} rather than the reviewed redirection")
    stray=None
    try:
        xosc.Act("a","not a trigger");stray="accepted"
    except TypeError as err:
        stray=str(err)
    if stray!="starttrigger is not a valid TriggerType":
        fail("native",f"a plain string offered as the act start now reports {stray!r} rather than the reviewed type refusal")

def openscenario_u32(contract,p,value):
    """Author, validate and re-parse one OpenSCENARIO document carrying one observation through the pinned model."""
    return _exchange_slice(contract,p,value,"openscenario_u32")

# One row per native slice whose entire body is the shared ceremony: the profile -> the
# pinned library's own exchange, called with the checked observation. This is the only place
# a folded slice's exchange is stated, and ``_exchange_slice`` is the only holder of the
# sequence, so adding a slice of this shape is one row plus a three-line signature instead of
# a further restatement of plan checking, value checking and result construction. Each value
# is a real reference to a function defined above, so a renamed exchange is an import-time
# NameError rather than a row that silently dispatches to nothing.
EXCHANGE_SLICES={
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
}
