# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-input checks for the literal record-type caller evidence artifact.

Validates internal consistency of governance/record-type-caller-evidence-2026-12-17.json
against the shared-record review index. When sibling ZARC/ZARC-Studio checkouts are
present, re-verifies that every recorded commit/tree/blob identity still exists in
those exact trees. Literal matches are path/line evidence only; this test never
infers semantic caller roles or rights clearance.

The artifact is produced by ``governance/caller_evidence_census.py`` and cannot be
regenerated hermetically: it needs read-only sibling clones at the exact recorded
commits, and ``--ref`` is a single value applied to both repositories while the two
recorded commits differ. Byte-for-byte regeneration is therefore asserted nowhere;
instead ``test_reproduce_command_is_documented_and_consistent`` proves statically
(that the documented reproduce invocation exists, that it names real argparse
options of the script, and that the script's declared output path, schema and input
index agree with the committed artifact's self-declared provenance.
"""
import ast
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "governance/record-type-caller-evidence-2026-12-17.json"
INDEX = ROOT / "governance/shared-record-review-index.json"
CENSUS = ROOT / "governance/caller_evidence_census.py"
DOC = ROOT / "docs/draft-consumer-adoption.md"
REPRODUCE = ("python -m governance.caller_evidence_census --zarc ../ZARC "
             "--studio ../ZARC-Studio --output "
             "governance/record-type-caller-evidence-2026-12-17.json")
HEX40 = re.compile(r"^[a-f0-9]{40}$")
REPOSITORIES = ("zarc-labs/ZARC", "zarc-labs/ZARC-Studio")
SIBLINGS = {"zarc-labs/ZARC": Path("C:/workspace/ZARC"),
            "zarc-labs/ZARC-Studio": Path("C:/workspace/ZARC-Studio")}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def census_static_view(source):
    """Extract module string constants and declared argparse options without executing."""
    tree = ast.parse(source)
    constants, options, required = {}, set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    constants[target.id] = node.value.value
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            flag = node.args[0].value
            options.add(flag)
            if "required=True" in ast.unparse(node):
                required.add(flag)
    return constants, options, required


def tree_blobs(repository, commit):
    listed = subprocess.run(["git", "--no-replace-objects", "-C", str(repository),
                             "ls-tree", "-r", commit],
                            check=True, capture_output=True).stdout
    blobs = {}
    for raw in listed.split(b"\n"):
        if not raw:
            continue
        meta, path = raw.split(b"\t", 1)
        fields = meta.split()
        if fields[1] == b"blob":
            blobs[path.decode("utf-8")] = fields[2].decode("ascii")
    return blobs


class RecordTypeCallerEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.report = read(ARTIFACT)
        self.index = read(INDEX)

    def test_review_scope_and_identity(self):
        self.assertEqual(self.report["schema"], "oaif.record-type-caller-evidence/1")
        self.assertEqual(self.report["status"], "REVIEW_INPUT_ONLY")
        self.assertIs(self.report["normative_admission"], False)
        self.assertEqual(self.report["authority"], "zarc-labs/ZARC")
        self.assertEqual(self.report["record_index_input"], "governance/shared-record-review-index.json")
        self.assertTrue(self.report["method"])
        self.assertTrue(self.report["limitations"])

    def test_exact_source_revisions(self):
        sources = self.report["sources"]
        self.assertEqual(set(sources), set(REPOSITORIES))
        for row in sources.values():
            self.assertTrue(HEX40.match(row["commit"]))
            self.assertTrue(HEX40.match(row["tree"]))
            self.assertIsInstance(row["blob_count"], int)
            self.assertGreater(row["blob_count"], 0)

    def test_every_indexed_record_type_has_evidence_rows(self):
        indexed = {row["record_type"] for row in self.index["records"]}
        recorded = {row["record_type"] for row in self.report["records"]}
        self.assertEqual(len(indexed), len(self.index["records"]))
        self.assertEqual(recorded, indexed)
        self.assertEqual(len(self.report["records"]), len(indexed))
        without = set(self.report["record_types_without_literal_evidence"])
        for row in self.report["records"]:
            self.assertEqual(row["literal"], row["record_type"])
            self.assertEqual(set(row["repositories"]), set(REPOSITORIES))
            total = 0
            for repository, rows in row["repositories"].items():
                for anchor in rows:
                    self.assertIsInstance(anchor["path"], str)
                    self.assertTrue(anchor["path"])
                    self.assertTrue(HEX40.match(anchor["git_blob"]))
                    lines = anchor["lines"]
                    self.assertTrue(lines)
                    self.assertEqual(lines, sorted(set(lines)))
                    self.assertTrue(all(type(n) is int and n > 0 for n in lines))
                    self.assertEqual(anchor["match_count"], len(lines))
                    total += 1
            self.assertEqual(row["total_files"], total)
            self.assertEqual(row["record_type"] in without, total == 0)
        self.assertEqual(self.report["summary"]["record_types"], len(indexed))
        self.assertEqual(self.report["summary"]["record_types_with_literal_evidence"]
                         + self.report["summary"]["record_types_without_literal_evidence"],
                         len(indexed))

    def test_recorded_identities_exist_in_sibling_trees_when_available(self):
        for name, path in SIBLINGS.items():
            if not (path / ".git").exists():
                continue
            source = self.report["sources"][name]
            commit = source["commit"]
            listed = subprocess.run(["git", "--no-replace-objects", "-C", str(path),
                                     "cat-file", "-t", commit],
                                    check=True, capture_output=True).stdout.strip()
            self.assertEqual(listed, b"commit")
            tree = subprocess.run(["git", "--no-replace-objects", "-C", str(path),
                                   "rev-parse", commit + "^{tree}"],
                                  check=True, capture_output=True).stdout.strip().decode()
            self.assertEqual(tree, source["tree"])
            blobs = tree_blobs(path, commit)
            self.assertEqual(len(blobs), source["blob_count"])
            for row in self.report["records"]:
                for anchor in row["repositories"][name]:
                    self.assertEqual(blobs.get(anchor["path"]), anchor["git_blob"])


    def test_reproduce_command_is_documented_and_consistent(self):
        self.assertTrue(CENSUS.is_file(), "census generator is missing")
        self.assertTrue(DOC.is_file(), "reproduce documentation is missing")
        doc = DOC.read_text(encoding="utf-8")
        self.assertIn(REPRODUCE, doc,
                      "recorded reproduce invocation is missing from the adoption doc")
        constants, options, required = census_static_view(
            CENSUS.read_text(encoding="utf-8"))
        for flag in ("--zarc", "--studio", "--ref", "--output"):
            self.assertIn(flag, options, f"census no longer declares {flag}")
        self.assertEqual({"--zarc", "--studio"}, required)
        # The documented command refreshes exactly the artifact this test guards.
        self.assertEqual(constants["OUTPUT"], ARTIFACT.relative_to(ROOT).as_posix())
        self.assertEqual(constants["SCHEMA"], self.report["schema"])
        self.assertEqual(constants["INDEX"], self.report["record_index_input"])
        self.assertTrue((ROOT / constants["INDEX"]).is_file())
        # Self-declared provenance must remain review-scoped and method-honest.
        self.assertEqual(self.report["status"], "REVIEW_INPUT_ONLY")
        self.assertIs(self.report["normative_admission"], False)
        self.assertIn("git grep -F", self.report["method"])
        self.assertTrue(any("exact recorded commits" in limitation
                            for limitation in self.report["limitations"]),
                        "artifact no longer declares its exact-revision binding")
        self.assertEqual(set(self.report["sources"]), set(REPOSITORIES))
        for name, row in self.report["sources"].items():
            self.assertEqual(row["ref"], "origin/main", name)
            self.assertTrue(HEX40.match(row["commit"]), name)
            self.assertEqual(self.report["summary"]["record_types"],
                             len(self.index["records"]))


if __name__ == "__main__":
    unittest.main()