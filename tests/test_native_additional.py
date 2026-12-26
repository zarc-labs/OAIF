"""Additional actual native API and offline ABI fixture checks."""
import ctypes,hashlib,os,re,subprocess,sys,tempfile,unittest
from pathlib import Path
from tools import native
from oaif.contract import ROOT,load,InvalidContract
# The pin helper lives with the other native guards. Both spellings are tried so the module loads
# whether the runner put tests/ on the path (unittest discovery) or only the repository root.
try:
    from test_native_bindings import requirement_pin
except ImportError:
    from tests.test_native_bindings import requirement_pin
# The fetched-header records. The fetch step in the shared native verification action reads these same two
# objects, so neither the workflow nor this module holds a copy of a digest: one record names the
# revision, the runner enforces that value, and the slice compares against it.
from tools.native_pins import ARROW_C_SDK_INPUT,FMI3_SDK_INPUT

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. Every child process this module starts is routed
# through this one bounded helper, so no probe can hang the campaign (OAIF-QA-020).
try:
    from probe_bounds import (CLI_BOUND_SECONDS, GIT_BOUND_SECONDS,
                              check_output_bounded, run_bounded)
except ImportError:
    from tests.probe_bounds import (CLI_BOUND_SECONDS, GIT_BOUND_SECONDS,
                                    check_output_bounded, run_bounded)

DOC=load(ROOT/"examples/bindings/observation.yaml")
VALUES=("0","1","305419896","4294967295")
NATIVE_HEADER_RECORDS=(ARROW_C_SDK_INPUT,FMI3_SDK_INPUT)
ARROW_STEP="Acquire pinned Arrow C and FMI 3 test headers"
PIN_MODULE="tools/native_pins.py"
HEX64=re.compile(r"[0-9a-f]{64}")

def build(td,name,include=None):
    target=Path(td)/(name+".so")
    cmd=["cc","-Wall","-Wextra","-Werror","-fPIC","-shared",str(ROOT/"tests/peers"/(name+".c")),"-o",str(target)]
    if include:cmd.extend(["-I",str(include)])
    subprocess.run(cmd,check=True,timeout=30)
    return ctypes.CDLL(str(target))

def _record_rows(record):
    """The rows one native-header record declares, as (path, url, sha256, bytes).

    Both consumers read the pin through this shape: the fetch step derives its checksum lines from
    the same objects, and the slice below compares the bytes it compiled against to them.
    """
    return sorted((path,row["url"],row["sha256"],row["bytes"]) for path,row in record["headers"].items())

def _declared_rows():
    """The (path under ``$RUNNER_TEMP``, url, digest) rows every native-header record declares.

    Keyed by the runner-side path rather than the include-relative one because that is what the fetch
    step writes and what its ``sha256sum --check`` line names.
    """
    return sorted((record["include_dir"]+"/"+path,url,digest)
                  for record in NATIVE_HEADER_RECORDS for path,url,digest,_ in _record_rows(record))

def _workflow_step(name):
    """The named shared action step's run body, with all three campaign callers wired."""
    workflow=(ROOT/".github"/"actions"/"native-verification"/"action.yml").read_text(encoding="utf-8")
    import yaml
    action = "./.github/actions/native-verification"
    for filename, jobs in (("verify.yml", ("verify",)),
                           ("coverage-report.yml", ("coverage", "candidate-coverage"))):
        config = yaml.safe_load((ROOT/".github"/"workflows"/filename).read_text(encoding="utf-8"))
        for job in jobs:
            steps = config["jobs"][job]["steps"]
            installed = [i for i, step in enumerate(steps)
                         if "pip install -r requirements-verification.txt" in step.get("run", "")]
            provisioned = [i for i, step in enumerate(steps) if step.get("uses") == action]
            campaign_name = {"verify": "Run the consolidated campaign and retain its record",
                             "coverage": "Measure line and branch coverage across the consolidated campaign",
                             "candidate-coverage": "Run the consolidated suite under coverage"}[job]
            campaigns = [i for i, step in enumerate(steps)
                         if step.get("name") == campaign_name and
                         "unittest discover -s tests" in step.get("run", "")]
            if len(installed) != 1 or len(provisioned) != 1 or len(campaigns) != 1 or not installed[0] < provisioned[0] < campaigns[0]:
                raise AssertionError(f"{filename}:{job} must provision the shared native environment after installing requirements and before the campaign")
    if f"- name: {name}" not in workflow:
        raise AssertionError(f"native verification action no longer carries the {name!r} step")
    return workflow.split(f"- name: {name}",1)[1].split("\n    - ",1)[0]

def _tracked_blobs():
    """Tracked repository-relative path -> bytes, the way the freeze walk and the ONNX gate read them."""
    listed=check_output_bounded(["git","ls-files","-z"],cwd=ROOT,bound=GIT_BOUND_SECONDS)
    tracked=[rel for rel in listed.decode("utf-8","surrogateescape").split("\0") if rel]
    return {rel:(ROOT/rel).read_bytes() for rel in tracked if (ROOT/rel).is_file()}

def _holders(needle,blobs):
    """Every tracked file whose committed-to-disk bytes carry ``needle``."""
    raw=needle.encode()
    return sorted(rel for rel,blob in blobs.items() if raw in blob)

def _derived_rows(step):
    """The rows the fetch step's own derivation emits, produced by running the shipped snippet.

    Scanning the step for a digest literal proves only the negative half -- that no copy sits in the
    workflow. Executing the snippet the step executes proves the positive half: that the checksum
    lines the runner enforces are the rows tools/native_pins.py declares. A derivation edited to read
    another key, another record, or a constant answers with different rows here.
    """
    bodies=[body for body in re.findall(r"python -c '([^']*)'",step) if "native_pins" in body]
    if len(bodies)!=1:
        raise AssertionError(f"the fetch step derives its header rows in {len(bodies)} places, "
                             "expected the one snippet reading tools/native_pins.py")
    outcome=run_bounded([sys.executable,"-c",bodies[0]],cwd=ROOT,capture_output=True,
                        bound=CLI_BOUND_SECONDS)
    if outcome.returncode!=0:
        raise AssertionError("the fetch step's row derivation refuses to run: "
                             +outcome.stderr.decode("utf-8","replace")[-400:])
    rows=[]
    # A host interpreter may end a redirected line with CRLF; the runner never does, and either way
    # a row is three whitespace-separated fields.
    for line in outcome.stdout.decode("utf-8","replace").replace("\r\n","\n").splitlines():
        if not line.strip():
            continue
        parts=tuple(line.split())
        if len(parts)!=3:
            raise AssertionError(f"the derivation emitted a row that is not path, url, digest: {line!r}")
        rows.append(parts)
    return sorted(rows)

def _include_root(case,record,why):
    """The header root the fetch step exported, named by the record rather than by a literal here.

    An unset variable is a runner-setup finding, not a slice failure: off-CI the pinned roots are
    simply absent, so the leg skips with the reason on the record -- the missing variable, the
    workflow step that produces it, and the local bootstrap that reproduces it -- instead of
    failing as a defect or passing silently. With the variable exported (by CI, or by
    tools/native_headers.py followed by sourcing the lines it prints), the directory assertion
    below runs unchanged.
    """
    if record["include_env"] not in os.environ:
        case.skipTest(f"{why} -- and it is not exported here either, so the leg cannot run: the "
                      f"'{ARROW_STEP}' step of .github/actions/native-verification/action.yml downloads, verifies "
                      f"and exports {record['include_env']}; off-CI, run "
                      "`python tools/native_headers.py` and export the lines it prints. The leg "
                      "is covered by the required consolidated verification verdict job in CI.")
    root=Path(os.environ[record["include_env"]])
    case.assertTrue(root.is_dir(),f"{record['include_env']} names {root}, which is not a directory")
    return root

def _require_pin_authority(case,record):
    """Hold one record as the only authority for these header pins, on both sides of the fetch.

    The defect this closes is that each Arrow and FMI digest was written twice: once in the workflow
    step that downloads and checks the header, once in the test that re-checks what it compiled
    against. Two copies agree only while nobody edits one, so the record holds each value alone and
    three things are refused here rather than assumed. The record must describe itself, since its
    digest is the authority naming the revision and no requirement pin exists to cross-check it
    against. The workflow must carry no digest literal and must derive rows that equal the record's.
    And no tracked file besides the record may hold the digest, which is what stops this module from
    quietly keeping a third copy. The scan is proven live before it is trusted, and the agreement is
    re-checked by both slices because the census of test methods is a coordinated figure and this
    gate has no method of its own.
    """
    rows=_record_rows(record)
    case.assertTrue(rows,f"the {record['revision']} record declares no header row to pin")
    for path,url,digest,size in rows:
        with case.subTest(declared=path):
            case.assertTrue(HEX64.fullmatch(digest),
                            f"the record's digest for {path} is not a lowercase SHA-256, so the fetch "
                            "step's checksum line compares nothing meaningful")
            case.assertTrue(type(size) is int and size>0,
                            f"the record carries no measured byte count for {path}")
            case.assertTrue(url.startswith("https://"),f"the fetch URL for {path} is not https: {url}")
            case.assertIn("/"+record["revision"]+"/",url,
                          f"the URL for {path} does not name the revision {record['revision']} the "
                          "record claims, so the row can be moved without saying so")
    step=_workflow_step(ARROW_STEP)
    case.assertIn(PIN_MODULE,step,
                  "the fetch step no longer reads the record, so it restates the pins it verifies")
    case.assertEqual(HEX64.findall(step),[],
                     "the fetch step carries a header digest literal again; its checksum lines are "
                     f"derived from {PIN_MODULE}")
    exported=f'{record["include_env"]}=$RUNNER_TEMP/{record["include_dir"]}'
    case.assertIn(exported,step,
                  f"the fetch step no longer exports the root the record names as {exported}, so the "
                  "slice reads a directory the workflow never filled")
    blobs=_tracked_blobs()
    # Positive control on the scan: this step's own header line is known to live in exactly one tracked
    # file, and it is assembled rather than written out so the scan cannot find it here. A scan
    # answering with nothing for a digest is therefore a broken scan, never a silent agreement.
    case.assertEqual(_holders(f"- name: {ARROW_STEP}",blobs),[".github/actions/native-verification/action.yml"],
                     "the tracked-file scan no longer finds a string that is known to live in one "
                     "file, so the one-copy assertions below would pass without having looked")
    for path,url,digest,size in rows:
        with case.subTest(pinned=path):
            copies=_holders(digest,blobs)
            case.assertEqual(copies,[PIN_MODULE],
                             f"the digest for {path} is written in {len(copies)} places {copies}; "
                             "one record is the point of this gate")
    case.assertEqual(_derived_rows(step),_declared_rows(),
                     "the fetch step's derivation no longer emits exactly the rows the native-header "
                     "records declare, so verification and this suite are not consuming one pin")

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
        # The record and the fetch step are read before the environment is consulted: both are plain
        # text available on any host, so a pin that was duplicated or moved in review is red there
        # rather than only on a runner that carries the fetched headers.
        _require_pin_authority(self,ARROW_C_SDK_INPUT)
        # An unset variable is a runner-setup finding, not a slice failure; the four pinned roots
        # are named in governance/verification.md.
        pin=requirement_pin("pyarrow")
        root=_include_root(self,ARROW_C_SDK_INPUT,
                           f"verify.yml exports the Arrow C data header root for the pinned pyarrow=={pin}")
        for path,url,digest,size in _record_rows(ARROW_C_SDK_INPUT):
            with self.subTest(header=path):
                target=root/path
                self.assertTrue(target.is_file(),
                                f"verify.yml fetched no {path} into {root} from {url}")
                data=target.read_bytes()
                observed=hashlib.sha256(data).hexdigest()
                self.assertEqual(observed,digest,
                                 f"the reviewed digest is the pyarrow=={pin} header, but {path} under "
                                 f"{root} hashes to {observed}")
                self.assertEqual(len(data),size,
                                 f"{PIN_MODULE} records {size} bytes for {path}, {root} carries "
                                 f"{len(data)}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"arrow_observation",root)
            p=native.plan(DOC,"count","arrow_c_data_u32")
            for v in VALUES:self.assertEqual(native.arrow_c_data(DOC,p,v,lib.oaif_arrow_observation)["value"],v)
    def test_native_fmi_co_simulation_abi(self):
        _require_pin_authority(self,FMI3_SDK_INPUT)
        # The FMI headers are a vendored specification surface, not a distribution, so no requirement
        # pin exists to quote: the header digests are the authority naming the revision the reviewed
        # slices were written against, and the record now holds each of them alone, naming the tag its
        # own URL reads.
        root=_include_root(self,FMI3_SDK_INPUT,
                           f"verify.yml exports the FMI header root whose {len(_record_rows(FMI3_SDK_INPUT))} "
                           "header digests the slices are pinned against")
        for path,url,digest,size in _record_rows(FMI3_SDK_INPUT):
            with self.subTest(header=path):
                target=root/path
                self.assertTrue(target.is_file(),
                                f"verify.yml fetched no {path} into {root} from {url}")
                data=target.read_bytes()
                observed=hashlib.sha256(data).hexdigest()
                self.assertEqual(observed,digest,
                                 f"{path} under {root} is not the reviewed FMI header text; "
                                 f"observed digest {observed}")
                self.assertEqual(len(data),size,
                                 f"{PIN_MODULE} records {size} bytes for {path}, {root} carries "
                                 f"{len(data)}")
        with tempfile.TemporaryDirectory() as td:
            lib=build(td,"fmi_observation",root)
            p=native.plan(DOC,"count","fmi3_cs_u32")
            for v in VALUES:self.assertEqual(native.fmi3_cs(DOC,p,v,lib)["value"],v)


if __name__ == "__main__":
    unittest.main()
