# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Semantic checks for ``governance/local-tree-disposition.json``.

``tests/test_local_tree_disposition.py`` is the structural half of the ledger gate:
enum validity, four non-empty prose fields and set membership against ``git ls-files``.
That cannot fail CI on a row that is *present but wrong*, because each row makes claims
the structure never compares with the tree: that a path is controlled evidence, that a
path is generated, that the ledger's own baseline commit held a given file count, and
that the digest pins recorded by the controlled-evidence registers describe this tree.

This module evaluates those claims against the repository:

* the ledger's declared ``baseline_commit``/``baseline_tracked_file_count`` are
  recomputed from Git;
* a ``CONTROLLED EVIDENCE`` row describes a review record, never an executable or build
  input, and never claims ``normative_admission`` for itself;
* a ``CONTROLLED EVIDENCE`` row is digest-pinned by some governed register;
* every digest pin a governed register records for a classified path resolves to a Git
  blob that the pinned path actually held, so a fabricated or wrong-path digest fails;
* a ``GENERATED`` row has a producer present in the tree.

Two drift directions are *reported rather than silently relabelled*, because changing a
disposition is an owner decision requiring re-review (``GOVERNANCE.md``). They are frozen
here as enumerated, reasoned debt with a no-growth ratchet, so introducing a new
contradiction fails CI while repairing one only tightens the register:

* ``REVIEWED_UNPINNED_CONTROLLED_EVIDENCE``: eight ``CONTROLLED EVIDENCE`` rows no
  register pins with a digest, so their label cannot be resolved against the tree.
* ``REVIEWED_PIN_LABEL_DRIFT_CEILING``: paths a governed register pins while the ledger
  classifies them ``RETAIN``/``COMPLETE``/``GENERATED`` instead of ``CONTROLLED EVIDENCE``.

No sibling repository checkout is required or hardcoded: every claim is resolved against
this clone. Standard library only, and the only thing executed is ``git``.
"""
import json
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "governance/local-tree-disposition.json"
HEX40 = re.compile(r"^[a-f0-9]{40}$")
ZERO40 = "0" * 40
# Suffixes whose tracked file is executable or build input rather than a review record.
CODE_SUFFIXES = {".py", ".mjs", ".js", ".ts", ".c", ".h", ".cpp", ".hpp", ".idl",
                 ".yml", ".yaml", ".sh", ".ps1", ".bat", ".cmake"}
# Files that can plausibly *produce* a generated artifact by naming it.
PRODUCER_SUFFIXES = {".py", ".mjs", ".js", ".sh", ".cmake", ".txt", ".yml", ".yaml"}
REGISTER_ROOTS = ("governance", "registry", "requirements", "docs", "sdk", "candidates",
                  "metamodel", "schemas", "api", "idl", "examples", "test-vectors")
POSITIONAL_PIN_KEYS = ("files", "entries")

# CONTROLLED EVIDENCE rows with no digest pin anywhere in the governed registers.
# One reason per path; an entry is deleted once the row is pinned or re-labelled.
REVIEWED_UNPINNED_CONTROLLED_EVIDENCE = {
    "governance/2026-12-16-exact-main-review-register.json":
        "dated historical supplement pinning 372 other paths at source_commit 73d355b2;"
        " the file itself is not pinned and has no in-tree reader (GOVERNANCE.md ledger"
        " authority, not an acceptance gate)",
    "governance/2026-12-16-numeric-source-review.json":
        "dated historical numeric boundary review; records anchors for other paths and"
        " is not itself digest-pinned",
    "governance/2026-12-16-runner-trace-anchor-review.json":
        "dated historical runner and trace anchor review; records anchor drift for other"
        " paths and is not itself digest-pinned",
    "governance/admission-decision-review-2026-12-17.json":
        "dated admission-gate assessment named only by CHANGELOG.md; no register pins it",
    "governance/branch-protection-enforcement.json":
        "administration record holding the pre-enforcement observation, the applied payload"
        " with its independent readback, and one recorded owner-gated deviation; no register"
        " pins it",
    "governance/consumption-pin-manifest.json":
        "the pin manifest itself: its digests are resolved against the tree by"
        " tests/test_consumption_pin_manifest.py rather than pinned elsewhere",
    "governance/interface-census-scope-review-2026-12-16.md":
        "dated prose scope review; JSON registers in scope here do not pin Markdown",
    "governance/record-type-caller-evidence-2026-12-17.json":
        "census artifact guarded structurally by tests/test_record_type_caller_evidence.py;"
        " it pins sibling blobs and is not itself pinned by an OAIF register",
}

# Paths a governed register pins while the ledger classifies them with a non-evidence
# disposition. Measured 2026-12-17 over 4,003 register claims. A ceiling, not a target:
# raising it is an owner decision, lowering it is expected as rows are reviewed.
#
# Raised 308 -> 311 on 2026-12-18 for the three rows below, which
# governance/specification-corrigenda.json pins under a `git_blob` key. Re-measured on
# this tree: 4,214 claims collected, 2,353 on classified paths, 381 distinct pinned
# paths, 311 of them non-evidence-labelled (RETAIN 296, GENERATED 9, COMPLETE 6).
# Each of the three is an executable successor surface whose disposition the ledger
# records as COMPLETE, i.e. code complete as authored and consumed by the named
# per-language checkers, so relabelling it CONTROLLED EVIDENCE would assert that it is a
# review record. The register pins their blobs to bind the corrected expectation to an
# identity at authoring time, not to convert the artifact into evidence:
#   conformance/check-numeric-semantics-vectors.mjs  (Node evaluator of the -v2 families)
#   conformance/numeric_semantics_vectors.py         (Python evaluator of the same)
#   test-vectors/d03-unit-conversion-v2.json         (the corrected unit-conversion family)
# The next increase without an owner-recorded reason of this kind must fail this gate.
REVIEWED_PIN_LABEL_DRIFT_CEILING = 311


def git_output(*arguments):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), *arguments],
                          check=False, capture_output=True)


def object_exists(expression):
    return git_output("cat-file", "-e", expression).returncode == 0


def tracked_index():
    """POSIX tracked path -> (stage blob id, mode) from the Git index."""
    raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-s", "-z"])
    entries = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        fields = metadata.split()
        entries[path.decode("utf-8", "surrogateescape").replace("\\", "/")] = (
            fields[1].decode("ascii"), fields[0].decode("ascii"))
    return entries


def register_documents(tracked):
    """Parsed JSON registers under the governed directories, keyed by POSIX path."""
    documents = {}
    for path in sorted(tracked):
        if not path.endswith(".json") or path.split("/", 1)[0] not in REGISTER_ROOTS:
            continue
        try:
            documents[path] = json.loads((ROOT / path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return documents


def blob_pin_claims(documents):
    """Every (register, path, field, digest) blob claim a governed register records.

    Collected from mapping rows pairing a ``path`` field with a 40-hex value under a
    ``*blob*`` field name, and from the positional ``[path, blob, ...]`` rows the dated
    review registers publish (their ``file_columns`` declare the layout).
    """
    claims = []

    def walk(node, source):
        if isinstance(node, dict):
            path = node.get("path")
            if isinstance(path, str):
                normalized = path.replace("\\", "/")
                for field, value in node.items():
                    if ("blob" in field.lower() and isinstance(value, str)
                            and HEX40.match(value)):
                        claims.append((source, normalized, field, value))
            for value in node.values():
                walk(value, source)
        elif isinstance(node, list):
            for value in node:
                walk(value, source)

    for source, document in documents.items():
        walk(document, source)
        if not isinstance(document, dict):
            continue
        for key in POSITIONAL_PIN_KEYS:
            for row in document.get(key) or []:
                if (isinstance(row, list) and len(row) >= 2 and isinstance(row[0], str)
                        and isinstance(row[1], str) and HEX40.match(row[1])):
                    claims.append((source, row[0].replace("\\", "/"), key, row[1]))
    return claims


def blob_history(path):
    """Blob identities the given path held on commits reachable from HEAD.

    ``core.abbrev=40`` is required: the raw diff output abbreviates object ids by
    default, which would silently empty the set and make the pin gate vacuous.
    """
    listing = subprocess.check_output(
        ["git", "--no-replace-objects", "-c", "core.abbrev=40", "-C", str(ROOT),
         "log", "--pretty=", "--raw", "--", path], text=True).splitlines()
    identities = set()
    for line in listing:
        if not line.startswith(":"):
            continue
        fields = line.split("\t", 1)[0].split()
        for token in fields[2:]:
            if HEX40.match(token) and token != ZERO40:
                identities.add(token)
    return identities


class LocalTreeDispositionSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
        cls.entries = {entry["path"]: entry for entry in cls.ledger["entries"]}
        cls.index = tracked_index()
        cls.documents = register_documents(cls.index)
        cls.claims = [claim for claim in blob_pin_claims(cls.documents)
                      if claim[1] in cls.entries]
        cls.history = {}

    def history_of(self, path):
        if path not in self.history:
            self.history[path] = blob_history(path)
        return self.history[path]

    def test_baseline_claim_matches_the_recorded_tree(self):
        """The header asserts a baseline commit and a tracked-file count for that commit."""
        baseline = self.ledger["baseline_commit"]
        self.assertTrue(HEX40.match(baseline), "baseline_commit is not a commit identity")
        if not object_exists(baseline + "^{commit}"):
            self.skipTest(f"baseline commit {baseline[:7]} is absent from this clone;"
                          " re-verify on a full (non-shallow) checkout")
        listed = subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(ROOT), "ls-tree", "-r", "--name-only",
             baseline], text=True)
        count = len([line for line in listed.splitlines() if line.strip()])
        self.assertEqual(count, self.ledger["baseline_tracked_file_count"],
                         "ledger baseline_tracked_file_count contradicts the tree at"
                         f" baseline_commit {baseline[:7]} ({count} files observed)")

    def test_rows_describe_tracked_files_not_directories_or_gitlinks(self):
        """A disposition row claims one tracked file; a gitlink or directory contradicts it."""
        contradictory = []
        for path, entry in sorted(self.entries.items()):
            record = self.index.get(path)
            if record is None:
                continue  # reported by the structural gate as a stale disposition
            blob, mode = record
            if mode == "160000" or (ROOT / path).is_dir():
                contradictory.append(f"{path} (mode {mode})")
            elif entry["disposition"] == "CONTROLLED EVIDENCE" and not (ROOT / path).is_file():
                contradictory.append(f"{path} (CONTROLLED EVIDENCE without a readable file)")
            elif blob == ZERO40:
                contradictory.append(f"{path} (unmerged index entry)")
        self.assertEqual(contradictory, [],
                         "disposition rows that do not describe a tracked file: "
                         + ", ".join(contradictory))

    def test_controlled_evidence_rows_describe_records_not_code(self):
        """``CONTROLLED EVIDENCE`` means a review record; code is not evidence."""
        mislabelled = sorted(path for path, entry in self.entries.items()
                             if entry["disposition"] == "CONTROLLED EVIDENCE"
                             and os.path.splitext(path)[1].lower() in CODE_SUFFIXES)
        self.assertEqual(mislabelled, [],
                         f"{len(mislabelled)} executable or build-input path(s) are labelled"
                         " CONTROLLED EVIDENCE, which is a disposition claim an owner must"
                         " review: " + ", ".join(mislabelled))

    def test_controlled_evidence_rows_do_not_claim_normative_admission(self):
        """The ledger is non-normative, so its evidence records may not claim admission."""
        claiming = []
        for path, entry in sorted(self.entries.items()):
            if entry["disposition"] != "CONTROLLED EVIDENCE" or not path.endswith(".json"):
                continue
            document = self.documents.get(path)
            if document is None:
                continue
            stack = [document]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if node.get("normative_admission") is True:
                        claiming.append(path)
                        break
                    stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)
        self.assertEqual(claiming, [],
                         "CONTROLLED EVIDENCE records asserting normative_admission true"
                         " contradict the ledger's own declaration: "
                         + ", ".join(sorted(set(claiming))))

    def test_controlled_evidence_rows_are_digest_pinned_or_reviewed_debt(self):
        """A ``CONTROLLED EVIDENCE`` row must be resolvable as pinned evidence.

        Resolvable means a governed register pins the row's path with a blob digest that
        this repository can reproduce. The reviewed rows below are not pinned; each entry
        carries its reason and the register may only shrink.
        """
        controlled = {path for path, entry in self.entries.items()
                      if entry["disposition"] == "CONTROLLED EVIDENCE"}
        unpinned = controlled - {path for _, path, _, _ in self.claims}
        new = sorted(unpinned - set(REVIEWED_UNPINNED_CONTROLLED_EVIDENCE))
        self.assertEqual(new, [],
                         f"{len(new)} CONTROLLED EVIDENCE row(s) carry no resolvable digest"
                         " pin and are not reviewed debt: " + ", ".join(new)
                         + "; pin the artifact in a governed register or record an owner"
                           " disposition decision before relabelling")
        repaired = sorted(set(REVIEWED_UNPINNED_CONTROLLED_EVIDENCE) - unpinned)
        self.assertEqual(repaired, [],
                         "REVIEWED_UNPINNED_CONTROLLED_EVIDENCE still lists rows that are"
                         " now pinned or no longer CONTROLLED EVIDENCE; delete the entries"
                         " to keep the debt register truthful: " + ", ".join(repaired))
        for path, reason in REVIEWED_UNPINNED_CONTROLLED_EVIDENCE.items():
            self.assertTrue(reason.strip(), f"reviewed debt without a reason: {path}")

    def test_register_pins_of_unlabelled_paths_do_not_grow(self):
        """A path pinned as evidence by a register should be labelled evidence."""
        drift = {path for _, path, _, _ in self.claims
                 if self.entries[path]["disposition"] != "CONTROLLED EVIDENCE"}
        self.assertLessEqual(
            len(drift), REVIEWED_PIN_LABEL_DRIFT_CEILING,
            f"registers now pin {len(drift)} paths the ledger does not classify as"
            f" CONTROLLED EVIDENCE (reviewed ceiling"
            f" {REVIEWED_PIN_LABEL_DRIFT_CEILING}); examples: "
            + ", ".join(sorted(drift)[:10]))

    def test_recorded_blob_pins_resolve_against_the_repository(self):
        """A recorded digest must be a blob the pinned path actually held."""
        unresolved = []
        for source, path, field, digest in sorted(set(self.claims)):
            if digest == self.index.get(path, (None,))[0]:
                continue
            if digest in self.history_of(path):
                continue
            reason = ("no such Git object" if not object_exists(digest)
                      else "digest was never held by this path")
            unresolved.append((source, path, field, digest, reason))
        self.assertEqual(unresolved, [],
                         f"{len(unresolved)} false digest claim(s) in controlled evidence:"
                         + "; ".join(f" {s}:{p}[{f}]={d[:8]} {why}"
                                     for s, p, f, d, why in unresolved[:8]))

    def test_generated_rows_have_a_producer_in_the_tree(self):
        """A ``GENERATED`` row claims the file is produced; a producer must reference it."""
        generated = sorted(path for path, entry in self.entries.items()
                           if entry["disposition"] == "GENERATED")
        producers = {}
        for path in self.index:
            if path in generated or os.path.splitext(path)[1].lower() not in PRODUCER_SUFFIXES:
                continue
            try:
                producers[path] = (ROOT / path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
        unproduced = []
        for path in generated:
            name = os.path.basename(path)
            if not any(candidate != path and (path in text or name in text)
                       for candidate, text in producers.items()):
                unproduced.append(path)
        self.assertEqual(unproduced, [],
                         "GENERATED rows naming no producer anywhere in the tree: "
                         + ", ".join(unproduced))


if __name__ == "__main__":
    unittest.main()
