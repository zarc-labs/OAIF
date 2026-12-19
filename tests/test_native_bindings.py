"""Actual native API reference exercises. Missing dependencies fail the campaign."""
import ast,asyncio,copy,ctypes,ctypes.util,hashlib,json,os,subprocess,sys,tempfile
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
    def test_native_onnx_cpu_identity(self):
        p=self.p("onnx_cpu_identity_u32")
        self.assertIn("OAIF_ORT_INCLUDE", os.environ, "verify.yml exports the pinned ONNX Runtime header root")
        include=Path(os.environ["OAIF_ORT_INCLUDE"])
        header=include/"onnxruntime_c_api.h"
        self.assertEqual(hashlib.sha256(header.read_bytes()).hexdigest(),"7783e9664bdb0b1b36145b5c8587dd1bc9a399aa000edf2e3dd03003cafc6882")
        library=os.environ.get("OAIF_ORT_LIB") or ctypes.util.find_library("onnxruntime")
        self.assertTrue(library,"ONNX Runtime native library is required")
        candidate=Path(library)
        library=str(candidate.resolve()) if candidate.is_file() else library
        with tempfile.TemporaryDirectory() as td:
            peer=Path(td)/"onnx-peer"
            command=["cc","-Wall","-Wextra","-Werror","-I",str(include),
                     str(ROOT/"tests/peers/onnx_observation.c"),"-o",str(peer)]
            if os.name!="nt":command.append("-ldl")
            subprocess.run(command,check=True,timeout=30)
            for v in VALUES:self.assertEqual(native.onnx_cpu(self.doc,p,v,peer,library)["value"],v)
    def test_native_pin_and_scope_refusal(self):
        for profile in native.PROFILES:
            p=self.p(profile)
            d=copy.deepcopy(self.doc);d["description"]="Changed"
            with self.assertRaises(InvalidContract):native.check_plan(d,p,profile)
            with self.assertRaises(InvalidContract):native.plan(self.doc,"observed",profile)

    def test_native_refusal_reports_escape_their_own_guard(self):
        """A report raised inside the guard that provokes it can never reach the campaign.

        ``contract.fail`` raises ``InvalidContract``, which is a ``ValueError``, so a refusal
        probe that calls it from within a ``try`` guarded by ``ValueError`` or ``Exception``
        reports nothing: the guard swallows its own finding. Every such probe must call the
        report after the guarded block, as the LIN and A2A slices already do.
        """
        tree=ast.parse((ROOT/"oaif"/"native.py").read_text(encoding="utf-8"))
        swallowed=[]
        for node in ast.walk(tree):
            if not isinstance(node,ast.Try):continue
            catches=any(h.type is None for h in node.handlers) or any(
                isinstance(h.type,ast.Name) and h.type.id in ("ValueError","Exception")
                for h in node.handlers)
            if not catches:continue
            statements=[c for s in node.body for c in ast.walk(s)]
            swallowed+=[c.lineno for c in statements if isinstance(c,ast.Call)
                        and getattr(c.func,"id",None)=="fail"]
        self.assertEqual(swallowed,[],f"refusal reports swallowable by their own guard at lines {swallowed}")

    def test_native_handlers_never_catch_interpreter_signals(self):
        """No slice may swallow the exceptions that end a process.

        ``KeyboardInterrupt`` and ``SystemExit`` inherit from ``BaseException``, not ``Exception``,
        so a handler written against ``BaseException`` turns an operator's interrupt or a library's
        shutdown request into a recorded responder error and lets the exchange continue as if
        nothing happened. The two review threads that used to do this report ordinary errors and let
        the signal end the thread, which the slice then sees as a wedged or absent responder.
        """
        tree=ast.parse((ROOT/"oaif"/"native.py").read_text(encoding="utf-8"))
        broad=[]
        for node in ast.walk(tree):
            if not isinstance(node,ast.ExceptHandler) or node.type is None:continue
            named=[node.type] if isinstance(node.type,ast.Name) else (
                list(node.type.elts) if isinstance(node.type,ast.Tuple) else [])
            if any(isinstance(n,ast.Name) and n.id=="BaseException" for n in named):
                broad.append(node.lineno)
        self.assertEqual(broad,[],f"handlers catching BaseException at lines {broad}")

    def test_native_socket_binds_only_take_the_kernel_assigned_port(self):
        """Every raw socket the slices bind asks for a port instead of claiming one it probed.

        A number learned from a socket that is then closed is available to any other process for
        the whole interval before the real listener binds it, so the reported port and the port
        actually listening can differ. Binding 0 removes the window: the kernel assigns a port that
        this socket already holds. ``_loopback_port`` remains the one place a number is probed for a
        middleware that offers no public way to read its own assignment back, and this guard is
        what stops a new leg from re-introducing the probe-then-rebind shape.
        """
        tree=ast.parse((ROOT/"oaif"/"native.py").read_text(encoding="utf-8"))
        # Names the file assigns from some socket's own getsockname(), e.g. ``port=probe.getsockname()[1]``.
        borrowed=set()
        for node in ast.walk(tree):
            if not isinstance(node,ast.Assign) or len(node.targets)!=1:continue
            target=node.targets[0]
            if not isinstance(target,ast.Name):continue
            walk=node.value
            while isinstance(walk,ast.Subscript):walk=walk.value
            if isinstance(walk,ast.Call) and isinstance(walk.func,ast.Attribute) \
                    and walk.func.attr=="getsockname":
                borrowed.add(target.id)
        probed=[]
        for node in ast.walk(tree):
            if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Attribute) \
                    or node.func.attr!="bind" or not node.args:continue
            port=node.args[0]
            if not isinstance(port,ast.Tuple) or len(port.elts)<2:continue
            slot=port.elts[1]
            if isinstance(slot,ast.Constant) and slot.value==0:continue
            if isinstance(slot,ast.Name) and slot.id in borrowed:
                probed.append((node.lineno,slot.id))
                continue
            probed.append((node.lineno,ast.dump(slot)))
        self.assertEqual(probed,[],f"sockets bound to a port they did not reserve at {probed}")
        # The positive control: the guard reads real binds, so an unguarded ``bind(("127.0.0.1", 0))``
        # must be present for the empty list above to mean anything.
        self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                            and n.func.attr=="bind" for n in ast.walk(tree)),
                        "no socket bind remains in the slices, so this guard measures nothing")
