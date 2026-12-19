"""Native reference slices for exact, read-only uint32 observations.

These are deliberately bounded native API exercises, not a discovery/runtime
framework. Optional SDKs are imported only for the corresponding exercise.
"""
from __future__ import annotations
import ctypes as C
import ctypes.util
from pathlib import Path
import tempfile
from .contract import validate,digest,canonical,fail,structural
from .wire import VERSION,checked_value

PROFILES={
    "c_abi_u32": "C ABI uint32_t pure observation transfer",
    "hdf5_u32": "HDF5 native one-element standard little-endian uint32 dataset",
    "dlpack_cpu_u32": "DLPack CPU one-element uint32 borrowed tensor",
    "mpi_openmpi_u32": "MPI uint32 two-rank Open MPI local exchange",
    "mcp_resource_u32": "MCP SDK read-only JSON resource via memory transport",
    "canfd_linux_abi_u32": "Linux SocketCAN native CAN FD fixture ABI (offline)",
    "canxl_linux_abi_u32": "Linux SocketCAN native CAN XL fixture ABI (offline)",
    "ethernet_local_abi_u32": "Linux Ethernet header local experimental offline buffer",
    "flatbuffers_table_u32": "FlatBuffers 25.2.10 single-field table SDK",
    "arrow_c_data_u32": "Arrow C data interface one-element non-null uint32",
    "fmi3_cs_u32": "FMI 3.0.2 limited Co-Simulation C ABI lifecycle fixture",
    "onnx_cpu_identity_u32": "ONNX Runtime 1.21 CPU Identity opset 13 uint32 tensor",
}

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
    return {"format":"oaif.native-plan/2.0.0","profile":profile,"profile_version":VERSION,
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
    return {"format":"oaif.value/2.0.0","member":p["member"],"value":v}

def c_abi(contract,p,value,provider):
    """Call an already approved in-process fixture function, not an arbitrary DLL path."""
    p=check_plan(contract,p,"c_abi_u32")
    n=checked_value(contract,p,value)
    provider.argtypes=[C.c_uint32];provider.restype=C.c_uint32
    return _result(contract,p,provider(n))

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
    return _result(contract,p,int(consumer[0]))

def _hdf5():
    name=C.util.find_library("hdf5_serial")
    if not name:raise RuntimeError("native HDF5 serial library unavailable")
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
            return _result(contract,p,out.value)
        finally:
            if space is not None:lib.H5Sclose(space)
            if typ is not None:lib.H5Tclose(typ)
            if did is not None:lib.H5Dclose(did)
            lib.H5Fclose(fid)

def mcp_resource(contract,p,value):
    """Construct a read-only SDK resource provider; no tools, server socket or remote authorization."""
    from mcp.server.fastmcp import FastMCP
    p=check_plan(contract,p,"mcp_resource_u32");n=checked_value(contract,p,value)
    uri="oaif://review/"+p["contract"]["sha256"]+"/"+p["member"]
    server=FastMCP("OAIF synthetic observation")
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
            return _result(contract,p,buf.value)
        ok(lib.MPI_Recv(C.byref(buf),1,dtype,0,7,comm,None))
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

def onnx_cpu(contract,p,value,runner,library):
    """Run only the source-authored fixed graph using an already built trusted local peer.
    The peer resolves the C API from the exact library path, which is the only
    identity the verification environment pins for the native runtime."""
    import subprocess
    p=check_plan(contract,p,"onnx_cpu_identity_u32");n=checked_value(contract,p,value)
    with tempfile.TemporaryDirectory() as td:
        artifact=Path(td)/"observation.onnx"
        artifact.write_bytes(onnx_identity_model())
        r=subprocess.run([str(runner),str(artifact),str(n),str(library)],
                         check=False,capture_output=True,text=True,timeout=10)
        if r.returncode:
            reason=(r.stderr or "").strip().splitlines()
            fail("native","ONNX peer exit %d%s"%(r.returncode,": "+reason[-1] if reason else ""))
        try: d=int(r.stdout.strip())
        except ValueError:fail("native","invalid ONNX peer observation")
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

def flatbuffers_u32(contract,p,value):
    from flatbuffers import Builder,table,number_types,util,__version__
    import struct
    p=check_plan(contract,p,"flatbuffers_table_u32");n=checked_value(contract,p,value)
    if __version__!="25.2.10":fail("native","pinned FlatBuffers SDK version required")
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
        return _result(contract,p,C.cast(a.buffers[1],C.POINTER(C.c_uint32))[0])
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
        return _result(contract,p,out.value)
    finally:free(instance)
