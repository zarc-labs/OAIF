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

Sibling checkout locations are resolved at run time (``OAIF_ZARC_CHECKOUT`` /
``OAIF_STUDIO_CHECKOUT``, otherwise the ``../ZARC`` and ``../ZARC-Studio`` siblings
used by the documented reproduce invocation) and each candidate is accepted only when
its ``origin`` remote is the recorded repository. When no sibling checkout is usable
the re-verification reports itself as skipped together with the reason and the
variable to set, instead of silently passing on the machines that lack them.
"""
import ast
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
# Sibling checkouts are read-only inputs, never build dependencies: this repository
# must stay independently consumable, so the location is resolved rather than
# recorded. ``OAIF_ZARC_CHECKOUT`` / ``OAIF_STUDIO_CHECKOUT`` override the default,
# which is the repo-relative sibling convention already documented as the census
# reproduce invocation in ``docs/draft-consumer-adoption.md`` (``../ZARC``,
# ``../ZARC-Studio``). Absent a usable checkout the sibling re-verification is
# skipped with the reason in the test output instead of passing silently.
SIBLING_ENV = {"zarc-labs/ZARC": "OAIF_ZARC_CHECKOUT",
               "zarc-labs/ZARC-Studio": "OAIF_STUDIO_CHECKOUT"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git_at(checkout, *arguments):
    """Run a read-only Git query against a sibling checkout."""
    return subprocess.run(["git", "--no-replace-objects", "-C", str(checkout), *arguments],
                          check=False, capture_output=True)


def sibling_checkout(repository):
    """Resolve a usable read-only sibling checkout for one recorded repository.

    Returns ``(path, None)`` when the checkout exists and its ``origin`` remote is
    that repository, otherwise ``(None, reason)`` naming the candidate that was
    tried and how to provide the checkout. No absolute checkout path is recorded in
    this file: a location that only exists on one machine makes the sibling
    re-verification dead code everywhere else.
    """
    variable = SIBLING_ENV[repository]
    override = os.environ.get(variable)
    if override:
        candidates = [(Path(override), "environment variable " + variable)]
    else:
        relative = ROOT.parent / repository.rsplit("/", 1)[-1]
        candidates = [(relative, "repo-relative sibling " + relative.as_posix())]
    for path, origin in candidates:
        if not (path / ".git").exists():
            return None, (f"{origin} is not a Git checkout; set {variable} to a "
                          f"read-only clone of {repository}")
        remote = git_at(path, "config", "--get", "remote.origin.url")
        url = remote.stdout.decode("utf-8", "replace").strip()
        canonical = url[:-4] if url.endswith(".git") else url
        if remote.returncode != 0 or not canonical.rstrip("/").endswith("/" + repository):
            return None, (f"{origin} (candidate {path.as_posix()}) has origin {url or 'unset'}, "
                          f"which is not {repository}; set {variable} to a read-only clone "
                          f"of {repository}")
        return path, None
    raise AssertionError("sibling candidate resolution produced no candidate")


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
        verified, unverified = [], []
        for name in REPOSITORIES:
            path, reason = sibling_checkout(name)
            if path is None:
                unverified.append(f"{name}: {reason}")
                continue
            source = self.report["sources"][name]
            commit = source["commit"]
            listed = git_at(path, "cat-file", "-t", commit)
            self.assertEqual(listed.stdout.strip(), b"commit",
                             f"{name}: recorded commit {commit} is not a commit object "
                             f"at {path}")
            tree = git_at(path, "rev-parse", commit + "^{tree}")
            self.assertEqual(tree.stdout.decode().strip(), source["tree"],
                             f"{name}: recorded tree does not match commit {commit}")
            blobs = tree_blobs(path, commit)
            self.assertEqual(len(blobs), source["blob_count"],
                             f"{name}: recorded blob_count differs from ls-tree at {commit}")
            for row in self.report["records"]:
                for anchor in row["repositories"][name]:
                    self.assertEqual(blobs.get(anchor["path"]), anchor["git_blob"],
                                     f"{name}:{anchor['path']}: recorded blob identity drifted")
            verified.append(name)
        if unverified:
            detail = "; ".join(unverified)
            if verified:
                self.skipTest(f"re-verified {'/'.join(verified)}; not re-verified -> {detail}")
            self.skipTest(f"recorded sibling identities were not re-verified -> {detail}")

    def test_no_absolute_checkout_path_is_recorded_in_this_module(self):
        """Regression lock for OAIF-4: sibling locations are resolved, never recorded.

        An absolute checkout path is true on one machine only, which turns the
        sibling re-verification into dead code on CI and every other clone. A module
        string literal that looks like an absolute filesystem location fails here.
        """
        tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        offenders = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if len(value) > 1 and (value.startswith(("/", "\\", "~"))
                                       or re.match(r"^[A-Za-z]:", value)):
                    offenders.append(value)
        self.assertEqual(offenders, [],
                         "absolute filesystem literals in this governance test are "
                         "unreachable on any other checkout; resolve the location instead")


    def test_sibling_override_wins_and_states_its_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            foreign = Path(tmp) / "not-a-checkout"
            foreign.mkdir()
            with mock.patch.dict(os.environ, {"OAIF_ZARC_CHECKOUT": str(foreign)}):
                path, reason = sibling_checkout("zarc-labs/ZARC")
            self.assertIsNone(path)
            self.assertIn("OAIF_ZARC_CHECKOUT", reason)
            self.assertIn("is not a Git checkout", reason)
            origin = Path(tmp) / "origin-mismatch"
            (origin / ".git").mkdir(parents=True)
            (origin / ".git" / "config").write_text(
                '[remote "origin"]\n\turl = https://github.com/example/other.git\n',
                encoding="utf-8")
            with mock.patch.dict(os.environ, {"OAIF_ZARC_CHECKOUT": str(origin)}):
                path, reason = sibling_checkout("zarc-labs/ZARC")
            self.assertIsNone(path, "a checkout of another repository must not be trusted")
            self.assertIn("which is not zarc-labs/ZARC", reason)
            relative = (ROOT.parent / "ZARC-Studio").as_posix()
            blank = {name: "" for name in SIBLING_ENV.values()}
            with mock.patch.dict(os.environ, blank, clear=False):
                path, reason = sibling_checkout("zarc-labs/ZARC-Studio")
            located = path.as_posix() if path is not None else reason
            self.assertIn(relative, located,
                          "the default sibling location must be the repo-relative sibling")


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
