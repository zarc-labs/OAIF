"""Native ABI slices: the C symbol call, the DLPack round-trip, the automotive frame ABI, the FMI 3.0 co-simulation ABI.

This module owns 6 of the 50 native profiles: c_abi_u32, dlpack_cpu_u32, canfd_linux_abi_u32, canxl_linux_abi_u32, ethernet_local_abi_u32, fmi3_cs_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
import ctypes as C
from .contract import fail
from .wire import checked_value
from .native_ceremony import _result, check_plan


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
