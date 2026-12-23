"""Columnar and file-layout slices: HDF5, the Arrow C data interface, a Parquet column chunk, an MDF channel record.

This module owns 4 of the 50 native profiles: hdf5_u32, arrow_c_data_u32, parquet_column_u32, mdf_channel_u32.

Every one of these artifacts is a file or a struct the slice itself produced, so each records what it
read back off it -- a stored type, an extent, an on-disk octet count -- to ``tools/native_evidence.py``,
and the HDF5 leg records the loader refusal it raises when no serial library is present.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import ctypes as C
# ``ctypes.util`` is a submodule, so importing ctypes alone leaves no ``util`` attribute on it and the
# loader probe below would die with an AttributeError before it could report an absent HDF5 library.
import ctypes.util
import tempfile
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _result, check_plan
from tools.native_evidence import blocked, measured


def _hdf5():
    # Debian and Ubuntu ship the thread-safe serial build as libhdf5_serial while the upstream
    # binary, conda and most other distributions name the same library libhdf5. Both are the
    # serial HDF5 build this slice exercises, so the probe tries the names in that order and
    # refuses only when no loader can resolve either.
    for soname in ("hdf5_serial","hdf5"):
        name=C.util.find_library(soname)
        if name:break
    if not name:
        blocked("hdf5_u32","the native HDF5 serial library",
                "a library the platform loader resolves under hdf5_serial or hdf5",
                "the file this slice writes and reads back cannot be created without it")
        raise RuntimeError("native HDF5 serial library unavailable under hdf5_serial or hdf5")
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
        stored=Path(td)/"observation.h5"
        path=str(stored).encode()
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
            std_match=lib.H5Tequal(typ,std);rank=lib.H5Sget_simple_extent_ndims(space)
            if std_match!=1 or rank!=1:
                fail("native","unexpected HDF5 type or rank")
            dims=(size*1)()
            if lib.H5Sget_simple_extent_dims(space,dims,None)!=1 or dims[0]!=1:
                fail("native","unexpected HDF5 extent")
            out=C.c_uint()
            _ok(lib.H5Dread(did,native,0,0,0,C.byref(out)))
            measured("hdf5_u32","the private HDF5 dataset this slice wrote and read back",out.value,
                     stored_type_equals_std_u32le=int(std_match),extent_rank=int(rank),
                     extent_length=int(dims[0]),file_octets=stored.stat().st_size)
            if out.value!=n:fail("native","HDF5 dataset differs from the observation")
            return _result(contract,p,out.value)
        finally:
            if space is not None:lib.H5Sclose(space)
            if typ is not None:lib.H5Tclose(typ)
            if did is not None:lib.H5Dclose(did)
            lib.H5Fclose(fid)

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
        read=C.cast(a.buffers[1],C.POINTER(C.c_uint32))[0]
        measured("arrow_c_data_u32","the Arrow C data schema and array the local C producer filled",read,
                 schema_format=s.format.decode(),schema_name=s.name.decode(),
                 array_length=a.length,null_count=a.null_count,buffer_count=a.n_buffers)
        if read!=n:fail("native","Arrow C data buffer differs from the observation")
        return _result(contract,p,read)
    finally:
        if a.release:a.release(C.byref(a))
        if s.release:s.release(C.byref(s))
        if a.release or s.release:fail("native","Arrow producer failed release contract")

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
        read=column[0].as_py()
        measured("parquet_column_u32","the one-row uint32 Parquet column file written and read back",read,
                 physical_type=str(table.schema.field("observation").type),
                 row_count=table.num_rows,null_count=column.null_count,
                 file_octets=Path(path).stat().st_size)
        if read!=n:fail("native","Parquet column value differs from the observation")
        return _result(contract,p,read)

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
        read=int(channel.samples[0])
        measured("mdf_channel_u32","the ASAM MDF 4.10 measurement channel written and read back",read,
                 stored_datatype=np.dtype(channel.samples.dtype).name,channel_name=channel.name,
                 sample_count=len(channel.samples),file_octets=Path(path).stat().st_size)
        if read!=n:fail("native","MDF channel sample differs from the observation")
        return _result(contract,p,read)
