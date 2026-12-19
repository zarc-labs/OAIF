"""Actual native API reference exercises. Missing dependencies fail the campaign."""
import asyncio,copy,ctypes,ctypes.util,hashlib,json,os,struct,subprocess,sys,tempfile
from pathlib import Path
import unittest
from oaif.contract import ROOT,load,InvalidContract
from oaif import native

EX=ROOT/"examples/bindings/observation.yaml"
VALUES=("0","1","305419896","4294967295")

class NativeBindings(unittest.TestCase):
    def setUp(self):
        self.doc=load(EX)
    def p(self,profile):
        return native.plan(self.doc,"count",profile)
    def test_native_c_abi(self):
        p=self.p("c_abi_u32")
        with tempfile.TemporaryDirectory() as td:
            library=Path(td)/"observation.so"
            subprocess.run(["cc","-Wall","-Wextra","-Werror","-fPIC","-shared",str(ROOT/"tests/peers/observation.c"),"-o",str(library)],check=True,timeout=30)
            provider=ctypes.CDLL(str(library)).oaif_observation
            for v in VALUES:
                self.assertEqual(native.c_abi(self.doc,p,v,provider)["value"],v)
            with self.assertRaises(InvalidContract):native.c_abi(self.doc,p,"4294967296",provider)
    def test_native_hdf5(self):
        p=self.p("hdf5_u32")
        for v in VALUES:self.assertEqual(native.hdf5_roundtrip(self.doc,p,v)["value"],v)
    def test_native_dlpack_cpu(self):
        p=self.p("dlpack_cpu_u32")
        for v in VALUES:self.assertEqual(native.dlpack_cpu(self.doc,p,v)["value"],v)
    def test_native_mpi_two_local_ranks(self):
        env=dict(os.environ,PYTHONPATH=str(ROOT),UCX_VFS_ENABLE="n")
        for v in ("0","4294967295"):
            # No external host list, nodes, executable supplied by input or remote target.
            r=subprocess.run(["mpirun","--host","localhost","--oversubscribe","-np","2",sys.executable,
                              str(ROOT/"tests/peers/mpi_observation.py"),str(EX),v],
                             env=env,cwd=ROOT,capture_output=True,text=True,timeout=30,check=True)
            self.assertEqual(json.loads(r.stdout)["value"],v)
    def test_native_mcp_read_only_resource(self):
        from mcp.shared.memory import create_connected_server_and_client_session
        async def run():
            p=self.p("mcp_resource_u32")
            for v in VALUES:
                server,uri=native.mcp_resource(self.doc,p,v)
                async with create_connected_server_and_client_session(server) as client:
                    await client.initialize()
                    listing=await client.list_resources()
                    self.assertEqual(len(listing.resources),1)
                    self.assertEqual(str(listing.resources[0].uri),uri)
                    response=await client.read_resource(uri)
                    self.assertEqual(len(response.contents),1)
                    self.assertEqual(json.loads(response.contents[0].text)["value"],v)
                    tools=await client.list_tools();self.assertEqual(tools.tools,[])
        asyncio.run(run())
    def soname(self,library):
        """Read DT_SONAME from the shared object's own dynamic table. Binutils option spelling
        varies between distributions and a rejected flag is indistinguishable from a library
        without a SONAME, so the loader-time name is parsed rather than asked for."""
        raw=Path(library).read_bytes()
        if raw[:4]!=b"\x7fELF" or raw[4] not in (1,2) or raw[5] not in (1,2):return None
        fmt="<" if raw[5]==1 else ">"
        wide=raw[4]==2
        head=struct.unpack_from(fmt+("HHIQQQIHHHHHH" if wide else "HHIIIIIHHHHHH"),raw,16)
        shoff,shentsize,shnum=head[5],head[10],head[11]
        sec=fmt+("IIQQQQIIQQ" if wide else "IIIIIIIIII")
        entries=[struct.unpack_from(sec,raw,shoff+index*shentsize) for index in range(shnum)]
        for sh_type,sh_offset,sh_size,sh_link in ((e[1],e[4],e[5],e[6]) for e in entries):
            if sh_type!=6 or sh_link>=len(entries):continue  # SHT_DYNAMIC, its strtab must exist
            pair=fmt+("QQ" if wide else "II")
            strings=entries[sh_link][4]
            for pos in range(sh_offset,sh_offset+sh_size,struct.calcsize(pair)):
                tag,val=struct.unpack_from(pair,raw,pos)
                if tag==0:return None  # DT_NULL ends the table
                if tag==14:
                    end=raw.index(b"\0",strings+val)
                    return raw[strings+val:end].decode()
        return None
    def stage_soname(self,library,directory):
        """A link-time path is not a loader-time name. The pinned wheel ships
        `libonnxruntime.so.1.21.0` whose `DT_SONAME` is `libonnxruntime.so.1`, so the peer's
        `DT_NEEDED` entry names a file that does not exist next to it and the loader exits 127.
        Stage the alias the loader actually asks for rather than trusting the distribution to
        carry one. Returns None when no alias is needed."""
        soname=self.soname(library)
        self.assertTrue(soname,"the pinned ONNX Runtime library must declare a DT_SONAME")
        if soname==library.name or (library.parent/soname).exists():return None
        alias=directory/soname
        os.symlink(str(library),str(alias))
        return alias
    def test_native_onnx_cpu_identity(self):
        p=self.p("onnx_cpu_identity_u32")
        include=Path(os.environ["OAIF_ORT_INCLUDE"])
        header=include/"onnxruntime_c_api.h"
        self.assertEqual(hashlib.sha256(header.read_bytes()).hexdigest(),"7783e9664bdb0b1b36145b5c8587dd1bc9a399aa000edf2e3dd03003cafc6882")
        library=os.environ.get("OAIF_ORT_LIB") or ctypes.util.find_library("onnxruntime")
        self.assertTrue(library,"ONNX Runtime native library is required")
        with tempfile.TemporaryDirectory() as td:
            peer=Path(td)/"onnx-peer"
            if Path(library).is_absolute():
                link=[library,"-Wl,-rpath,"+str(Path(library).parent)]
                staged=self.stage_soname(Path(library),Path(td))
                if staged:link.append("-Wl,-rpath,"+str(td))
            else:link=["-l:"+library]
            subprocess.run(["cc","-Wall","-Wextra","-Werror","-I",str(include),str(ROOT/"tests/peers/onnx_observation.c"),"-o",str(peer),*link],check=True,timeout=30)
            unresolved=[line for line in subprocess.run(["ldd",str(peer)],capture_output=True,text=True,check=True,timeout=10).stdout.splitlines() if "not found" in line]
            self.assertEqual([],unresolved,"the ONNX peer links a library the loader cannot resolve")
            for v in VALUES:self.assertEqual(native.onnx_cpu(self.doc,p,v,peer)["value"],v)
    def test_native_pin_and_scope_refusal(self):
        for profile in native.PROFILES:
            p=self.p(profile)
            d=copy.deepcopy(self.doc);d["description"]="Changed"
            with self.assertRaises(InvalidContract):native.check_plan(d,p,profile)
            with self.assertRaises(InvalidContract):native.plan(self.doc,"observed",profile)
