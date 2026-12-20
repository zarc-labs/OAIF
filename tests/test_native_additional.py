"""Additional actual native API and offline ABI fixture checks."""
import ctypes,hashlib,os,re,subprocess,tempfile,unittest
from pathlib import Path
from oaif import native
from oaif.contract import ROOT,load,InvalidContract
from oaif.native_pins import ARROW_C_DATA_HEADER_INPUT,FMI3_HEADER_INPUT
# The pin helper lives with the other native guards. Both spellings are tried so the module loads
# whether the runner put tests/ on the path (unittest discovery) or only the repository root.
try:
    from test_native_bindings import requirement_pin
except ImportError:
    from tests.test_native_bindings import requirement_pin

DOC=load(ROOT/"examples/bindings/observation.yaml")
VALUES=("0","1","305419896","4294967295")
RECORD="oaif/native_pins.py"
MODULE="tests/test_native_additional.py"
HEX64=re.compile(r"\b[0-9a-f]{64}\b")
_BLOBS=None
def build(td,name,include=None):
    target=Path(td)/(name+".so")
    cmd=["cc","-Wall","-Wextra","-Werror","-fPIC","-shared",str(ROOT/"tests/peers"/(name+".c")),"-o",str(target)]
    if include:cmd.extend(["-I",str(include)])
    subprocess.run(cmd,check=True,timeout=30)
    return ctypes.CDLL(str(target))

def tracked_blobs():
    """Every tracked file's bytes, read off the committed tree rather than a directory walk.

    ``git ls-files`` is the same walk the freeze inventory uses, so an untracked build artefact
    cannot present itself as a second declaration of a pin, and neither can a deleted one. The
    committed tree does not move inside one run, so it is read once for however many headers a
    test asks about.
    """
    global _BLOBS
    if _BLOBS is None:
        listed=subprocess.run(["git","ls-files","-z"],cwd=ROOT,capture_output=True,check=True)
        _BLOBS=[(rel,(ROOT/rel).read_bytes())
                for rel in listed.stdout.decode("utf-8","surrogateescape").split("\0")
                if rel and (ROOT/rel).is_file()]
    return _BLOBS

def require_declared_pin(test,name,digest):
    """One declared digest per native header, and nothing in the tree that disagrees with it.

    QA-039 was that these two native inputs were declared twice by hand: once in the workflow step
    that fetches and checksums them, once here. Two copies agree only while nobody edits one, so
    the digest now lives in oaif/native_pins.py and this module reads it from there.

    The workflow hunk that makes the fetch step read the record is not in this change, so the gate
    is written to survive that hunk rather than to demand it. It refuses three things, each by a
    tamper rather than by an absence: a record that stopped naming the digest, a restatement put
    back into this module instead of read from the record, and any tracked file that names the
    header beside a digest the record does not declare. The third is the one that catches the drift
    the row describes -- editing either side alone leaves the other naming a different value for
    the same header, and that is refused here whichever side moved.
    """
    blobs=list(tracked_blobs())
    holders=sorted(rel for rel,raw in blobs if digest.encode() in raw)
    test.assertIn(RECORD,holders,
                  f"no file declares the {name} digest any more, so the record stopped naming it")
    test.assertNotIn(MODULE,holders,
                     f"{MODULE} restates the {name} digest instead of reading {RECORD}")
    strays=[f"{rel}: {line.strip()[:160]}"
            for rel,raw in blobs for line in raw.decode("utf-8","replace").splitlines()
            if name in line
            for token in HEX64.findall(line) if token!=digest]
    test.assertEqual(strays,[],
                     f"{len(strays)} tracked file(s) name {name} beside a digest "
                     f"{RECORD} does not declare: {strays}")

class NativeAdditional(unittest.TestCase):
    def test_native_automotive_frame_abis(self):
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"automotive_abi")
            for profile in ("canfd_linux_abi_u32","canxl_linux_abi_u32","ethernet_local_abi_u32"):
                p=native.plan(DOC,"count",profile)
                for v in VALUES:self.assertEqual(native.automotive_frame(DOC,p,v,lib.oaif_frame)["value"],v)
    def test_native_flatbuffers_sdk(self):
        p=native.plan(DOC,"count","flatbuffers_table_u32")
        for v in VALUES:self.assertEqual(native.flatbuffers_u32(DOC,p,v)["value"],v)
        with self.assertRaises(InvalidContract):native.flatbuffers_u32(DOC,p,"4294967296")
    def test_native_arrow_c_data(self):
        # The declared pin is checked before anything the runner has to provide, so the one-source
        # gate still executes on a host that never exported the header root.
        arrow=ARROW_C_DATA_HEADER_INPUT
        require_declared_pin(self,arrow["header_name"],arrow["header_sha256"])
        # An unset variable is a runner-setup finding, not a slice failure. The root the runner
        # exports holds the header fetched from the tag the record names, which is not the pyarrow
        # release the requirement row pins: the peer compiles against the tag, never against the
        # installed wheel, so the wheel version is environment context and not the pin.
        pin=requirement_pin("pyarrow")
        self.assertIn(arrow["include_variable"],os.environ,
                      f"verify.yml exports the Arrow C data header root the peer compiles against; "
                      f"the installed pyarrow=={pin} is a different release from "
                      f"{arrow['revision']}")
        root=Path(os.environ[arrow["include_variable"]])
        arrow_digest=hashlib.sha256((root/arrow["include_path"]).read_bytes()).hexdigest()
        self.assertEqual(arrow_digest,arrow["header_sha256"],
                         f"the declared pin is the {arrow['revision']} header recorded in "
                         f"{RECORD}, but {arrow['include_path']} under {root} hashes to "
                         f"{arrow_digest}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"arrow_observation",root)
            p=native.plan(DOC,"count","arrow_c_data_u32")
            for v in VALUES:self.assertEqual(native.arrow_c_data(DOC,p,v,lib.oaif_arrow_observation)["value"],v)
    def test_native_fmi_co_simulation_abi(self):
        # The FMI headers are a vendored specification surface, not a distribution, so no
        # requirement pin exists to quote: the digests in oaif/native_pins.py are the authority
        # naming the revision the reviewed slices were written against. Checked before anything the
        # runner has to provide, so the gate executes on a host that never exported the root.
        fmi=FMI3_HEADER_INPUT
        for n,row in sorted(fmi["headers"].items()):
            require_declared_pin(self,n,row["sha256"])
        self.assertIn(fmi["include_variable"],os.environ,
                      "verify.yml exports the FMI header root whose header digests the slices "
                      "are pinned against")
        root=Path(os.environ[fmi["include_variable"]])
        for n,row in sorted(fmi["headers"].items()):
            observed=hashlib.sha256((root/n).read_bytes()).hexdigest()
            self.assertEqual(observed,row["sha256"],
                             f"{n} under {root} is not the {fmi['revision']} header text recorded "
                             f"in {RECORD}; observed digest {observed}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"fmi_observation",root)
            p=native.plan(DOC,"count","fmi3_cs_u32")
            for v in VALUES:self.assertEqual(native.fmi3_cs(DOC,p,v,lib)["value"],v)


if __name__ == "__main__":
    unittest.main()
