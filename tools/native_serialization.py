"""Schema-first binary slices: a FlatBuffers table and a Cap'n Proto canonical struct.

This module owns 2 of the 50 native profiles: flatbuffers_table_u32, capnp_canonical_u32.

Both slices hold the encoded artifact in hand, so both record the framing the pinned library produced:
the table layout this slice unpacks independently of the SDK view, and the canonical and packed octet
counts of the compiled Cap'n Proto message. The kept FlatBuffers release refusal is recorded as blocked
beside the unchanged text, because a divergent SDK measured nothing about the pinned release.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import tempfile
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _FLATBUFFERS_SDK, _result, check_plan
from tools.native_evidence import blocked, measured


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
        blocked("flatbuffers_table_u32","the pinned FlatBuffers Python SDK",
            f"flatbuffers {_FLATBUFFERS_SDK}, the release this slice's encoded buffer was measured against",
            f"this interpreter resolves {__version__}")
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
    measured("flatbuffers_table_u32","the OAIF-identified FlatBuffers buffer this slice built",result,
             encoded_octets=len(data),root_offset=root,vtable_offset=vt,
             vtable_size=vs,object_size=os,field_offset=field,
             independently_read_field=expected)
    if result!=n:fail("native","FlatBuffers table field differs from the observation")
    return _result(contract,p,result)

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
        # The compiled schema must outlive this call because Cap'n Proto caches file IDs for the
        # process, so the removal is paired at interpreter exit rather than at function return.
        import atexit
        import shutil
        atexit.register(shutil.rmtree, directory, ignore_errors=True)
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
    measured("capnp_canonical_u32","the canonical and packed frames of the compiled review schema",a,
             canonical_frame_octets=len(frame),canonical_framing=frame.hex(),
             packed_frame_octets=len(packed),packed_projection=b)
    return _result(contract,p,a)
