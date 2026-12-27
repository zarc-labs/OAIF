"""Contract-only release gate invariants.

These tests verify the shape and truthfulness of the release record. They do not
turn missing legal, independent-review, or owner evidence into a pass.
"""

import ast
import json
import re
import unittest
from pathlib import Path

import oaif

ROOT = Path(__file__).resolve().parents[1]
GATES_PATH = ROOT / "governance" / "release-gates.json"
FORMAT = f"oaif.release-gates/{oaif.__version__.split('.')[0]}"
STATUS = "FROZEN_REVIEW_CANDIDATE"
REQUIRED_GATES = {
    "owner_design_direction", "normative_admission", "rights_clearance",
    "independent_review", "security_semantics_review", "supply_chain_integrity",
    "release_authorization", "binding_reference_slice_campaign",
    "binding_catalog_integrity", "requirements_traceability", "contract_conformance",
    "design_baseline_freeze",
}
WITHHELD = {
    "rights_clearance": "OWNER_WAIVED",
    "independent_review": "OWNER_WAIVED",
    "security_semantics_review": "LOCAL_PASS",
    "supply_chain_integrity": "LOCAL_PASS",
    "release_authorization": "OWNER_WAIVED",
    "binding_catalog_integrity": "LOCAL_PASS",
    "requirements_traceability": "LOCAL_PASS",
    "contract_conformance": "LOCAL_PASS",
}
# Repository-integrity tooling may use bounded local git plumbing. Runtime and
# host/device imports are not part of the contract authoring package.
FORBIDDEN_IMPORTS = {"socket"}


def gates_doc():
    return json.loads(GATES_PATH.read_text(encoding="utf-8"))


class ReleaseGates(unittest.TestCase):
    def test_release_gates_schema_and_version(self):
        document = gates_doc()
        self.assertEqual(document["format"], FORMAT)
        self.assertEqual(document["status"], STATUS)
        self.assertEqual(document["candidate_version"], oaif.__version__)
        self.assertEqual(set(document["gates"]), REQUIRED_GATES)
        self.assertEqual(set(document["gate_evidence"]), REQUIRED_GATES)
        for name, value in document["gates"].items():
            self.assertIsInstance(value, str, name)
            self.assertTrue(value.strip(), name)
            entry = document["gate_evidence"][name]
            self.assertIsInstance(entry.get("owner"), str)
            evidence = entry.get("evidence")
            if evidence is not None:
                self.assertTrue((ROOT / evidence).is_file(), f"missing evidence: {evidence}")
            if value.startswith("NOT_") or value == "BLOCKED":
                self.assertTrue(entry.get("planned_method"), name)

    def test_release_gates_do_not_claim_unprovided_evidence(self):
        gates = gates_doc()["gates"]
        for name, expected in WITHHELD.items():
            self.assertEqual(gates[name], expected, name)

    def test_exact_release_authorization_is_not_forged(self):
        authorization = (ROOT / "governance/evidence/release-authorization.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Status: OWNER_WAIVED", authorization)
        self.assertIsNone(re.search(r"(?m)^SHA-256:\s*[0-9a-f]{64}$", authorization))

    def test_contract_only_package_has_no_host_or_runtime_imports(self):
        for path in sorted((ROOT / "oaif").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            imports = set()
            for node in tree.body:
                if isinstance(node, ast.Import):
                    imports.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    imports.add(node.module.split(".")[0])
            self.assertFalse(imports & FORBIDDEN_IMPORTS, f"host/runtime import in {path}")

    def test_removed_trees_are_not_required_by_the_resolver(self):
        source = (ROOT / "oaif/contract.py").read_text(encoding="utf-8")
        match = re.search(r"DATA_DIRS\s*=\s*(\([^)]*\))", source, re.S)
        self.assertIsNotNone(match)
        directories = ast.literal_eval(match.group(1))
        self.assertNotIn("research", directories)
        self.assertNotIn("collection", directories)
        for name in directories:
            self.assertTrue((ROOT / name).is_dir(), name)

