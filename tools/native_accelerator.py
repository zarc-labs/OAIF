"""Model-runtime slices: an ONNX Runtime CPU identity inference, a local two-rank OpenMPI exchange.

This module owns 2 of the 50 native profiles: mpi_openmpi_u32, onnx_cpu_identity_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import ctypes as C
import ctypes.util
import tempfile
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _result, check_plan
from tools.native_evidence import blocked, measured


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
    if not name:
        # Recorded beside the refusal the slice has always raised, in its own words, so a host with no
        # MPI library reads as blocked rather than as a profile whose slice never ran.
        blocked("mpi_openmpi_u32","the Open MPI shared library a local rank links against",
            "libmpi","the platform loader resolves no mpi library for this process")
        raise RuntimeError("native Open MPI library unavailable")
    # Local scope, not global. Each handle below is read through this handle (`in_dll`) and every
    # call goes through `lib.MPI_*`; neither needs the library's symbols published into the process,
    # and publishing them there is a change no later free undoes - the names stay visible to every
    # subsequent load for the rest of the run. The HDF5 slice in ``native_column`` loads without a
    # mode, which is the same local scope, so this call was the only global outlier among the
    # package's loaders. What genuinely cannot be undone is stated rather than fixed here: MPI_Init
    # and MPI_Finalize run in this process, so one host run carries one serialized MPI session.
    lib=C.CDLL(name,mode=C.RTLD_LOCAL)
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
            # The rank read its own identity and world size back out of the communicator the library
            # handed it, and the buffer it returns is the one the receive call filled.
            measured("mpi_openmpi_u32","the receiving local rank's own filled receive buffer",buf.value,
                resolved_library=name,communicant_rank=rank.value,communicant_count=count.value,
                buffer_octets=C.sizeof(buf),recovered_python_type=type(buf.value).__name__)
            if buf.value!=n:fail("native","MPI loopback delivery differs from the observation")
            return _result(contract,p,buf.value)
        ok(lib.MPI_Recv(C.byref(buf),1,dtype,0,7,comm,None))
        measured("mpi_openmpi_u32","the sending local rank's own filled receive buffer",buf.value,
            resolved_library=name,communicant_rank=rank.value,communicant_count=count.value,
            buffer_octets=C.sizeof(buf),recovered_python_type=type(buf.value).__name__)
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
    from oaif.wire import varint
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
        # The peer's own exit status, the text it printed, the description it was handed and the
        # element count it answered with are what this leg read back; the number is only the text.
        measured("onnx_cpu_identity_u32","the pinned runtime peer's stdout for the written identity model",
            d,model_octets=artifact.stat().st_size,peer_exit_code=r.returncode,
            reported_text=r.stdout.strip(),reported_text_octets=len(r.stdout.strip()),
            reported_stderr_lines=len((r.stderr or "").strip().splitlines()),
            graph_output_named=b"OaifObservation" in artifact.read_bytes())
        if d!=n:fail("native","ONNX Runtime identity output differs from the observation")
        return _result(contract,p,d)
