"""Actual native API reference exercises. Missing dependencies fail the campaign."""
import ast,asyncio,copy,ctypes,ctypes.util,fnmatch,hashlib,json,os,re,subprocess,sys,tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from importlib.metadata import PackageNotFoundError,version as dist_version
import unittest
from oaif.contract import ROOT,load,InvalidContract
from tools.native_pins import ONNXRUNTIME_SDK_INPUT
from tools import native

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. Every child process this module starts is routed
# through this one bounded helper, so no probe can hang the campaign (OAIF-QA-020).
try:
    from probe_bounds import GIT_BOUND_SECONDS, check_output_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, check_output_bounded

EX=ROOT/"examples/bindings/observation.yaml"
VALUES=("0","1","305419896","4294967295")

# tools/native.py is a facade over per-domain modules since the 3.0.0 split, and owner decision G-3
# (2026-12-23) quarantined the whole lane out of the shipped package into tools/, so a whole-file
# guard that parses only the facade keeps passing over a shrinking slice of the code it was written
# for. Every structural guard below walks the set instead, and names the module in what it reports.
NATIVE_MODULES=sorted((ROOT/"tools").glob("native*.py"))
# Anti-vacuity pin (lane G-3b, 2026-12-23). Until the glob above was repointed it read oaif/, where
# the lane no longer lives, and returned an EMPTY list -- so every guard in this module walked zero
# modules and reported the campaign green while parsing no source at all. The destination root holds
# exactly 22 native modules: the 21 quarantined slices, plus tools/native_headers.py, which already
# lived there and is therefore parsed by these guards from this commit onward. The cardinality is
# asserted before any guard reads the set, so a field of view that shrinks is a failure rather than
# a pass, and a set that grows is named here before it is relied on.
NATIVE_MODULE_COUNT=22
if len(NATIVE_MODULES)!=NATIVE_MODULE_COUNT:
    raise RuntimeError(f"the native lane census is {len(NATIVE_MODULES)} modules, not the pinned "
                       f"{NATIVE_MODULE_COUNT}: {[p.name for p in NATIVE_MODULES]}; every structural "
                       "guard in this module walks that set, so a mismatch means they measure nothing")

def native_text():
    """The native lane's source, concatenated in module-name order."""
    return "".join(path.read_text(encoding="utf-8") for path in NATIVE_MODULES)

def native_nodes():
    """(module name, node) for every AST node the native lane defines."""
    for path in NATIVE_MODULES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            yield path.name,node

def native_functions():
    """name -> (module, FunctionDef) for every module-level function in the lane."""
    found={}
    for path in NATIVE_MODULES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node,ast.FunctionDef):found.setdefault(node.name,(path.name,node))
    return found

def requirement_pin(distribution):
    """The exact version the review environment pins for a distribution, or None.

    Several native exercises hold for one release of a third-party library and no other: the ONNX
    Runtime header is compared byte for byte against the fetched-input record, and that record is
    itself only current while it names the pinned release. Quoting the pin from the requirement file
    the CI install reads, instead of a number written into the test, means a breakage fails naming
    the release the expectation was written against, and the text cannot drift away from what is
    installed. Both requirement files are searched, verification first, because the workflow audits
    the installed set against both of them.
    """
    for source in ("requirements-verification.txt", "requirements.txt"):
        path = ROOT / source
        if not path.is_file():
            continue
        found = re.search(r"(?mi)^" + re.escape(distribution) + r"\s*==\s*([^;\s#]+)",
                          path.read_text(encoding="utf-8"))
        if found:
            return found.group(1)
    return None


def installed_version(distribution):
    """What this interpreter resolves for a distribution, or None when it is absent.

    Kept separate from ``requirement_pin`` on purpose: the guards must see a divergence between the
    pin and the environment, so a helper that read the pin from the metadata would be blind to it.
    """
    try:
        return dist_version(distribution)
    except PackageNotFoundError:
        return None


# The fully qualified name of the SDK server class each MCP major builds. tools.native._mcp_server
# picks between them, and the round trip below asserts the one it picked is the one this
# interpreter's major offers, so a port that quietly fell back is caught rather than admired.
MCP_SERVER_CLASSES = {
    "1": {"mcp.server.fastmcp.FastMCP"},
    "2": {"mcp.server.mcpserver.server.MCPServer"},
}


def mcp_major():
    """Major of the MCP SDK this interpreter resolves, refusing to answer with nothing."""
    found = installed_version("mcp")
    if found is None:
        raise AssertionError("no MCP SDK is installed here, so the read-only resource round trip "
                             "cannot be executed; the reviewed exchange reports that as an error")
    return found.split(".", 1)[0]


def mcp_reported_server(initialized):
    """The server identity an initialize result reports, across the two spellings that field holds.

    mcp 1 names the field serverInfo and mcp 2 renamed it to server_info. The reviewed claim is that
    the answer came from the server the slice constructed, so the reader looks the identity up under
    whichever spelling the installed major uses and refuses a result carrying neither.
    """
    for spelling in ("server_info", "serverInfo"):
        info = getattr(initialized, spelling, None)
        if info is not None:
            return info.name
    raise AssertionError("the initialize result carries no server identity under either spelling, "
                         "so the round trip cannot be attributed to the server the slice built")


@asynccontextmanager
async def mcp_roundtrip_session(server):
    """One connected session over the SDK's own in-memory streams, under either installed major.

    mcp 1.x hands this to callers as mcp.shared.memory.create_connected_server_and_client_session:
    it starts the server on a pair of memory streams, runs the initialize handshake and yields the
    session. mcp 2 removed that helper and put the same machinery behind Client, which reaches an
    in-process server through the same module's stream pair and performs the same handshake when
    asked for legacy mode. Yielding the session rather than the wrapper keeps the four reviewed
    calls identical for both majors, which is what lets the slice execute instead of standing down
    when the release it was first written against is not the one installed.
    """
    try:
        from mcp.shared.memory import create_connected_server_and_client_session
    except ImportError:
        from mcp.client import Client
        async with Client(server=server, mode="legacy") as connected:
            yield connected.session
        return
    async with create_connected_server_and_client_session(server) as session:
        yield session

def refusal_rows(first_label):
    """The (reported text, reviewed text) rows of one refusal table, proven to hold live calls.

    Each table asks a pinned library to do something out of its domain and compares the reported
    ``Type: message`` against the reviewed answer. The rows used to be expression strings handed to
    ``eval``, so the label in the refusal and the expression measured were two objects that could
    drift apart. A row is now (label, the call itself, answer); this reads the file back and refuses
    a table where a row is not two string constants and a zero-argument lambda, or where the call is
    not structurally the expression its own label names.
    """
    tables=[]
    for _,node in native_nodes():
        if not isinstance(node,ast.For) or not isinstance(node.target,ast.Tuple):continue
        if [getattr(t,"id",None) for t in node.target.elts]!=["label","action","answer"]:continue
        if not isinstance(node.iter,ast.Tuple) or not node.iter.elts:continue
        tables.append(node.iter.elts)
    for rows in tables:
        parsed=[]
        for element in rows:
            if not (isinstance(element,ast.Tuple) and len(element.elts)==3):break
            label,action,answer=element.elts
            if not (isinstance(label,ast.Constant) and isinstance(label.value,str)):break
            if not isinstance(action,ast.Lambda) or action.args.args or action.args.posonlyargs \
                    or action.args.vararg or action.args.kwarg or action.args.kwonlyargs:
                raise AssertionError(f"row {label.value!r} is not a call taking no arguments")
            if not (isinstance(answer,ast.Constant) and isinstance(answer.value,str)):break
            parsed.append((label.value,action.body,answer.value))
        if parsed and parsed[0][0]==first_label:
            for label,body,answer in parsed:
                # The label is what the refusal interpolates; the body is what runs. They must be one
                # expression, compared structurally so spacing in either spelling stays acceptable.
                want=ast.dump(ast.parse(label,mode="eval").body)
                if want!=ast.dump(body):
                    raise AssertionError(f"row labelled {label!r} runs {ast.unparse(body)!r}")
            return [(label,answer) for label,_,answer in parsed]
    raise AssertionError(f"no reviewed refusal table beginning {first_label!r}")


def stub_refusal_row(case,adapter,*rows):
    """Register one stub adapter's refusal vocabulary in the module's own table, for one test.

    ``PROBE_REFUSALS`` is the registration path the real slices use, so these tests drive the shipped
    classifier rather than a copy of it, and they decide the oracle's three outcomes without any pinned
    native library present: the row says what the adapter refuses with, the action says what happened.
    """
    case.addCleanup(native.PROBE_REFUSALS.pop,adapter,None)
    native.PROBE_REFUSALS[adapter]=rows

def native_dlopen_scopes(text):
    """Each ctypes loader call in a module, with the link scope it declares and who owns it.

    ``mode`` decides whether a native library's symbols join the process namespace or stay behind the
    handle, and an omitted ``mode`` is ctypes' local default rather than a silent global, so the two
    are returned apart: a guard that conflates them cannot tell an explicit decision from none. The
    sites come back as data instead of a verdict because an empty census is a broken probe, and a
    module with no loader call at all would otherwise read as a clean one.
    """
    out = {}
    for node in ast.walk(ast.parse(text)):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
            continue
        for call in ast.walk(node):
            if isinstance(call, ast.Call) and ast.unparse(call.func) in (
                    "CDLL", "PyDLL", "ctypes.CDLL", "ctypes.PyDLL", "C.CDLL", "C.PyDLL"):
                mode = next((ast.unparse(kw.value) for kw in call.keywords if kw.arg == "mode"), None)
                # Breadth-first reaches a nested function after its enclosing one, so the deepest
                # owner is the last writer and a call never appears under two names.
                out[call.lineno] = (getattr(node, "name", None), mode, call.lineno)
    return [out[line] for line in sorted(out)]


def mpi_session_shape(text):
    """The functions that enter and leave an in-process MPI session, and whether each leave is guarded.

    MPI is entered once per process and cannot be re-entered after it is left, so the constraint the
    acceptance clause states is a fact about this file's shape: one opener, and a closer that still
    runs on the refusal paths. The guard flag is whether the ``MPI_Finalize`` call sits inside a
    ``finally`` body, which is what makes the leave independent of which path returned or raised.
    """
    shape = {}
    for fn in (n for n in ast.walk(ast.parse(text))
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
        guarded = set()
        for node in ast.walk(fn):
            if isinstance(node, ast.Try):
                for stmt in node.finalbody:
                    guarded.update(id(x) for x in ast.walk(stmt))
        opened = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.Call)
                  and getattr(n.func, "attr", None) == "MPI_Init"]
        closed = [(n.lineno, id(n) in guarded) for n in ast.walk(fn) if isinstance(n, ast.Call)
                  and getattr(n.func, "attr", None) == "MPI_Finalize"]
        if opened or closed:
            shape[fn.name] = (opened, closed)
    return shape


IMPORT_EDITS = ("sys.path.insert", "sys.path.remove", "sys.modules.pop")


def import_state_edits(text):
    """Every process-import-state edit in a module, per function, with whether each one is guarded.

    The shapes this has to tell apart are the ones a reviewer cannot see from a count: an insert with
    no undo, an undo that sits on the success path instead of in a ``finally`` (a refusal raised inside
    the slice skips it, so the path entry outlives the call), and an undo that belongs to a different
    function than its insert. Each row is therefore ``(kind, lineno, in_finally)``, keyed to the
    innermost function that encloses it, and the owner set is returned as data because an empty census
    is a broken walker rather than a clean module.
    """
    tree = ast.parse(text)
    guarded = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            for stmt in node.finalbody:
                guarded.update(id(x) for x in ast.walk(stmt))
    seen = {}
    for node in ast.walk(tree):        # breadth-first, so a nested def overwrites its enclosing one
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for call in ast.walk(node):
            if isinstance(call, ast.Call) and ast.unparse(call.func) in IMPORT_EDITS:
                seen[call.lineno] = (node.name, ast.unparse(call.func), call.lineno,
                                     id(call) in guarded)
    out = {}
    for owner, kind, line, guard in (seen[k] for k in sorted(seen)):
        out.setdefault(owner, []).append((kind, line, guard))
    return out


def environ_writes(text):
    """Assignments and mutations of ``os.environ`` visible in one module's source.

    The environment is the other half of the shared state the finding names, and a module that never
    touches it and a walker that cannot see it look the same from a bare count, so the caller feeds
    this a written-out mutation as a control before believing an empty result.
    """
    out = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                base = tgt.value if isinstance(tgt, ast.Subscript) else tgt
                if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name) \
                        and base.value.id == "os" and base.attr == "environ":
                    out.append(("assign", tgt.lineno))
        elif isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Attribute) and fn.attr in ("setdefault", "pop", "update") \
                    and isinstance(fn.value, ast.Attribute) and fn.value.attr == "environ":
                out.append((fn.attr, node.lineno))
    return out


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
    def test_native_mpi_library_loads_without_publishing_global_symbols(self):
        """No native library in the shipped module joins the process namespace, and MPI says so.

        Loading a library process-globally publishes its symbols to every later load for the rest of
        the run, and no free undoes that, so it is a host-state change the review environment should
        not make on spec: each handle this slice needs is read through the handle itself and every
        call goes through the handle's attribute, neither of which requires the global scope. The
        census is over the whole module rather than the MPI line, because the finding was that MPI was
        the one outlier and an outlier is only knowable against its peers.

        The controls matter more than the pass: a loader the walker cannot see would make an empty
        census read as a clean module, and a mode it cannot distinguish from an absent one would
        report an undeclared load as an explicit local decision.

        The census walks the family modules, because the shipped loader calls live beside the slices
        that own them and each module is reported by name.
        """
        scopes=[]
        for path in NATIVE_MODULES:
            for row in native_dlopen_scopes(path.read_text(encoding="utf-8")):
                scopes.append((path.name,)+row)
        self.assertGreaterEqual(len(scopes),2,
                                "the loader walker found no ctypes load sites in the native family, so it "
                                "cannot distinguish a local scope from no load at all")
        self.assertEqual([(mod,line) for mod,owner,mode,line in scopes if mode and "GLOBAL" in mode],[],
                         "the native family publishes native symbols into the process namespace")
        declared={owner for mod,owner,mode,line in scopes if mode}
        self.assertEqual(declared,{"mpi_local_peer"},
                         "a loader other than the MPI one declares a mode, or the MPI one lost its "
                         "explicit scope, so the family no longer has one local-scope rule")
        self.assertEqual(next(mode for mod,owner,mode,line in scopes if owner=="mpi_local_peer"),
                         "C.RTLD_LOCAL","the MPI slice stopped naming its link scope explicitly")
        for name,src in (("global",b'import ctypes\nfrom ctypes import CDLL\ndef f():\n\tCDLL("x",mode=ctypes.RTLD_GLOBAL)\n'),
                         ("undeclared",b'import ctypes\nfrom ctypes import CDLL\ndef g():\n\tCDLL("x")\n'),
                         ("aliased",b'import ctypes as C\ndef h():\n\tC.CDLL("y",mode=C.RTLD_LOCAL)\n')):
            with self.subTest(synthetic=name):
                found=native_dlopen_scopes(src.decode())
                self.assertEqual(len(found),1,f"{name}: the walker is blind to a loader it should see")
                owner,mode,line=found[0]
                if name=="global":
                    self.assertTrue(mode and "GLOBAL" in mode,
                                    f"{name}: a process-global load was census'd as {mode!r}, so the "
                                    "guard above could not fail")
                elif name=="undeclared":
                    self.assertIsNone(mode,
                                      f"{name}: an absent mode was reported as {mode!r}, so absence and "
                                      "an explicit local scope are indistinguishable")
                else:
                    self.assertEqual((owner,mode),("h","C.RTLD_LOCAL"),
                                     "the module's alias form of the loader is not census'd at all")
    def test_native_mpi_session_is_one_finalize_guarded_process(self):
        """The MPI slice opens one in-process session per run and leaves it under a guard.

        ``MPI_Init`` cannot be undone and repeated within a process, so the serialized single-use
        constraint the acceptance clause states is only a claim while nothing checks the shape that
        makes it true. This pins the three things that hold it: one opener in the whole package, one
        closer, and that the closer sits in a ``finally`` so it runs on the refusal paths too rather
        than only after a clean exchange. The census walks the family modules, which is where the
        slice now lives.
        """
        shape={}
        for path in NATIVE_MODULES:
            for owner,value in mpi_session_shape(path.read_text(encoding="utf-8")).items():
                self.assertNotIn(owner,shape,f"{owner} opens an MPI session in two family modules")
                shape[owner]=value
        self.assertEqual(sorted(shape),["mpi_local_peer"],
                         f"an MPI session is opened or closed in {sorted(shape)}, not only in the reviewed slice")
        opened,closed=shape["mpi_local_peer"]
        self.assertEqual(len(opened),1,f"the MPI slice enters the process {len(opened)} times")
        self.assertEqual([guard for _,guard in closed],[True],
                         "the MPI slice's leave is not guarded by a finally, so a refusal path can "
                         "return from the process without closing the session it opened")
        others=sorted(f"{d}/{p.name}" for d,g in (("oaif","*.py"),("tools","native*.py"))
                      for p in (ROOT/d).glob(g) if mpi_session_shape(p.read_text(encoding="utf-8")))
        self.assertEqual(others,["tools/native_accelerator.py"],
                         f"{others} open an in-process MPI session outside the reviewed slice")
        for name,src,want in (
                ("two openers",b'def a():\n\tlib.MPI_Init(None,None)\ndef b():\n\tlib.MPI_Init(None,None)\n',
                 lambda s:sorted(s)==["a","b"]),
                ("unguarded close",b'def c():\n\tlib.MPI_Init(None,None)\n\tlib.MPI_Finalize()\n',
                 lambda s:s["c"][1]==[(3,False)]),
                ("guarded close",b'def d():\n\tlib.MPI_Init(None,None)\n\ttry:\n\t\tx=1\n\tfinally:\n\t\tlib.MPI_Finalize()\n',
                 lambda s:s["d"][1]==[(6,True)])):
            with self.subTest(synthetic=name):
                got=mpi_session_shape(src.decode())
                self.assertTrue(want(got),f"{name}: the shape reader returned {got}")
    def test_native_import_state_is_restored_in_the_same_slice(self):
        """A slice that enters the interpreter's import path leaves it again, refusal paths included.

        ``sys.path`` and ``sys.modules`` are process-wide, so an entry one native profile leaves behind
        changes what a later import resolves for the rest of the run. Both slices that mutate them undo
        their work inside a ``finally``: the guard is what makes the leave independent of which path
        returned or raised, so an unguarded undo — not the undo's wording — is the failure mode pinned
        here. The environment half of the finding is measured in the same census, and its empty result
        is reported only beside a written-out mutation the walker is shown to catch. The census walks
        the family modules, which is where the two slices now live.
        """
        edits={}
        for path in NATIVE_MODULES:
            for owner,rows in import_state_edits(path.read_text(encoding="utf-8")).items():
                self.assertNotIn(owner,edits,f"{owner} mutates import state in two family modules")
                edits[owner]=rows
        self.assertEqual(sorted(edits),["_osi_sensor_view_exchange","grpc_unary_u32"],
                         f"{sorted(edits)} touch import state, not only the two reviewed slices")
        for owner,rows in edits.items():
            kinds=[k for k,_,_ in rows]
            self.assertEqual(kinds.count("sys.path.insert"),kinds.count("sys.path.remove"),
                             f"{owner} inserts into sys.path {kinds.count('sys.path.insert')} times and "
                             f"removes {kinds.count('sys.path.remove')} times")
            self.assertGreaterEqual(kinds.count("sys.modules.pop"),1,
                                    f"{owner} adds an import directory without dropping the module it loaded")
            for kind,line,guard in rows:
                if kind!="sys.path.insert":
                    self.assertTrue(guard,f"{owner}:{line} undoes {kind} outside a finally body, so a "
                                          "refusal path can leave the change installed for the run")
        others=sorted(f"{d}/{p.name}" for d,g in (("oaif","*.py"),("tools","native*.py"))
                      for p in (ROOT/d).glob(g) if import_state_edits(p.read_text(encoding="utf-8")))
        self.assertEqual(others,["tools/native_osi.py","tools/native_rpc.py"],
                         f"{others} mutate import state outside the two reviewed slices' modules")
        wrote=sorted(f"{d}/{p.name}" for d,g in (("oaif","*.py"),("tools","native*.py"))
                     for p in (ROOT/d).glob(g) if environ_writes(p.read_text(encoding="utf-8")))
        self.assertEqual(wrote,[],f"{wrote} write the process environment")
        for name,src,want in (
                ("unguarded undo",
                 'def a():\n\tsys.path.insert(0,"x")\n\ttry:\n\t\tpass\n\tfinally:\n\t\tpass\n\tsys.path.remove("x")\n',
                 lambda e:e["a"][1][2] is False),
                ("guarded undo",
                 'def b():\n\tsys.path.insert(0,"x")\n\ttry:\n\t\tpass\n\tfinally:\n\t\tsys.path.remove("x")\n',
                 lambda e:e["b"][1][2] is True),
                ("nested owner",'def c():\n\tdef inner():\n\t\tsys.modules.pop("x",None)\n',
                 lambda e:sorted(e)==["inner"]),
                ("no edits at all",'def d():\n\treturn 1\n',lambda e:e=={})):
            with self.subTest(synthetic=name):
                got=import_state_edits(src)
                self.assertTrue(want(got),f"{name}: the import-state walker returned {got}")
        self.assertEqual([k for k,_ in environ_writes('import os\ndef e():\n\tos.environ["X"]="1"\n')],
                         ["assign"],"the environment walker is blind to a written-out assignment, so the "
                         "empty census above would measure nothing")
        self.assertEqual([k for k,_ in environ_writes('import os\ndef f():\n\tos.environ.setdefault("Y","2")\n')],
                         ["setdefault"],"the environment walker is blind to a setdefault mutation")
    def test_native_mcp_read_only_resource(self):
        # Nothing here stands down on a version. The reviewed exchange is the round trip itself, and
        # mcp_roundtrip_session builds it under either installed major, so a session that cannot be
        # connected is a finding rather than a skip.
        p=self.p("mcp_resource_u32")
        served=set()
        async def exchange(v):
            server,uri=native.mcp_resource(self.doc,p,v)
            served.add(type(server).__module__+"."+type(server).__name__)
            async with mcp_roundtrip_session(server) as client:
                initialized=await client.initialize()
                listing=await client.list_resources()
                self.assertEqual(len(listing.resources),1)
                self.assertEqual(str(listing.resources[0].uri),uri)
                response=await client.read_resource(uri)
                self.assertEqual(len(response.contents),1)
                self.assertEqual(json.loads(response.contents[0].text)["value"],v)
                tools=await client.list_tools();self.assertEqual(tools.tools,[])
            return initialized
        answered=None
        for v in VALUES:
            answered=asyncio.run(exchange(v))
        # The positive controls: the answer names the server the slice built, so the four calls above
        # travelled the transport instead of being answered locally, and one interpreter reported the
        # one SDK server class its own major offers.
        self.assertEqual(mcp_reported_server(answered),"OAIF synthetic observation")
        self.assertEqual(served,MCP_SERVER_CLASSES[mcp_major()])
    def test_native_onnx_cpu_identity(self):
        p=self.p("onnx_cpu_identity_u32")
        record=ONNXRUNTIME_SDK_INPUT
        pin=requirement_pin("onnxruntime")
        # The header root is a CI-exported input, not a slice fact: off-CI the variable is simply
        # absent, and an absent input is a runner-setup finding, not a broken slice. Skip with the
        # reason on the record -- the missing variable, the workflow step that produces it, and the
        # local bootstrap that reproduces it -- so the leg is visible as skipped in the campaign
        # output instead of failing as a defect or passing silently. With the variable exported (by
        # CI, or by tools/native_headers.py followed by sourcing the lines it prints), every
        # assertion below runs unchanged.
        if "OAIF_ORT_INCLUDE" not in os.environ:
            self.skipTest(
                "OAIF_ORT_INCLUDE is not exported, so the ONNX Runtime native header leg cannot "
                "run: the 'Acquire pinned ONNX Runtime SDK test inputs' step of "
                ".github/actions/native-verification/action.yml downloads, verifies and exports the header root for "
                f"the pinned onnxruntime=={pin}; off-CI, run `python tools/native_headers.py` and "
                "export the lines it prints. The leg is covered by the required consolidated "
                "verification verdict job in CI.")
        include=Path(os.environ["OAIF_ORT_INCLUDE"])
        header=include/record["header_name"]
        digest=hashlib.sha256(header.read_bytes()).hexdigest()
        self.assertEqual(digest,record["header_sha256"],
                         f"the single fetched-input record expects {record['header_sha256']} for the "
                         f"onnxruntime=={record['version']} header, but {header} under the exported "
                         f"root hashes to {digest}")
        self.assertEqual(header.stat().st_size,record["header_bytes"],
                         f"the record says the onnxruntime=={record['version']} header is "
                         f"{record['header_bytes']} bytes, {header} is {header.stat().st_size}")
        # The fetched header says what it needs. Deriving the closure from the file rather than from a
        # list typed beside it is what makes this a gate: a release that quotes one more sibling fails
        # here naming that header, instead of failing in the compile below where the cause reads as a
        # broken toolchain.
        quoted=set(re.findall(r'^\s*#\s*include "([^"]+)"',
                              header.read_text(encoding="utf-8",errors="surrogateescape"),
                              flags=re.M))
        self.assertEqual(quoted,set(record["include_siblings"]),
                         f"onnxruntime {record['version']} quotes {sorted(quoted)} from its own "
                         f"directory while the record carries {sorted(record['include_siblings'])}")
        for name,row in sorted(record["include_siblings"].items()):
            with self.subTest(header=name):
                sibling=include/name
                self.assertTrue(sibling.is_file(),
                                f"the exported root has no {name}, which onnxruntime "
                                f"{record['version']} includes by quoted path")
                self.assertEqual(hashlib.sha256(sibling.read_bytes()).hexdigest(),row["sha256"],
                                 f"the fetched {name} is not the bytes the record pins for "
                                 f"onnxruntime {record['version']}")
                self.assertEqual(sibling.stat().st_size,row["bytes"],
                                 f"the record says {name} is {row['bytes']} bytes at "
                                 f"onnxruntime {record['version']}, it is {sibling.stat().st_size}")
        library=os.environ.get("OAIF_ORT_LIB") or ctypes.util.find_library("onnxruntime")
        self.assertTrue(library,f"the native library for the pinned onnxruntime=={pin} is required")
        # The workflow resolved the library through the record's own glob, so the name it exported
        # has to answer to it: a wheel that carries a different shared object is a different release.
        self.assertTrue(fnmatch.fnmatch(Path(library).name,record["library_glob"]),
                        f"the exported native library {Path(library).name} is not what the record "
                        f"globs for onnxruntime=={record['version']}: {record['library_glob']}")
        candidate=Path(library)
        library=str(candidate.resolve()) if candidate.is_file() else library
        with tempfile.TemporaryDirectory() as td:
            peer=Path(td)/"onnx-peer"
            command=["cc","-Wall","-Wextra","-Werror","-I",str(include),
                     str(ROOT/"tests/peers/onnx_observation.c"),"-o",str(peer)]
            if os.name!="nt":command.append("-ldl")
            subprocess.run(command,check=True,timeout=30)
            for v in VALUES:self.assertEqual(
                native.onnx_cpu(self.doc,p,v,peer,library,record["version_prefix"])["value"],v)
    def test_native_library_pins_are_quoted_not_prose(self):
        """Every release a native guard names is read from the pins the CI install actually uses.

        A refusal message or digest expectation that quotes a version only carries weight while the
        quoted string comes from the requirement file the workflow installs and audits; a number typed
        into the test is prose that reads like a pin and is not one. The two negative controls below are
        what make the passes above mean something: unanchored, a name fragment would borrow a real
        pin from a longer distribution name, and a resolver that reported a version for an absent
        distribution could not tell a missing library from a divergent one.
        """
        for distribution in ("mcp", "onnxruntime"):
            with self.subTest(distribution=distribution):
                pin = requirement_pin(distribution)
                self.assertTrue(pin, f"{distribution} has no exact pin left for the guards to quote")
                self.assertRegex(pin, r"^[0-9][0-9A-Za-z.+-]*$",
                                 f"{distribution}'s pin is not a bare exact version, so a guard "
                                 "quoting it would name no release")
        self.assertIsNone(requirement_pin("runtime"),
                          "the pin matcher is not anchored to a line start: a name fragment borrowed "
                          "the onnxruntime pin")
        self.assertIsNone(installed_version("oaif-native-pin-probe"),
                          "an absent distribution reports a version, so a guard cannot tell a missing "
                          "library from a divergent one")

    def test_native_mcp_exchange_reports_no_skip_for_either_major(self):
        """The ported round trip is written against both MCP majors and stands down for neither.

        The declined migration refused mcp 2 because the reviewed helper the slice drove was removed
        there. A port that answered by skipping the slice when the installed major was not the pinned
        one would keep the campaign green while proving nothing, so this guard holds the four things
        that make the port real: the product reaches both server classes, the harness reaches both
        session mechanisms, and the MCP test method contains no skip of any kind.
        """
        shipped=native_text()
        for spelling in ("from mcp.server.mcpserver import MCPServer",
                         "from mcp.server.fastmcp import FastMCP"):
            with self.subTest(server_import=spelling):
                self.assertIn(spelling,shipped,
                              "the native lane no longer builds the server one MCP major offers, so "
                              "resource slice is single-major again")
        here=(ROOT/"tests"/"test_native_bindings.py").read_text(encoding="utf-8")
        for mechanism in ("create_connected_server_and_client_session",
                          'Client(server=server, mode="legacy"'):
            with self.subTest(session_mechanism=mechanism):
                self.assertIn(mechanism,here,
                              "the in-memory session harness no longer offers the mechanism one MCP "
                              "major uses, so the round trip cannot run there")
        tree=ast.parse(here)
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)
                    and n.name=="test_native_mcp_read_only_resource")
        escaped=[ast.unparse(n) for n in ast.walk(method) if isinstance(n,ast.Call)
                 and getattr(n.func,"attr",None) in ("skipTest","skip")]
        self.assertEqual(escaped,[],f"the ported MCP exchange stands down at {escaped}")

    def test_native_onnxruntime_header_record_is_the_one_digest_source(self):
        """The fetched ONNX Runtime header has exactly one recorded digest, and it names the pin.

        The migration this replaces left the same digest written twice: once in the workflow step that
        downloads and verifies the header, once in the test that re-checks what it compiled against.
        Two copies agree only while nobody edits one, so the record now holds it alone and the rest of
        the tree is scanned for a second copy. The version coupling is the other half: the header URL,
        the digest and the wheel's library glob are one migration, so a record left naming an older
        release than the requirement pin is refused instead of silently downloading the old header.
        """
        record=ONNXRUNTIME_SDK_INPUT
        pin=requirement_pin(record["distribution"])
        self.assertEqual(record["version"],pin,
                         f"the fetched-input record describes onnxruntime {record['version']} while "
                         f"requirements-verification.txt pins {pin}: the header URL, its SHA-256 and "
                         "the native library glob move with the pin row as one unit")
        self.assertRegex(record["header_sha256"],r"^[0-9a-f]{64}$",
                         "the record's header digest is not a lowercase SHA-256, so the workflow's "
                         "checksum step compares nothing meaningful")
        self.assertGreater(record["header_bytes"],100_000,
                           "the record no longer describes a full public C API header")
        series=".".join(record["version"].split(".")[:2])
        self.assertIn(f"/v{record['version']}/",record["header_url"],
                      "the header URL does not name the release the record claims")
        self.assertEqual(record["library_glob"],f"libonnxruntime.so.{series}*",
                         "the wheel's library glob did not move with the pinned release")
        self.assertEqual(record["version_prefix"],f"{series}.",
                         "the runtime version prefix the review peer checks did not move with the pin")
        digests={"onnxruntime_c_api.h":record["header_sha256"]}
        digests.update({name:row["sha256"] for name,row in record["include_siblings"].items()})
        for name,row in sorted(record["include_siblings"].items()):
            with self.subTest(header=name):
                self.assertRegex(row["sha256"],r"^[0-9a-f]{64}$",
                                 f"the record's digest for {name} is not a lowercase SHA-256")
                self.assertGreater(row["bytes"],1_000,
                                   f"the record no longer describes a full {name}")
                self.assertIn(f"/v{record['version']}/",row["url"],
                              f"the URL for {name} does not name the release the record claims")
        listed=check_output_bounded(["git","ls-files","-z"],cwd=ROOT,bound=GIT_BOUND_SECONDS)
        tracked=[rel for rel in listed.decode("utf-8","surrogateescape").split("\0") if rel]
        blobs={rel:(ROOT/rel).read_bytes() for rel in tracked if (ROOT/rel).is_file()}
        for name,digest in sorted(digests.items()):
            needle=digest.encode()
            holders=sorted(rel for rel,raw in blobs.items() if needle in raw)
            self.assertEqual(holders,["tools/native_pins.py"],
                             f"the fetched digest for {name} is written in {len(holders)} places "
                             f"{holders}; one record is the point of this gate")
        workflow=(ROOT/".github"/"actions"/"native-verification"/"action.yml").read_text(encoding="utf-8")
        marker="- name: Acquire pinned ONNX Runtime SDK test inputs"
        self.assertIn(marker,workflow,"the workflow no longer fetches the ONNX Runtime header")
        step=workflow.split(marker,1)[1].split("- name:",1)[0]
        self.assertIn("tools.native_pins",step,
                      "the fetch step no longer reads the record, so it restates the pin it verifies")
        self.assertIn("include_siblings",step,
                      "the fetch step no longer walks the record's include closure, so a release that "
                      "quotes a new sibling cannot compile against what this step downloaded")
        for digest in sorted(digests.values()):
            self.assertNotIn(digest,step,"the fetch step carries a digest literal again")

    def test_native_flatbuffers_refusal_names_both_releases(self):
        """The kept FlatBuffers pin reports what it holds and what it found.

        FlatBuffers 25.2.10 stays pinned because the encoded buffer below is that release's recorded
        evidence, so a divergent install is a finding a reader has to be able to interpret: naming only
        "the pinned SDK is required" leaves the reader guessing whether the tree moved or the
        environment never carried the pin. This drives the guard with a deliberate wrong release rather
        than trusting the one installed, so both halves of the sentence are checked on every run.
        """
        import flatbuffers
        p=self.p("flatbuffers_table_u32")
        held=getattr(flatbuffers,"__version__",None)
        wrong="24.3.22"
        self.assertNotEqual(wrong,native._FLATBUFFERS_SDK,
                            "the probe release collides with the pinned one")
        try:
            flatbuffers.__version__=wrong
            with self.assertRaises(InvalidContract) as caught:
                native.flatbuffers_u32(self.doc,p,"1")
        finally:
            flatbuffers.__version__=held
        reported=str(caught.exception)
        self.assertIn(native._FLATBUFFERS_SDK,reported,
                      f"the refusal does not name the release it holds: {reported}")
        self.assertIn(wrong,reported,
                      f"the refusal does not name the release it found: {reported}")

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
        swallowed=[]
        for module,node in native_nodes():
            if not isinstance(node,ast.Try):continue
            catches=any(h.type is None for h in node.handlers) or any(
                isinstance(h.type,ast.Name) and h.type.id in ("ValueError","Exception")
                for h in node.handlers)
            if not catches:continue
            statements=[c for s in node.body for c in ast.walk(s)]
            swallowed+=[(module,c.lineno) for c in statements if isinstance(c,ast.Call)
                        and getattr(c.func,"id",None)=="fail"]
        self.assertEqual(swallowed,[],f"refusal reports swallowable by their own guard at {swallowed}")

    def test_native_refusal_vocabulary_is_per_adapter(self):
        """One exception name is a refusal only for the adapter whose row declares it.

        The oracle ended in a bare ``except Exception: return True``, so any probe that blew up on
        anything at all was recorded as the pinned library refusing the input. Two stub rows carrying
        different vocabularies prove the answer is now the adapter's own: the same ``ValueError`` is a
        refusal for the row that declares it and a reported failure for the row that does not.
        """
        stub_refusal_row(self,"oaif-value-refuser",("builtins","ValueError"))
        stub_refusal_row(self,"oaif-type-refuser",("builtins","TypeError"))
        refused=lambda:(_ for _ in ()).throw(ValueError("outside the reviewed domain"))
        self.assertTrue(native._refused(refused,"oaif-value-refuser"),
                        "a probe refused by the name its adapter declares must count as a refusal")
        with self.assertRaises(InvalidContract) as caught:
            native._refused(refused,"oaif-type-refuser")
        reported=str(caught.exception)
        self.assertIn("ValueError",reported)
        self.assertIn("oaif-type-refuser",reported,
                      f"the report does not name the adapter whose row the probe missed: {reported}")

    def test_native_refusal_probe_reports_an_unrelated_failure(self):
        """A name no row declares fails the oracle instead of quietly counting as a refusal.

        This is the whole defect: under the catch-all a ``RuntimeError`` from a broken runner, an
        ``OSError`` from a vanished fixture or a ``MemoryError`` all arrived as "the library refused
        this input", so the leg passed having measured nothing. The report has to carry the exception
        name and its text, because that is the only thing that identifies which leg went wrong.
        """
        stub_refusal_row(self,"oaif-narrow-row",("builtins","ValueError"))
        for unrelated in (RuntimeError("the runner is broken"),OSError("no fixture here")):
            with self.subTest(name=type(unrelated).__name__), self.assertRaises(InvalidContract) as caught:
                native._refused(lambda exc=unrelated:(_ for _ in ()).throw(exc),"oaif-narrow-row")
            reported=str(caught.exception)
            self.assertIn(type(unrelated).__name__,reported)
            self.assertIn(str(unrelated),reported,
                          f"the report loses the text that identifies the failure: {reported}")

    def test_native_refusal_probe_cannot_declare_a_broken_probe_name(self):
        """A row cannot launder a broken runner, and a broad row stays bounded by its measured text.

        ``BROKEN_PROBE`` holds the names that can only mean the probe never reached its library. A row
        naming one of them would turn a slice with an unimportable dependency into a wall of recorded
        refusals, so the declaration itself is refused before any probe runs -- and the carve-out still
        wins over an adapter that declares ``Exception``, which is the shape the scapy row has to take
        because the pinned model refuses with a bare ``Exception``. That row is the one place a name
        carries no information, so its measured refusal text is part of the declaration: a broad row
        answering with some other ``Exception`` is an unrelated failure, not a refusal.
        """
        stub_refusal_row(self,"oaif-laundered-row",("builtins","NameError"))
        with self.assertRaises(InvalidContract) as caught:
            native._refused(lambda: None,"oaif-laundered-row")
        self.assertIn("broken-probe",str(caught.exception),
                      "declaring a broken-probe name as a refusal must be reported as a bad declaration")
        stub_refusal_row(self,"oaif-broad-row",("builtins","Exception"))
        with self.assertRaises(InvalidContract) as caught:
            native._refused(lambda:(_ for _ in ()).throw(ImportError("the dependency is absent")),"oaif-broad-row")
        self.assertIn("before the pinned library answered",str(caught.exception))
        stub_refusal_row(self,"oaif-text-row",("builtins","Exception","missing Ether layer"))
        self.assertTrue(native._refused(lambda:(_ for _ in ()).throw(Exception("missing Ether layer")),"oaif-text-row"),
                        "the measured refusal itself still has to count as a refusal")
        with self.assertRaises(InvalidContract) as caught:
            native._refused(lambda:(_ for _ in ()).throw(Exception("a different failure")),"oaif-text-row")
        self.assertIn("missing Ether layer",str(caught.exception),
                      f"a broad row must report the text it required: {caught.exception}")

    def test_native_refusal_probe_never_counts_its_own_report_as_a_refusal(self):
        """The checker's own report cannot be mistaken for a library refusal.

        ``contract.fail`` raises ``InvalidContract``, which is a ``ValueError``, and several rows declare
        ``ValueError`` because their pinned library really does refuse with it. Under the catch-all a
        report raised inside a probe was swallowed by that same row and recorded as a refusal -- the
        guard eating its own finding, which the guard above this one exists to prevent.
        """
        stub_refusal_row(self,"oaif-self-report",("builtins","ValueError"))
        with self.assertRaises(InvalidContract) as caught:
            native._refused(lambda: native.fail("native","the slice found a real defect"),"oaif-self-report")
        self.assertIn("the slice found a real defect",str(caught.exception),
                      "the swallowed report must still reach the campaign")

    def test_native_refusal_probes_name_a_declared_adapter(self):
        """Every refusal probe names the adapter it drives, and every declared row drives a probe.

        A call site that names nothing is the catch-all returning by another door: the classifier would
        be checking a probe against a vocabulary nobody measured. Reading the lane's own call sites
        keeps a future native leg from registering a row nothing uses or using a name nothing declares,
        and keeps each row a shape the resolver can actually read. Since the 3.0.0 split the probes sit
        in the per-domain modules behind the ``tools/native.py`` facade, so the census walks the module
        set the header declares and names the module in what it reports.
        """
        named=[]
        for path in NATIVE_MODULES:
            tree=ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not (isinstance(node,ast.Call) and getattr(node.func,"id",None)=="_refused"):continue
                self.assertEqual(len(node.args),2,
                                 f"the refusal probe at {path.name}:{node.lineno} names no adapter")
                adapter=node.args[1]
                self.assertTrue(isinstance(adapter,ast.Constant) and isinstance(adapter.value,str),
                                f"the refusal probe at {path.name}:{node.lineno} does not name its adapter with a literal")
                named.append(adapter.value)
        self.assertTrue(named,
                         "the census found no refusal probe in the native lane, so this guard measures nothing")
        self.assertEqual(sorted(set(named)),sorted(native.PROBE_REFUSALS),
                         "the adapters the probes name and the adapters the table declares must be one set")
        for adapter,rows in native.PROBE_REFUSALS.items():
            for row in rows:
                self.assertIn(len(row),(2,3),f"the {adapter} row {row!r} is not (module, name[, text])")
                self.assertTrue(all(isinstance(part,str) for part in row),
                                f"the {adapter} row {row!r} holds a non-text part")

    def test_native_handlers_never_catch_interpreter_signals(self):
        """No slice may swallow the exceptions that end a process.

        ``KeyboardInterrupt`` and ``SystemExit`` inherit from ``BaseException``, not ``Exception``,
        so a handler written against ``BaseException`` turns an operator's interrupt or a library's
        shutdown request into a recorded responder error and lets the exchange continue as if
        nothing happened. The two review threads that used to do this report ordinary errors and let
        the signal end the thread, which the slice then sees as a wedged or absent responder.
        """
        broad=[]
        for module,node in native_nodes():
            if not isinstance(node,ast.ExceptHandler) or node.type is None:continue
            named=[node.type] if isinstance(node.type,ast.Name) else (
                list(node.type.elts) if isinstance(node.type,ast.Tuple) else [])
            if any(isinstance(n,ast.Name) and n.id=="BaseException" for n in named):
                broad.append((module,node.lineno))
        self.assertEqual(broad,[],f"handlers catching BaseException at {broad}")

    def test_native_socket_binds_only_take_the_kernel_assigned_port(self):
        """Every raw socket the slices bind asks for a port instead of claiming one it probed.

        A number learned from a socket that is then closed is available to any other process for
        the whole interval before the real listener binds it, so the reported port and the port
        actually listening can differ. Binding 0 removes the window: the kernel assigns a port that
        this socket already holds. No slice binds a raw socket to a number it probed any more; the two
        legs whose pinned release reports no assignment take their port from ``_loopback_port``, and that
        helper is the only place left that releases one, which the probe-naming and rebind guards below
        pin. This guard is what stops a new leg from re-introducing the probe-then-rebind shape.
        """
        # Names a module assigns from some socket's own getsockname(), e.g. ``port=probe.getsockname()[1]``.
        # Scoped per module: ``borrowed`` is a name, and two files may reuse one for different things.
        borrowed={module:set() for module,_ in native_nodes()}
        for module,node in native_nodes():
            if not isinstance(node,ast.Assign) or len(node.targets)!=1:continue
            target=node.targets[0]
            if not isinstance(target,ast.Name):continue
            walk=node.value
            while isinstance(walk,ast.Subscript):walk=walk.value
            if isinstance(walk,ast.Call) and isinstance(walk.func,ast.Attribute) \
                    and walk.func.attr=="getsockname":
                borrowed[module].add(target.id)
        probed=[]
        seen_bind=False
        for module,node in native_nodes():
            if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Attribute) \
                    or node.func.attr!="bind" or not node.args:continue
            seen_bind=True
            port=node.args[0]
            if not isinstance(port,ast.Tuple) or len(port.elts)<2:continue
            slot=port.elts[1]
            if isinstance(slot,ast.Constant) and slot.value==0:continue
            if isinstance(slot,ast.Name) and slot.id in borrowed[module]:
                probed.append((module,node.lineno,slot.id))
                continue
            probed.append((module,node.lineno,ast.dump(slot)))
        self.assertEqual(probed,[],f"sockets bound to a port they did not reserve at {probed}")
        # The positive control: the guard reads real binds, so an unguarded ``bind(("127.0.0.1", 0))``
        # must be present for the empty list above to mean anything.
        self.assertTrue(seen_bind,
                        "no socket bind remains in the slices, so this guard measures nothing")

    def test_native_reports_no_pinned_expression_as_text(self):
        """The slices never hand a string to the interpreter to find out what a call does.

        Expression text evaluated at runtime is invisible to a reader and to a refactor: renaming
        ``dv`` or ``cu`` leaves a string that no longer names anything, and the refusal it produces
        then describes a call the file does not contain. Every reviewed out-of-domain case is now a
        real expression in a table row, so this guard is what keeps the property global.

        The same reading of the file holds a second property of the same family, that a slice which
        publishes what a transport, tool or library handed back has first compared it with what it
        sent. A slice hands ``_result`` either the checked observation ``n`` -- then no delivery can
        contradict it -- or some other expression, and that expression is only the same observation
        if the leg ties it to ``n`` with a ``fail("native", ...)`` guard written before the hand-off.
        A delivery-completeness check alone proves one value arrived, not that the observation
        crossed intact, which is the whole reason a binding reference slice exists. The candidate set
        comes from the ``_result`` sites in every module of the lane, so a leg added later is measured
        on the day it is written and a guard deleted from one that is already there fails naming that
        leg. The two
        samples at the end are what make the pass mean the scan works: the same reader has to accept
        the guard and miss its absence.
        """
        dynamic=[]
        for module,node in native_nodes():
            if not isinstance(node,ast.Call):continue
            name=getattr(node.func,"id",None) or getattr(node.func,"attr",None)
            if name in ("eval","exec","compile"):dynamic.append((module,node.lineno,name))
        self.assertEqual(dynamic,[],f"expressions evaluated from text at {dynamic}")

        def reads(node):
            """The names an expression reads, dropping the callable of a plain call."""
            got={n.id for n in ast.walk(node) if isinstance(n,ast.Name)}
            for n in ast.walk(node):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):got.discard(n.func.id)
            return got

        def bound(leg):
            """Every name the leg binds itself, its parameters included."""
            out={a.arg for a in (*leg.args.posonlyargs,*leg.args.args,*leg.args.kwonlyargs)}
            for node in ast.walk(leg):
                if isinstance(node,ast.Assign):targets=node.targets
                elif isinstance(node,(ast.AugAssign,ast.AnnAssign,ast.NamedExpr,ast.For,
                                     ast.comprehension)):targets=[node.target]
                else:continue
                for target in targets:
                    out|={x.id for x in ast.walk(target) if isinstance(x,ast.Name)}
            return out

        def observation_names(leg,delivered):
            """Names the leg binds from the checked observation, so a guard may tie to those."""
            hot={"n"}
            for _ in range(8):
                moved=False
                for node in ast.walk(leg):
                    if not isinstance(node,ast.Assign) or len(node.targets)!=1:continue
                    targets={x.id for x in ast.walk(node.targets[0])
                             if isinstance(x,ast.Name)}-delivered
                    if targets and not targets<=hot and reads(node.value)&hot:
                        hot|=targets;moved=True
                if not moved:break
            return hot-delivered-{"n"}

        def tied(leg,site):
            """The delivered-value guard this result site has in front of it, or None."""
            handed=site.args[2]
            delivered=reads(handed)&bound(leg)-{"n"}
            if isinstance(handed,ast.Name) and handed.id=="n":return "sent"
            # A leg that hands over a value no local name holds got it from a call expression, so any
            # name it bound itself counts; the guard then has to name the observation outright.
            side=delivered or bound(leg)
            hot=observation_names(leg,delivered)
            wanted=hot|{"n"} if delivered else {"n"}
            for node in ast.walk(leg):
                if not isinstance(node,ast.If) or node.lineno>=site.lineno:continue
                if not any(getattr(c.func,"id",None)=="fail" and len(c.args)>1
                           and getattr(c.args[0],"value",None)=="native"
                           for st in node.body for c in ast.walk(st)
                           if isinstance(c,ast.Call) and c.args):continue
                for comparison in (c for c in ast.walk(node.test) if isinstance(c,ast.Compare)):
                    sides=[comparison.left]+list(comparison.comparators)
                    for member in sides:
                        others=set().union(*[reads(s) for s in sides if s is not member])
                        if reads(member)&side and others&wanted:return ast.unparse(node.test)
            return None

        def scan(source):
            """(unguarded sites, slices publishing a delivered value, slices publishing ``n``)."""
            parsed=ast.parse(source)
            unguarded=[];consumers=0;returned=0
            for leg in (f for f in parsed.body if isinstance(f,ast.FunctionDef)):
                for site in (c for c in ast.walk(leg) if isinstance(c,ast.Call)
                             and getattr(c.func,"id",None)=="_result" and len(c.args)==3):
                    guard=tied(leg,site)
                    if guard=="sent":returned+=1
                    elif guard is None:
                        unguarded.append(f"{leg.name}:{site.lineno} hands _result "
                                         f"{ast.unparse(site.args[2])} with no guard before it")
                    else:consumers+=1
            return unguarded,consumers,returned

        unguarded=[];consumers=0;returned=0
        for path in NATIVE_MODULES:
            found=scan(path.read_text(encoding="utf-8"))
            unguarded+=[f"{path.name}: {row}" for row in found[0]]
            consumers+=found[1];returned+=found[2]
        self.assertEqual(unguarded,[],f"delivered values published without an observation guard: {unguarded}")
        # The controls: the reader has to see a guard when one is there and miss the leg when it is
        # not, and both result shapes have to occur in the file it is reading.
        guarded=('def leg(contract,p,value):\n'
                 '    p=check_plan(contract,p,"x");n=checked_value(contract,p,value)\n'
                 '    got=transport()\n'
                 '    if got!=n:fail("native","delivered differs from the observation")\n'
                 '    return _result(contract,p,got)\n')
        naked=('def leg(contract,p,value):\n'
               '    p=check_plan(contract,p,"x");n=checked_value(contract,p,value)\n'
               '    got=transport()\n'
               '    return _result(contract,p,got)\n')
        self.assertEqual(scan(guarded)[0],[],"the reader misses a guard written in the house idiom")
        self.assertEqual(len(scan(naked)[0]),1,"the reader accepts a delivered value it never compares")
        self.assertTrue(consumers,"no slice publishes a delivered value, so the guard measures nothing")
        self.assertTrue(returned,"no slice publishes the checked observation, so neither shape is read")

    def test_native_cuda_handle_wrapper_refusals_are_live_calls(self):
        """The six wrapper-domain cases the CUDA host slice reports on."""
        self.assertEqual(refusal_rows("dv.CUdevice(2**64)"),[
            ("dv.CUdevice(2**64)","OverflowError: Python int too large to convert to C long"),
            ("dv.CUstream(-1)","OverflowError: can't convert negative value to unsigned PY_LONG_LONG"),
            ("dv.CUstream(2**64)","OverflowError: Python int too large to convert to C unsigned long"),
            ("dv.CUdeviceptr(-1)","OverflowError: can't convert negative value to unsigned PY_LONG_LONG"),
            ("dv.CUdevice(None)","TypeError: an integer is required"),
            ("dv.CUstream('x')","TypeError: an integer is required")])

    def test_native_cuda_error_code_refusals_are_live_calls(self):
        """The seven error-table domain cases, which mix the runtime and driver enumerations."""
        self.assertEqual(refusal_rows("rt.cudaGetErrorName(-1)"),[
            ("rt.cudaGetErrorName(-1)","OverflowError: value too large to convert to enum cudaError"),
            ("rt.cudaGetErrorName('nope')","ValueError: invalid literal for int() with base 10: 'nope'"),
            ("dv.CUresult(35)","ValueError: 35 is not a valid CUresult"),
            ("dv.CUresult(-1)","ValueError: -1 is not a valid CUresult"),
            ("rt.cudaError_t(999999)","ValueError: 999999 is not a valid cudaError_t"),
            ("rt.cudaError_t('x')","ValueError: x is not a valid cudaError_t"),
            ("dv.CUmemorytype(9)","ValueError: 9 is not a valid CUmemorytype")])

    def test_native_cuda_ptx_version_refusals_are_live_calls(self):
        """The four PTX header cases, including the one whose answer interpolates a byte literal."""
        self.assertEqual(refusal_rows("cu.get_ptx_ver(b'.version 8.5')"),[
            ("cu.get_ptx_ver(b'.version 8.5')","TypeError: cannot use a string pattern on a bytes-like object"),
            ("cu.get_ptx_ver('no directive')","ValueError: No .version directive found in PTX source. Is it a valid PTX?"),
            ("cu.get_minimal_required_cuda_ver_from_ptx_ver('99.9')","ValueError: Unknown or unsupported PTX ISA version: 99.9"),
            ("cu.get_minimal_required_cuda_ver_from_ptx_ver(b'8.5')","ValueError: Unknown or unsupported PTX ISA version: b'8.5'")])

    def test_native_rocm_argument_type_refusals_are_live_calls(self):
        """The seven HIP argument-domain cases the ROCm host slice reports on."""
        self.assertEqual(refusal_rows("hip.hipGetErrorName(1)"),[
            ("hip.hipGetErrorName(1)","TypeError: argument 'hip_error' must be of type '_hipError_t__Base'"),
            ("hip.hipGetErrorString('x')","TypeError: argument 'hipError' must be of type '_hipError_t__Base'"),
            ("hip.hipDeviceGetAttribute(0,0)","TypeError: argument 'attr' must be of type '_hipDeviceAttribute_t__Base'"),
            ("hip.hipStreamCreate(0)","TypeError: hipStreamCreate() takes no arguments (1 given)"),
            ("hip.hipError_t(4242)","ValueError: 4242 is not a valid hipError_t"),
            ("hip.hipError_t('x')","ValueError: 'x' is not a valid hipError_t"),
            ("hip.hipMemcpyKind(999)","ValueError: 999 is not a valid hipMemcpyKind")])

    def test_native_rocm_pointer_wrapper_refusals_are_live_calls(self):
        """The five pointer/event/stream wrapper cases, whose texts come from the vendored layer."""
        self.assertEqual(refusal_rows("hip.hipDeviceptr_t('x')"),[
            ("hip.hipDeviceptr_t('x')","TypeError: unsupported input type: '<class 'str'>'"),
            ("hip.hipStream_t(1.5)","TypeError: unsupported input type: '<class 'float'>'"),
            ("hip.hipDeviceptr_t(2**64)","OverflowError: Python int too large to convert to C unsigned long"),
            ("hip.hipEvent_t(2**80)","OverflowError: Python int too large to convert to C unsigned long"),
            ("hip.hipStream_t(2**64)","OverflowError: Python int too large to convert to C unsigned long")])

    def test_native_broad_handlers_record_what_they_caught(self):
        """A handler written against Exception either names the exception or is paired with a probe guard.

        Discarding the exception object is what lets a renamed dependency read as the pinned library
        refusing an input: the recorded outcome is a bare boolean, so an AttributeError from a changed
        signature and a ValueError from a real domain refusal look identical in the campaign. Each
        handler now binds the exception and puts its class name in what it records, or it sits behind a
        BROKEN_PROBE handler that reports the names which can only mean the probe itself broke.
        """
        silent=[]
        broad_seen=False
        for module,node in native_nodes():
            if not isinstance(node,ast.Try):continue
            for handler in node.handlers:
                if not (isinstance(handler.type,ast.Name) and handler.type.id=="Exception"):continue
                broad_seen=True
                used=handler.name is not None and any(
                    isinstance(n,ast.Name) and n.id==handler.name
                    for statement in handler.body for n in ast.walk(statement))
                guarded=any(h.type is not None and "BROKEN_PROBE" in ast.unparse(h.type)
                            for h in node.handlers if h is not handler)
                if not (used or guarded):silent.append((module,handler.lineno))
        self.assertEqual(silent,[],f"handlers discarding the exception they caught at {silent}")
        # Positive control: broad handlers exist, so an empty list above is a statement about them.
        self.assertTrue(broad_seen,
                        "no broad handler remains in the slices, so this guard measures nothing")

    def test_native_library_presence_is_recorded_never_a_verdict(self):
        """The binding-layer slices measure the loader but are decided by the reviewed library texts.

        The CUDA leg used to refuse the moment ctypes.util found cudart or cuda, before measuring
        anything. That made the recorded outcome of a frozen candidate depend on a package the
        contract never mentions, and it was wrong twice over: a runtime library present on a machine
        with no accelerator still reaches no device, and the pinned layer searches for its own soname
        spellings, so the loader can resolve a library the layer then refuses to open. Presence is now
        recorded per profile under ENVIRONMENT and written into the drift message it would explain.
        """
        functions=native_functions()
        recorded=[]
        for name in ("_cuda_host_bindings_exchange","_rocm_host_bindings_exchange"):
            module,leg=functions[name]
            called=[c for c in ast.walk(leg) if isinstance(c,ast.Call)
                    and getattr(c.func,"id",None)=="_loader_observation"]
            self.assertEqual(len(called),1,f"{name} records {len(called)} loader observations")
            # Positive control: these legs are full of conditionals, so refusing to branch on this
            # particular one is a statement about the loader probe rather than an empty scan.
            self.assertTrue(any(isinstance(s,ast.If) for s in ast.walk(leg)),f"{name} has no branch")
            for node in ast.walk(leg):
                if isinstance(node,ast.If) and any(getattr(c.func,"attr",None)=="find_library"
                        for c in ast.walk(node.test) if isinstance(c,ast.Call)):
                    recorded.append((name,node.lineno))
        self.assertEqual(recorded,[],f"library presence still decides an outcome at {recorded}")
        _,helper=functions["_loader_observation"]
        self.assertTrue(any(isinstance(c,ast.Call) and getattr(c.func,"attr",None)=="find_library"
                            for c in ast.walk(helper)),"the loader probe no longer asks the loader")
        written=[t for n in ast.walk(helper) if isinstance(n,ast.Assign)
                 for t in n.targets if isinstance(t,ast.Subscript)
                 and getattr(t.value,"id",None)=="ENVIRONMENT"]
        self.assertEqual(len(written),1,"the observation is not recorded under ENVIRONMENT")
        self.assertIn("ENVIRONMENT",{getattr(t,"id",None) for _,n in native_nodes()
                                    if isinstance(n,ast.Assign) for t in n.targets})

    def test_native_loopback_probe_names_every_leg_that_reaches_one(self):
        """A number released by a probe is a claim the helper's own text has to keep up with.

        Which legs still dial a port nothing holds is the whole reliability argument for the loopback
        slices, and it is the kind of claim that reads true for months after a leg stops probing or a new
        one starts. So the set is taken from the call graph and compared with the leg identifiers written
        in ``_loopback_port``'s docstring: a leg that begins probing without saying so, and a leg the text
        still names but whose pinned release does report its own assignment, both refuse here. The prose
        was wrong in exactly that direction, excusing an OPC UA leg whose started server publishes the
        endpoint its own listener bound. Since the 3.0.0 split the legs and the helper sit in the
        per-domain modules behind the facade, so the census walks the module set the header declares.
        """
        legs={}
        helper=None
        for path in NATIVE_MODULES:
            tree=ast.parse(path.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    if n.name.endswith("_u32"):legs.setdefault(n.name,(path.name,n))
                    if n.name=="_loopback_port" and isinstance(n,ast.FunctionDef):
                        self.assertIsNone(helper,f"_loopback_port is defined by more than one module: {path.name}")
                        helper=(path.name,n)
        self.assertTrue(legs,"no uint32 leg was parsed, so this guard measures nothing")
        self.assertIsNotNone(helper,"the loopback probe helper is gone, so this guard measures nothing")
        releasing={"_loopback_port","_loopback_rebind"}
        probing={name for name,(mod,leg) in legs.items() if any(isinstance(c,ast.Call)
                 and getattr(c.func,"id",None) in releasing for c in ast.walk(leg))}
        self.assertTrue(probing,"no leg takes a probed loopback port, so this guard measures nothing")
        named={n for n in re.findall(r"\b[a-z][a-z0-9_]*_u32\b",ast.get_docstring(helper[1]) or "")}
        self.assertEqual(probing,named,
                         f"legs dialing a released port {sorted(probing)} are not the legs the probe "
                         f"documents {sorted(named)}")
        # The positive control: the reader sees the probe calls it reads for, so the comparison above is
        # a statement about the call graph rather than about an empty scan of it.
        self.assertTrue(any(isinstance(c,ast.Call) and getattr(c.func,"id",None)=="_loopback_port"
                            for path in NATIVE_MODULES
                            for c in ast.walk(ast.parse(path.read_text(encoding="utf-8")))),
                        "nothing calls the loopback probe any more")

    def test_native_opcua_leg_dials_the_port_its_listener_holds(self):
        """The OPC UA leg asks for an assignment and dials the number its started server reports.

        A probed number is released before the server binds it, so the URL the slice reports and the
        socket actually listening can name different ports. The pinned asyncua keeps the transport it
        started on the documented ``bserver`` attribute and rewrites a zero endpoint with the address that
        listener took -- the same shape the gRPC leg reads ``add_insecure_port`` from -- so this leg has
        no reason to probe one and this guard is what keeps the probe out: the endpoint literal must ask
        for port 0, the address the client dials must come from a name read back off the started server,
        that read must follow the ``async with server:`` that opens the listener, and a server that
        reports no endpoint is refused rather than dialled anyway. Since the 3.0.0 split the leg sits
        in the per-domain module behind the facade, so the census walks the module set the header
        declares.
        """
        leg=None
        for path in NATIVE_MODULES:
            for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(n,ast.FunctionDef) and n.name=="opcua_variable_u32":
                    self.assertIsNone(leg,"opcua_variable_u32 is defined by more than one module")
                    leg=n
        self.assertIsNotNone(leg,"the OPC UA leg is gone, so this guard measures nothing")
        self.assertEqual([c.lineno for c in ast.walk(leg) if isinstance(c,ast.Call)
                          and getattr(c.func,"id",None)=="_loopback_port"],[],
                         "the OPC UA leg probes a loopback port again")
        endpoint=[c for c in ast.walk(leg) if isinstance(c,ast.Call)
                  and getattr(c.func,"attr",None)=="set_endpoint"]
        self.assertEqual(len(endpoint),1,"the leg no longer states one endpoint to bind")
        self.assertIsInstance(endpoint[0].args[0],ast.Constant,
                              "the endpoint is assembled from something other than a literal")
        self.assertTrue(str(endpoint[0].args[0].value).endswith(":0"),
                        f"the endpoint {endpoint[0].args[0].value!r} claims a number instead of asking")
        opened=next((n for n in ast.walk(leg) if isinstance(n,ast.AsyncWith)
                     and any(isinstance(i.context_expr,ast.Name) and i.context_expr.id=="server"
                             for i in n.items)),None)
        self.assertIsNotNone(opened,"the leg no longer starts the server it exchanges with")
        readback={n.targets[0].id for n in ast.walk(leg) if isinstance(n,ast.Assign)
                  and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
                  and "bserver" in ast.unparse(n.value)}
        self.assertTrue(readback,"nothing is read back from the transport the server started")
        # The address may be carried further than the first name, e.g. ``host=getattr(listener,...)``.
        growing=True
        while growing:
            growing=False
            for n in ast.walk(leg):
                if not isinstance(n,ast.Assign) or len(n.targets)!=1 \
                        or not isinstance(n.targets[0],ast.Name) or n.targets[0].id in readback:continue
                if {x.id for x in ast.walk(n.value) if isinstance(x,ast.Name)}&readback:
                    readback.add(n.targets[0].id);growing=True
        client=[c for c in ast.walk(leg) if isinstance(c,ast.Call)
                and getattr(c.func,"id",None)=="Client"]
        self.assertEqual(len(client),1,"the leg no longer dials one client")
        dialed={x.id for x in ast.walk(client[0]) if isinstance(x,ast.Name)}
        self.assertTrue(dialed&readback,
                        f"the client is dialled from {sorted(dialed)}, none of it read back off the "
                        "started server")
        self.assertGreater(client[0].lineno,opened.lineno,
                           "the client address is built before the listener that assigns it is open")
        self.assertTrue(any(isinstance(n,ast.If)
                            and any(isinstance(x,ast.Name) and x.id in readback for x in ast.walk(n.test))
                            and any(isinstance(c,ast.Call) and getattr(c.func,"id",None)=="fail"
                                    for c in ast.walk(n)) for n in ast.walk(leg)),
                        "a server that reports no bound endpoint is not refused before the exchange")

    def test_native_quic_leg_bounds_a_reprobed_port_before_refusing(self):
        """The QUIC leg cannot read its own assignment, so the window it leaves has to be a bounded one.

        ``aioquic.asyncio.serve`` opens the datagram socket itself, takes no socket as an argument and
        publishes the transport it made on a private attribute, so neither binding port 0 and reading the
        number back nor being handed a live listener is available on the pinned release. What is left is a
        retry, and a retry earns its place by being narrow: bounded by a named constant, restricted to the
        one error that means another process took the number, re-probing on every attempt, letting any
        other error keep its own type, and ending in a refusal rather than in an exchange the leg cannot
        vouch for. Each is checked because dropping any of them turns the bound back into the race, or
        into a pass. Since the 3.0.0 split the helper, the bound and the leg sit in the per-domain
        modules behind the facade, so the census walks the module set the header declares.
        """
        functions={}
        limit=None
        for path in NATIVE_MODULES:
            tree=ast.parse(path.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    functions.setdefault(n.name,(path.name,n))
            for n in tree.body:
                if isinstance(n,ast.Assign) and any(getattr(t,"id",None)=="_LOOPBACK_REBIND_TRIES"
                                                    for t in n.targets):
                    self.assertIsNone(limit,"the retry bound is assigned by more than one module")
                    limit=n
        self.assertIn("_loopback_rebind",functions,
                      "the datagram leg has no bounded rebind helper to take its port from")
        helper=functions["_loopback_rebind"][1]
        self.assertIsInstance(helper,ast.AsyncFunctionDef,
                              "the rebind helper cannot await the bind it retries")
        loop=next((n for n in ast.walk(helper) if isinstance(n,ast.For)),None)
        self.assertIsNotNone(loop,"the rebind helper does not retry at all")
        counted=[c for c in ast.walk(loop) if isinstance(c,ast.Call)
                 and getattr(c.func,"id",None)=="range"]
        self.assertEqual(len(counted),1,"the retry bound is not one counted range")
        self.assertIn("_LOOPBACK_REBIND_TRIES",ast.unparse(counted[0]),
                      f"the bound is not the named constant: {ast.unparse(counted[0])}")
        self.assertIsNotNone(limit,"the retry bound names no module constant")
        tries=limit.value.value
        self.assertIsInstance(tries,int,f"the loopback rebind bound is not a number: {tries!r}")
        self.assertTrue(1<tries<10,f"the loopback rebind bound is {tries!r}")
        self.assertTrue(any(isinstance(c,ast.Call) and getattr(c.func,"id",None)=="_loopback_port"
                            for c in ast.walk(loop)),
                        "the retry keeps the port it lost instead of probing a fresh one")
        handler=next((h for n in ast.walk(loop) if isinstance(n,ast.Try) for h in n.handlers),None)
        self.assertIsNotNone(handler,"the retry catches nothing, so every error is retried alike")
        self.assertEqual(ast.unparse(handler.type),"OSError",
                         "the retry does not name the bind refusal it means to retry")
        self.assertIn("EADDRINUSE",ast.unparse(handler),
                      "the retry does not restrict itself to a port another process claimed")
        self.assertTrue(any(isinstance(r,ast.Raise) for r in ast.walk(handler)),
                        "the retry swallows a bind error that is not a lost port")
        self.assertTrue(any(isinstance(c,ast.Call) and getattr(c.func,"id",None)=="fail"
                            for c in ast.walk(helper.body[-1])),
                        "running out of retries is not reported as a refusal")
        leg=functions["quic_datagram_u32"][1]
        self.assertEqual([c.lineno for c in ast.walk(leg) if isinstance(c,ast.Call)
                          and getattr(c.func,"id",None)=="_loopback_port"],[],
                         "the QUIC leg probes a port and releases it again")
        taken=[c for c in ast.walk(leg) if isinstance(c,ast.Call)
               and getattr(c.func,"id",None)=="_loopback_rebind"]
        self.assertEqual(len(taken),1,"the QUIC leg does not take its endpoint from the bounded rebind")
        self.assertTrue(any(k.arg=="datagram" and isinstance(k.value,ast.Constant)
                            and k.value.value is True for k in taken[0].keywords),
                        "the QUIC leg reserves its port from the stream namespace it never binds")
        self.assertTrue(any(isinstance(n,ast.Assign)
                            and any(isinstance(t,ast.Name) and t.id=="port"
                                    for t in (n.targets[0].elts if isinstance(n.targets[0],ast.Tuple)
                                              else []))
                            and "_loopback_rebind" in ast.unparse(n.value) for n in ast.walk(leg)),
                        "the leg does not bind the port it dials to the attempt that held it")
        dial=next(c for c in ast.walk(leg) if isinstance(c,ast.Call)
                  and getattr(c.func,"id",None)=="connect")
        self.assertTrue(any(isinstance(x,ast.Name) and x.id=="port" for x in ast.walk(dial)),
                        "the client dials a number the leg probed rather than the one it bound")

    def test_native_loopback_rebind_holds_the_port_it_returns(self):
        """The rebind helper is driven with real loopback sockets, because its shape is the finding.

        The QUIC slice itself needs a package this environment does not carry, so what runs here is the
        mechanism the leg now depends on and nothing more: a bind refused because another process holds
        the number is retried on a fresh probe, the number the helper returns is one this process is
        holding on the socket it returns, a refusal that is not a lost port keeps its own error type
        instead of being retried into a result, and an exhausted bound reports a refusal. Every arm asks
        for the datagram namespace the leg binds, since a stream socket reserves nothing a UDP listener
        needs -- measured on this host, where a TCP bind succeeds on a number a live datagram socket holds.
        """
        import errno,socket
        tries=native._LOOPBACK_REBIND_TRIES
        seen=[];held=[]
        async def claim(port):
            """Bind a loopback datagram socket, which is what the attempt that wins the port looks like."""
            listener=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            listener.bind(("127.0.0.1",port))
            held.append(listener)
            return listener
        async def stolen(port):
            seen.append(port)
            if len(seen)<tries:
                raise OSError(errno.EADDRINUSE,"another process holds the probed port")
            return await claim(port)
        async def drive(bind):
            return await native._loopback_rebind("fixture",bind,datagram=True)
        try:
            port,listener=asyncio.run(asyncio.wait_for(drive(stolen),timeout=30))
            self.assertEqual(len(seen),tries,"the retry did not re-probe until the bound ran out")
            self.assertEqual(len(set(seen)),len(seen),"two attempts were handed the same probed port")
            self.assertEqual(listener.getsockname()[1],port,
                             "the helper reported a port other than the socket it returned holds")
            rival=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            try:
                with self.assertRaises(OSError) as refused:
                    rival.bind(("127.0.0.1",port))
                self.assertEqual(refused.exception.errno,errno.EADDRINUSE,
                                 "the port returned is not one this process still holds")
            finally:
                rival.close()
            other=[]
            async def forbidden(port):
                other.append(port)
                raise OSError(errno.EACCES,"the bind itself was refused")
            with self.assertRaises(OSError) as raised:
                asyncio.run(asyncio.wait_for(drive(forbidden),timeout=30))
            self.assertEqual(raised.exception.errno,errno.EACCES,
                             "a bind refusal that was not a lost port was rewritten")
            self.assertEqual(len(other),1,"the helper retried an error that was not a lost port")
            exhausted=[]
            async def always_stolen(port):
                exhausted.append(port)
                raise OSError(errno.EADDRINUSE,"still claimed")
            with self.assertRaises(InvalidContract):
                asyncio.run(asyncio.wait_for(drive(always_stolen),timeout=30))
            self.assertEqual(len(exhausted),tries,"an exhausted bound refused without trying them all")
        finally:
            for listener in held:
                listener.close()


if __name__ == "__main__":
    unittest.main()
