"""Executable backing for governance/release-gates.json and release-posture claims.

This suite pins the truthful gate state: the gates no owner decision has moved stay in their
not-approved literals (NOT_APPROVED, NOT_RECORDED, NOT_RUN, NOT_GRANTED, NOT_AUTHORIZED, BLOCKED)
and any positive admission additionally requires a decision record that exists in the tree. Two
gates are admitted as of 2026-12-26: normative_admission, admitted on 2026-12-24, and
release_authorization, granted on 2026-12-26; both records are named in the PRESERVED comment
below. Every other admission-shaped value stays un-approved. It never fabricates, infers or
auto-satisfies an approval; passing here means the recorded state is intact, not
that any gate is approved. It also checks the mechanical release-posture claim
behind OAIF2-028: the authoring surface pulls in no cloud, vendor or AI runtime.
"""
import ast
import json
import re
import tempfile
import unittest
from pathlib import Path

import oaif

ROOT = Path(__file__).resolve().parents[1]
GATES_PATH = ROOT / "governance" / "release-gates.json"
FORMAT = "oaif.release-gates/" + oaif.__version__.split(".")[0]
STATUS = "FROZEN_REVIEW_CANDIDATE"
EXPECTED_GATES = {
    "owner_design_direction": {"RECORDED", "NOT_RECORDED"},
    "normative_admission": {"APPROVED", "NOT_APPROVED"},
    "rights_clearance": {"RECORDED", "NOT_RECORDED"},
    "independent_review": {"COMPLETE", "NOT_RUN"},
    "independent_implementations": {"COMPLETE", "NOT_RUN"},
    "external_binding_qualification": {"COMPLETE", "NOT_RUN"},
    "hardware_and_runtime_qualification": {"COMPLETE", "NOT_RUN"},
    "production_qualification": {"COMPLETE", "NOT_RUN"},
    "security_and_trust_qualification": {"COMPLETE", "NOT_RUN"},
    "supply_chain_integrity": {"COMPLETE", "NOT_RUN"},
    "release_authorization": {"GRANTED", "NOT_GRANTED"},
    "consumer_cutover": {"AUTHORIZED", "NOT_AUTHORIZED"},
    "binding_reference_slice_campaign": {"LOCAL_PASS", "LOCAL_FAIL", "NOT_RUN"},
    "global_binding_completion": {"COMPLETE", "BLOCKED", "NOT_RUN"},
    "design_baseline_freeze": {"OWNER_DIRECTED_CANDIDATE_FREEZE"},
}
# Literal values that would assert an admission or qualification outcome. Each one is
# only lawful together with a decision record under "decisions" in the same file.
ADMISSION_POSITIVE = {
    "normative_admission": "APPROVED",
    "rights_clearance": "RECORDED",
    "independent_review": "COMPLETE",
    "independent_implementations": "COMPLETE",
    "external_binding_qualification": "COMPLETE",
    "hardware_and_runtime_qualification": "COMPLETE",
    "production_qualification": "COMPLETE",
    "security_and_trust_qualification": "COMPLETE",
    "supply_chain_integrity": "COMPLETE",
    "release_authorization": "GRANTED",
    "consumer_cutover": "AUTHORIZED",
}
# The truthful state of every gate no owner decision has moved. A flip must be a deliberate,
# human-recorded change, so it fails here until a decision record exists (see the
# decision-record test) and this expectation is consciously rewritten.
# Dated 2026-12-24: one entry below was rewritten, because the project owner answered the standing
# admission question "Apply to the candidate now" and the register now carries the decisions entry that
# entry describes (governance/adr/normative-admission-2026-12-24.md). Dated 2026-12-26: a second entry
# was rewritten, release_authorization, because the owner reversed the no-tag clause of owner decision
# G-4 of 2026-12-23 by the decision recorded in governance/owner-decisions-2026-12-26.md; that record
# states outright that the grant supplies no evidence, so the thirteen gates reporting whether an
# artifact exists -- rights_clearance, independent_review, independent_implementations,
# external_binding_qualification, hardware_and_runtime_qualification, production_qualification,
# security_and_trust_qualification, supply_chain_integrity and consumer_cutover among them -- stay
# withheld and still fail if edited. Those are the other thirteen. What still polices the two moved
# entries is
# test_granted_gates_require_decision_records, which demands a record path that exists in the tree, a
# non-agent actor and a dated actor field, so an admission-shaped value without its decision record is red
# here rather than merely a different expected string.
PRESERVED = {
    "normative_admission": "APPROVED",
    "rights_clearance": "NOT_RECORDED",
    "independent_review": "NOT_RUN",
    "independent_implementations": "NOT_RUN",
    "external_binding_qualification": "NOT_RUN",
    "hardware_and_runtime_qualification": "NOT_RUN",
    "production_qualification": "NOT_RUN",
    "security_and_trust_qualification": "NOT_RUN",
    "supply_chain_integrity": "NOT_RUN",
    "release_authorization": "GRANTED",
    "consumer_cutover": "NOT_AUTHORIZED",
    "binding_reference_slice_campaign": "LOCAL_PASS",
    "global_binding_completion": "BLOCKED",
    "owner_design_direction": "RECORDED",
    "design_baseline_freeze": "OWNER_DIRECTED_CANDIDATE_FREEZE",
}
# Packages the verification campaign uses through each technology's own SDK. None of
# them may be required by the authoring install path or imported at module level by
# the oaif package outside the explicitly test-only dds_types module.
VENDOR_SDKS = {
    "numpy", "websockets", "mcp", "grpc", "zenoh", "pyarrow", "asyncua", "graphql",
    "asammdf", "cyclonedds", "capnp", "aioquic", "ocpp", "canopen", "can", "isotp",
    "udsoncan", "doipclient", "flatbuffers", "onnxruntime",
}
REVIEW_TOOLS = {"pyyaml", "jsonschema", "attrs", "jsonschema-specifications",
                "referencing", "rpds-py"}
# functools is standard library, of the same class as the math/re/fractions already admitted here, and
# the value module needs it only for a bounded cache over float-grid arithmetic. The set this gate
# protects against is third-party and vendor SDK imports on the authoring path, not stdlib modules.
CORE_ALLOWED = {"__future__", "functools", "hashlib", "json", "math", "fractions", "pathlib", "re",
                "typing", "yaml", "jsonschema"}
# referencing is the resolver jsonschema itself is built on, is pinned as a direct line in
# requirements.txt beside jsonschema, attrs and rpds-py, and names no vendor transport, model runtime
# or cloud SDK. It is admitted to the single module that needs it: a committed schema may reference a
# sibling by name, and oaif/contract.py resolves that reference from the files in this checkout so
# the published schema set stays usable offline instead of being retrieved over a network. It is
# admitted per module rather than to CORE_ALLOWED, so __init__.py or value.py importing it still
# fails here and the ceiling on every other authoring module is unchanged.
CONTRACT_ALLOWED = CORE_ALLOWED | {"referencing"}
CORE_MODULES = {"__init__.py": CORE_ALLOWED, "contract.py": CONTRACT_ALLOWED,
                "value.py": CORE_ALLOWED}
# The three ways a module-scope import can turn a host into a precondition of loading the
# package: a foreign-function interface, a network socket, a child process. This is the same trio
# oaif/extensions.py:194,209 already refuses to imported extensions, stated here for the
# package's own source, and it is the body governance/relocation/relocation-plan.md section 5
# proposed for the boundary the native lane used to be.
DENYLISTED = {"ctypes", "socket", "subprocess"}
# Both roots are scanned. Only the shipped one ever was: tests/test_architecture_inventory.py and
# tests/test_layer_contract.py read ``oaif/``, and a top-level destination outside them is
# invisible to every gate in the repository, which is how a relocation would end up proving the
# boundary clean by walking outside its field of view.
BOUNDARY_ROOTS = ("oaif", "tools")
# Measured 2026-12-23 by boundary_modules() below, over both roots, recursive and sorted. Pinned
# as a census rather than a count so the scan cannot go green by losing modules: a gate whose
# field of view shrank reports the same empty offender list as a gate whose tree is clean.
MEASURED_PACKAGE_CENSUS = (
    "oaif/__init__.py", "oaif/__main__.py", "oaif/architecture.py", "oaif/artifacts.py",
    "oaif/baseline.py", "oaif/catalog.py", "oaif/composition.py",
    "oaif/composition_dimensions.py", "oaif/composition_flows.py", "oaif/composition_scopes.py",
    "oaif/contract.py", "oaif/dds_types.py", "oaif/digest_index.py", "oaif/extensions.py",
    "oaif/interop.py", "oaif/models.py", "oaif/outcome.py", "oaif/payload.py",
    "oaif/profile_registry.py", "oaif/qualification.py", "oaif/register.py", "oaif/sdk.py",
    "oaif/sdk_emitters.py", "oaif/sdk_static.py", "oaif/semantics.py", "oaif/status.py",
    "oaif/status_io.py", "oaif/status_render.py", "oaif/tck.py", "oaif/value.py",
    "oaif/vocabulary.py", "oaif/wire.py",
)
MEASURED_LANE_CENSUS = (
    # tools/campaign_gate.py joined this root on 2026-12-24 (finding O2-017): it reads the published
    # coverage record and refuses a report whose campaign exited non-zero. Its module-scope imports are
    # argparse, json, sys, pathlib and typing, so it adds no host need -- the census pin grows because
    # the scan sees one more module, not because an exemption widened; the host-import census below is
    # what carries the second claim, and it does not name the file.
    "tools/campaign_gate.py",
    "tools/native.py", "tools/native_abi.py", "tools/native_accelerator.py", "tools/native_bus.py",
    "tools/native_ceremony.py", "tools/native_column.py", "tools/native_description.py",
    "tools/native_device.py", "tools/native_diagnostics.py", "tools/native_evidence.py",
    "tools/native_headers.py", "tools/native_industrial.py", "tools/native_measurement.py",
    "tools/native_middleware.py", "tools/native_osi.py", "tools/native_pins.py",
    "tools/native_ros2.py", "tools/native_rpc.py", "tools/native_scenario.py",
    "tools/native_serialization.py", "tools/native_transport.py", "tools/native_v2x.py",
    "tools/review_census.py", "tools/version_sync.py",
)
# The quarantine declaration of tests/test_cli_surface.py, read back from that file by
# campaign_modules() and intersected with the census of the root being scanned; this is the part
# of it that the shipped package still carries after owner decision G-3. Asserted against the
# measurement rather than trusted, because a survivor set copied into two files is two chances
# for one of them to go stale.
MEASURED_CAMPAIGN_IN_PACKAGE = ("dds_types",)
# Module-scope host imports that are not the campaign lane and are not exempt from this check by
# the quarantine: the freeze manifest, the register's provenance and the review census shell out
# to git plumbing, and the qualification intake probes a kernel handle so that it can say in
# evidence that it did. All four predate the lane, none is a lane member, and each is declared
# per file with the exact roots measured below, so an exemption can neither grow to cover a new
# importer nor outlive the code that needed it. governance/relocation/relocation-plan.md section 5
# assumed the trio appeared only in the native lane; on this tree it does not, and the
# contradiction is recorded here instead of being exempted by widening a set.
AUTHORING_HOST_IMPORTS = {
    "oaif/baseline.py": {"subprocess"},
    "oaif/qualification.py": {"ctypes"},
    "oaif/register.py": {"subprocess"},
    "tools/review_census.py": {"subprocess"},
}
# Every module-scope host import either root actually carries, measured 2026-12-23. The
# destination half of this is the lane's host requirement kept visible as data: it is what a
# green boundary run must not be able to report as an empty set, and it is what the exemption
# list is checked against, so an exemption that suppresses no measured refusal is rot here
# rather than a silent widening of the gate.
MEASURED_HOST_IMPORT_CENSUS = {
    "oaif/baseline.py": ("subprocess",),
    "oaif/dds_types.py": ("cyclonedds",),
    "oaif/qualification.py": ("ctypes",),
    "oaif/register.py": ("subprocess",),
    "tools/native_abi.py": ("ctypes",),
    "tools/native_accelerator.py": ("ctypes",),
    "tools/native_ceremony.py": ("ctypes",),
    "tools/native_column.py": ("ctypes",),
    "tools/review_census.py": ("subprocess",),
}


def gates_doc():
    return json.loads(GATES_PATH.read_text(encoding="utf-8"))


def module_level_import_roots(tree):
    roots = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def module_level_imports(path):
    return module_level_import_roots(ast.parse(path.read_text(encoding="utf-8")))


def campaign_modules():
    """The single quarantine declaration, read from the module that owns it.

    relocation-plan.md section 5 asks for ``BOUNDARY_EXEMPT`` to be read rather than restated, so
    that the exemption set is itself an assertion target: this returns what
    tests/test_cli_surface.py declares, and nothing here copies it.
    """
    from test_layer_contract import campaign_modules as read

    return set(read())


def boundary_modules(roots=None, base=None):
    """Every scanned module as ``(relative path, Path, exempt)`` for each boundary root.

    Recursive on the same ground the layer reader was repaired on, and ``__pycache__`` excluded so
    a compiled tree cannot stand in for a source one. ``exempt`` is the quarantine declaration
    intersected with the census of the root the module was found in: a declared name that lives in
    neither root exempts nothing, which the caller reports as a stale exemption instead of here
    silently matching a path.
    """
    base = ROOT if base is None else base
    roots = BOUNDARY_ROOTS if roots is None else roots
    campaign = campaign_modules()
    out = []
    for name in roots:
        for path in sorted((base / name).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            out.append((f"{name}/{path.name}", path, path.stem in campaign))
    return out


def boundary_findings(modules, declared):
    """``[(relative path, sorted undeclared host roots)]`` for the scanned modules.

    Pure over what it is handed, so the test can feed it a planted module and watch the refusal
    fire on a case of its own making instead of trusting an empty list over a tree the reader
    might not have been looking at.
    """
    offenders = []
    for rel, path, exempt in modules:
        if exempt:
            continue
        found = module_level_imports(path) & (VENDOR_SDKS | DENYLISTED)
        undeclared = sorted(found - declared.get(rel, set()))
        if undeclared:
            offenders.append((rel, undeclared))
    return offenders


def host_import_census(modules):
    """``{relative path: sorted host roots}`` for every scanned module that carries one.

    Exempt modules are counted too: this is the destination root kept legible as data, the thing
    that distinguishes a boundary the check measured from a boundary the check was told about.
    """
    out = {}
    for rel, path, _ in modules:
        found = module_level_imports(path) & (VENDOR_SDKS | DENYLISTED)
        if found:
            out[rel] = tuple(sorted(found))
    return out


class ReleaseGates(unittest.TestCase):
    def test_release_gates_schema(self):
        doc = gates_doc()
        self.assertLessEqual({"format", "candidate_version", "status", "gates"}, set(doc),
                             "required top-level keys missing")
        self.assertLessEqual(set(doc), {"format", "candidate_version", "status", "gates",
                                        "gate_state_provenance", "gate_evidence", "decisions"},
                             "unexpected top-level keys; decisions is only lawful with a real record")
        if "decisions" in doc:
            self.assertIsInstance(doc["decisions"], dict)
        self.assertEqual(doc["format"], FORMAT)
        self.assertEqual(doc["status"], STATUS, "status may change only by owner decision record")
        self.assertRegex(doc["candidate_version"], r"^\d+\.\d+\.\d+$")
        gates = doc["gates"]
        self.assertEqual(set(gates), set(EXPECTED_GATES), "gate key set drifted from the recorded gates")
        # Owner scope change excludes process assessment from an interface-standard release.
        self.assertNotIn("automotive_spice_assessment", gates)
        self.assertNotIn("automotive_spice_assessment", doc["gate_evidence"])
        # Dated 2026-12-26: this assertion read `assertEqual(gates["release_authorization"],
        # "NOT_GRANTED")` until the owner decision recorded in
        # governance/owner-decisions-2026-12-26.md reversed the no-tag clause of owner decision G-4.
        # The value is still pinned, not released: the grant is lawful only together with its decision
        # record, which test_granted_gates_require_decision_records refuses without.
        self.assertEqual(gates["release_authorization"], "GRANTED")
        for name, value in gates.items():
            with self.subTest(gate=name):
                self.assertIsInstance(value, str)
                self.assertTrue(value)
        # CI-10: the register must say outright that its expected states are self-attested,
        # in the same style the freeze record uses for its own verdict_at_source_revision
        # limitation, so a reviewer can see which gate claims move claim-and-check together.
        provenance = doc.get("gate_state_provenance")
        self.assertIsInstance(provenance, dict,
                              "release-gates.json must carry a gate_state_provenance note")
        self.assertIs(provenance.get("self_attested"), True,
                      "the self-attestation limitation must be stated, not implied")
        self.assertIs(provenance.get("external_pinned_record"), False,
                      "an externally pinned record does not exist; claiming one would be false")
        self.assertIn("tests/test_release_gates.py", provenance.get("expected_states_pinned_by", ""),
                      "the note must name the in-tree module that pins the expected states")
        self.assertIn("self-attested", provenance.get("limitation", ""),
                      "the note must name the self-attestation limitation")
        # GOV-04: every gate carries an evidence/owner entry; a withheld gate names its
        # planned method or records the absence outright; an evidence path must exist.
        evidence = doc.get("gate_evidence")
        self.assertIsInstance(evidence, dict, "release-gates.json must carry a gate_evidence map")
        self.assertEqual(set(evidence), set(gates),
                         "every gate must have exactly one evidence/owner entry, no more and no fewer")
        for name, entry in evidence.items():
            with self.subTest(gate=name):
                self.assertIsInstance(entry, dict)
                ref = entry.get("evidence")
                self.assertTrue(ref is None or (isinstance(ref, str) and ref),
                                f"{name}: evidence must be a path or null")
                if ref is not None:
                    path = ROOT / ref
                    self.assertTrue(path.is_file() and path.is_relative_to(ROOT),
                                    f"{name}: evidence path {ref!r} does not exist in the tree")
                self.assertIsInstance(entry.get("owner"), str)
                self.assertTrue(entry["owner"].strip(), f"{name}: gate evidence lacks an owner")
                method = entry.get("planned_method")
                if gates[name].startswith("NOT_"):
                    self.assertIsInstance(method, str,
                                          f"{name}: a withheld gate must name its planned method "
                                          "or record that none exists")
                    self.assertTrue(method.strip(), f"{name}: planned_method is empty")
                else:
                    self.assertTrue(method is None or isinstance(method, str),
                                    f"{name}: planned_method must be null or a string")

    def test_release_gates_candidate_version(self):
        init = (ROOT / "oaif" / "__init__.py").read_text(encoding="utf-8")
        declared = re.search(r'^__version__ = "([^"]+)"', init, re.M).group(1)
        self.assertEqual(gates_doc()["candidate_version"], declared,
                         "release gates must name the same candidate version the package declares")

    def test_release_gates_values_allowed(self):
        gates = gates_doc()["gates"]
        for name, allowed in EXPECTED_GATES.items():
            with self.subTest(gate=name):
                self.assertIn(gates[name], allowed, "gate value is not one of the allowed literals")

    def test_release_gates_non_approval_preserved(self):
        gates = gates_doc()["gates"]
        for name, truthful in PRESERVED.items():
            with self.subTest(gate=name):
                self.assertEqual(gates[name], truthful,
                                 "truthful pending state flipped; an admission needs a decision record, "
                                 "not a status edit")

    def test_granted_gates_require_decision_records(self):
        doc = gates_doc()
        gates = doc["gates"]
        decisions = doc.get("decisions", {})
        for name, positive in ADMISSION_POSITIVE.items():
            with self.subTest(gate=name):
                if gates[name] != positive:
                    continue
                record = decisions.get(name)
                self.assertIsInstance(record, dict, f"{name}={positive} without a decision record")
                path = ROOT / record.get("record", "")
                self.assertTrue(record.get("record") and path.is_file() and path.is_relative_to(ROOT),
                                f"{name}: decision record path must exist in the tree")
                for field in ("actor", "date"):
                    self.assertIsInstance(record.get(field), str)
                    self.assertTrue(record[field].strip(), f"{name}: decision record lacks {field}")
                self.assertRegex(record["date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertNotIn("agent", record["actor"].lower(),
                                 "an agent-authored record is not an independent human approval")

    def test_no_mandatory_runtime_dependencies(self):
        pins = {line.split("==")[0].strip().lower()
                for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
                if "==" in line}
        self.assertTrue(pins, "requirements.txt declares no pins")
        self.assertLessEqual(pins, REVIEW_TOOLS,
                             "authoring install path must stay limited to pinned review tools")
        for name in sorted(VENDOR_SDKS):
            self.assertNotIn(name, pins, f"{name} made the authoring path mandatory")
        # Owner decision G-3 (2026-12-23) moved the reference-slice campaign lane to tools/, so the
        # shipped package no longer needs a per-filename carve-out for the CycloneDDS adapter: the
        # single quarantine declaration of tests/test_cli_surface.py names it, and this reads that
        # declaration. A module that is not in it is authoring surface and must not need an SDK.
        campaign = campaign_modules()
        self.assertIn("dds_types", campaign, "the vendor adapter this gate used to exempt by "
                                        "filename is no longer named by the quarantine "
                                        "declaration, so it is authoring surface now")
        for path in sorted((ROOT / "oaif").glob("*.py")):
            if path.name in CORE_MODULES:
                with self.subTest(module=path.name):
                    self.assertLessEqual(module_level_imports(path), CORE_MODULES[path.name])
            elif path.stem not in campaign:
                with self.subTest(module=path.name):
                    self.assertEqual(module_level_imports(path) & VENDOR_SDKS, set(),
                                     "vendor SDK imported at module level; authoring must not need it")
            else:
                with self.subTest(module=path.name):
                    self.assertEqual(module_level_imports(path) & VENDOR_SDKS, {"cyclonedds"},
                                     "the declared campaign survivor inside the shipped package "
                                     "changed what it needs; the exemption above covers it by name "
                                     "and would go unnoticed otherwise")
        lane = (ROOT / "tools" / "native.py").read_text(encoding="utf-8")
        self.assertIn("    from oaif.dds_types import", lane,
                      "dds_types (module-level cyclonedds) must stay behind a function-local "
                      "import, in the lane that reaches it from outside the package too")
        self.assertNotRegex(lane, r"(?m)^from oaif\.dds_types import",
                            "the quarantined lane must not import dds_types at module scope; the "
                            "CycloneDDS SDK would become a load-time requirement of the lane")


    def test_no_hardware_dependent_import_reaches_the_contract_only_lane(self):
        """The contract-only lane must be installable and runnable with the authoring pins alone.

        This is the check governance/relocation/relocation-plan.md section 5 handed to wave 3, landed
        by owner decision G-3 (2026-12-23) in the same commit that moved the lane to tools/. Three
        properties make it a gate rather than a comment. It runs over both roots, so the destination is
        not clean merely by sitting outside every other reader's field of view. The exemption set is
        read out of the single CAMPAIGN_MODULES declaration in tests/test_cli_surface.py rather than
        restated here, so the exemption is itself an assertion target. And each root's census is pinned,
        so a scan that stopped seeing modules reports a difference instead of the same green an empty
        offender list always reports.

        It is a change detector over this repository's own source. It approves nothing, qualifies no
        binding and asserts no host was tested on.
        """
        modules = boundary_modules()
        campaign = campaign_modules()
        self.assertTrue(campaign, "the quarantine declaration names nothing, so the exemption applied "
                                  "below covers no module and a green run would prove nothing either")
        names = {"oaif": [rel[len("oaif/"):-3] for rel, _, _ in modules if rel.startswith("oaif/")],
                 "tools": [rel[len("tools/"):-3] for rel, _, _ in modules if rel.startswith("tools/")]}
        for root, census in (("oaif", MEASURED_PACKAGE_CENSUS), ("tools", MEASURED_LANE_CENSUS)):
            with self.subTest(root=root):
                self.assertEqual([f"{root}/{name}.py" for name in names[root]], list(census),
                                 f"the scan of {root}/ stopped seeing modules, so this check would pass "
                                 "by shrinking rather than because the tree is clean")
        stale = sorted(name for name in campaign if name not in set(names["oaif"]) | set(names["tools"]))
        self.assertEqual(stale, [], "the quarantine exemption names a module neither scanned root "
                                    "carries, so it exempts nothing and hides the fact that it does")
        survivors = sorted(name for name in campaign if name in names["oaif"])
        self.assertEqual(survivors, list(MEASURED_CAMPAIGN_IN_PACKAGE),
                         "a campaign member moved back inside the shipped package, or the declared "
                         "survivor left it; either changes what an installed wheel needs a host for")
        self.assertEqual(boundary_findings(modules, AUTHORING_HOST_IMPORTS), [],
                         "a module imports a vendor SDK, ctypes, socket or subprocess at module scope "
                         "with no declaration covering it; the contract-only lane must not need it")
        # The exemptions have to suppress measured refusals, or they are rot. This census is both roots'
        # module-scope host imports as data: the destination half is the quarantined lane's host
        # requirement kept visible rather than asserted away, and a lane module gaining a second kind of
        # host import changes this pin instead of passing under a set-wide exemption.
        measured = host_import_census(modules)
        self.assertEqual(measured, MEASURED_HOST_IMPORT_CENSUS,
                         "the module-scope host-import census of the two roots moved; the quarantine "
                         "is documented against this measurement, so it moves with it or not at all")
        self.assertTrue(measured, "neither root carries a single host import, which means the lane left "
                                  "no trace here and the scan above is looking at nothing")
        for rel, roots in sorted(AUTHORING_HOST_IMPORTS.items()):
            with self.subTest(site=rel):
                self.assertEqual(set(measured.get(rel, ())), roots,
                                 f"{rel} is declared as a non-campaign authoring host-import site but "
                                 f"measures {sorted(measured.get(rel, ()))}; the declaration and the "
                                 "code have to move together")
        # Reader anti-vacuity, from relocation-plan.md section 5: the denylist names must be detected
        # and an ordinary standard library module must not be, or a green run is the reader's silence.
        for probe, expect in (("import ctypes", True), ("import socket", True),
                              ("import subprocess", True), ("import onnxruntime", True),
                              ("import json", False), ("from pathlib import Path", False)):
            with self.subTest(probe=probe):
                found = module_level_import_roots(ast.parse(probe)) & (VENDOR_SDKS | DENYLISTED)
                self.assertEqual(bool(found), expect,
                                 f"the reader mis-detects {probe!r}; a green boundary run would be vacuous")
        # The shape the rule is about is module scope: a function-local import stays a refusal at use
        # time rather than an install-time requirement, so it must read as clean here. Pinning it stops
        # a future reader repair from silently converting every lazy import into an offender.
        lazy = module_level_import_roots(ast.parse("def f():\n    import subprocess\n"))
        self.assertEqual(lazy & (VENDOR_SDKS | DENYLISTED), set(),
                         "the reader no longer distinguishes module scope from function scope, so the "
                         "function-local vendor imports this package depends on would all go red")
        # Rule anti-vacuity: a planted module in each root is refused, and the same plant named by the
        # quarantine declaration is not. Both halves run through the same function the tree did.
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            for root in BOUNDARY_ROOTS:
                (base / root).mkdir()
                (base / root / "clean.py").write_text("import json\n", encoding="utf-8")
                (base / root / "planted.py").write_text("import subprocess\n", encoding="utf-8")
            planted = boundary_modules(base=base)
            self.assertEqual(boundary_findings(planted, {}),
                             [("oaif/planted.py", ["subprocess"]), ("tools/planted.py", ["subprocess"])],
                             "a planted module-scope subprocess import survived the check in at least "
                             "one root, so the clean result over the real tree measures nothing")
            self.assertEqual(host_import_census(planted),
                             {"oaif/planted.py": ("subprocess",), "tools/planted.py": ("subprocess",)},
                             "the census does not see the plant either, so the pin above is not a "
                             "measurement of the roots")
            for root in BOUNDARY_ROOTS:
                stem = sorted(campaign)[0] if root == "oaif" else sorted(
                    name for name in campaign if name not in MEASURED_CAMPAIGN_IN_PACKAGE)[0]
                (base / root / f"{stem}.py").write_text("import ctypes\n", encoding="utf-8")
                exempted = boundary_findings(boundary_modules(base=base), {})
                self.assertNotIn(f"{root}/{stem}.py", [rel for rel, _ in exempted],
                                 f"the exemption set does not suppress a refusal for {root}/{stem}.py, "
                                 "so it is decoration rather than the boundary this decision drew")


    def test_ps_published_gate_record_is_the_committed_file(self):
        """The generated view serves this file byte for byte, so its verbatim claim is checkable.

        A published status record states its gate values are copied verbatim from
        governance/release-gates.json. This compares the served bytes with the committed bytes and
        re-reads the gate values through the same loader this suite uses. It is a mechanical copy
        check only: it approves, accepts or qualifies nothing, and it records no reviewer, actor or
        decision date for any gate.
        """
        from oaif import status
        record, files = status.build("0123456789abcdef0123456789abcdef01234567")
        served = dict(files)[GATES_PATH.relative_to(ROOT).as_posix()]
        self.assertEqual(served, GATES_PATH.read_bytes(), "the served gate file is not the committed bytes")
        document = json.loads(served.decode("utf-8"))
        self.assertEqual(document, gates_doc())
        self.assertEqual(record["gates"], document["gates"])
        self.assertEqual(record["candidate_version"], document["candidate_version"])
        self.assertEqual(record["candidate_state"], document["status"])
        self.assertEqual(record["format"], status.SITE_FORMAT)
        paths = {item["path"] for item in record["published"]["files"]}
        self.assertIn(status.provenance_files(document["candidate_version"])[1], paths,
                      "the freeze manifest for this candidate version is not served")
        for key in EXPECTED_GATES:
            self.assertIn(key, document["gates"])


if __name__ == "__main__":
    unittest.main()
