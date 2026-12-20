"""Executable backing for governance/release-gates.json and release-posture claims.

This suite pins the truthful gate state: admission-shaped gates stay in their
not-approved literals (NOT_APPROVED, NOT_RECORDED, NOT_RUN, NOT_GRANTED,
NOT_AUTHORIZED, BLOCKED) and any positive admission additionally requires a
decision record that exists in the tree. It never fabricates, infers or
auto-satisfies an approval; passing here means the recorded state is intact, not
that any gate is approved. It also checks the mechanical release-posture claim
behind OAIF2-028: the authoring surface pulls in no cloud, vendor or AI runtime.
"""
import ast
import json
import re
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
# The truthful state measured at authoring time; a flip must be a deliberate,
# human-recorded change, so it fails here until a decision record exists (see the
# decision-record test) and this expectation is consciously rewritten.
PRESERVED = {
    "normative_admission": "NOT_APPROVED",
    "rights_clearance": "NOT_RECORDED",
    "independent_review": "NOT_RUN",
    "independent_implementations": "NOT_RUN",
    "external_binding_qualification": "NOT_RUN",
    "hardware_and_runtime_qualification": "NOT_RUN",
    "production_qualification": "NOT_RUN",
    "security_and_trust_qualification": "NOT_RUN",
    "supply_chain_integrity": "NOT_RUN",
    "release_authorization": "NOT_GRANTED",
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


def gates_doc():
    return json.loads(GATES_PATH.read_text(encoding="utf-8"))


def module_level_imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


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
        for path in sorted((ROOT / "oaif").glob("*.py")):
            if path.name in CORE_MODULES:
                with self.subTest(module=path.name):
                    self.assertLessEqual(module_level_imports(path), CORE_MODULES[path.name])
            elif path.name != "dds_types.py":
                with self.subTest(module=path.name):
                    self.assertEqual(module_level_imports(path) & VENDOR_SDKS, set(),
                                     "vendor SDK imported at module level; authoring must not need it")
        native = (ROOT / "oaif" / "native.py").read_text(encoding="utf-8")
        self.assertIn("    from .dds_types import", native,
                      "dds_types (module-level cyclonedds) must stay behind a function-local import")
        self.assertNotRegex(native, r"(?m)^from \.dds_types import",
                            "oaif.native must not import dds_types at module level")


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
