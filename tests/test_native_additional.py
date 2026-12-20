"""Additional actual native API and offline ABI fixture checks."""
import ctypes,hashlib,os,subprocess,tempfile,unittest
from pathlib import Path
from oaif import native
from oaif.contract import ROOT,load,InvalidContract
# The pin helper lives with the other native guards. Both spellings are tried so the module loads
# whether the runner put tests/ on the path (unittest discovery) or only the repository root.
try:
    from test_native_bindings import requirement_pin
except ImportError:
    from tests.test_native_bindings import requirement_pin

DOC=load(ROOT/"examples/bindings/observation.yaml")
VALUES=("0","1","305419896","4294967295")
def build(td,name,include=None):
    target=Path(td)/(name+".so")
    cmd=["cc","-Wall","-Wextra","-Werror","-fPIC","-shared",str(ROOT/"tests/peers"/(name+".c")),"-o",str(target)]
    if include:cmd.extend(["-I",str(include)])
    subprocess.run(cmd,check=True,timeout=30)
    return ctypes.CDLL(str(target))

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
        # An unset variable is a runner-setup finding, not a slice failure; the four pinned roots
        # are named in governance/verification.md.
        pin=requirement_pin("pyarrow")
        self.assertIn("OAIF_ARROW_INCLUDE", os.environ,
                      f"verify.yml exports the Arrow C data header root for the pinned pyarrow=={pin}")
        root=Path(os.environ["OAIF_ARROW_INCLUDE"])
        arrow_digest=hashlib.sha256((root/"arrow/c/abi.h").read_bytes()).hexdigest()
        self.assertEqual(arrow_digest,"66885692a1e84c178820662cda2bf654b2fc2381b994ff0c01681bb6958a2d53",
                         f"the reviewed digest is the pyarrow=={pin} header, but arrow/c/abi.h under "
                         f"{root} hashes to {arrow_digest}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"arrow_observation",root)
            p=native.plan(DOC,"count","arrow_c_data_u32")
            for v in VALUES:self.assertEqual(native.arrow_c_data(DOC,p,v,lib.oaif_arrow_observation)["value"],v)
    def test_native_fmi_co_simulation_abi(self):
        # The FMI headers are a vendored specification surface, not a distribution, so no requirement
        # pin exists to quote: the three header digests below are the authority naming the revision
        # the reviewed slices were written against.
        self.assertIn("OAIF_FMI_INCLUDE", os.environ,
                      "verify.yml exports the FMI header root whose three header digests the slices "
                      "are pinned against")
        root=Path(os.environ["OAIF_FMI_INCLUDE"])
        pins={"fmi3Functions.h":"038358fb0209c3547fe8c6f03b80582960c93ce0a7d342b0d9348c8ce6137784",
              "fmi3FunctionTypes.h":"d247d1c5fbf58e32379f1d38e7f73990709e0501fc4a9b3901ce3f9638503a0f",
              "fmi3PlatformTypes.h":"1aa81efddeb84b0d9425f9226969525bd034cb63848c086b6696655179500616"}
        for n,sha in pins.items():
            observed=hashlib.sha256((root/n).read_bytes()).hexdigest()
            self.assertEqual(observed,sha,f"{n} under {root} is not the reviewed FMI header text; "
                                          f"observed digest {observed}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"fmi_observation",root)
            p=native.plan(DOC,"count","fmi3_cs_u32")
            for v in VALUES:self.assertEqual(native.fmi3_cs(DOC,p,v,lib)["value"],v)


if __name__ == "__main__":
    unittest.main()
