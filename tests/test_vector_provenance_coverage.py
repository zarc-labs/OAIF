# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Coverage gate for machine-readable author/date/oracle provenance (finding OAIF-C14).

``governance/2026-12-16-exact-main-review-register.json`` measured this defect as
"machine-readable author/date metadata exists in 7 of the vector files; 49 carry
none", and the numeric-semantics families (``test-vectors/d03-*.json``) carried no
``oracle_provenance`` block at all, so a reviewer could not tell whether a committed
expectation was derived from a specification clause or read back out of the
implementation that is supposed to be tested by it.

This module is the ratchet that keeps that from regrowing. Three separate claims,
each of which fails loudly:

1. ``test_provenance_coverage_exceeds_the_measured_defect`` -- the count of vector
   files carrying a complete provenance block must be strictly greater than the
   measured defective baseline and at or above the current floor. The floor is a
   FLOOR: raising it alongside a new provenanced family is expected, lowering it is
   the failure this gate exists to catch. It deliberately does not pin the number so
   that no future repair has to edit this file to make progress.
2. ``test_every_provenanced_file_still_is`` -- the provenanced set is named, so
   deleting or hollowing out a block in one file is reported as that file, not as an
   anonymous count dropping.
3. ``test_no_unprotected_vector_file_lacks_provenance`` -- every vector file that is
   not protected by a governed freeze (``preserved_immutable_vectors`` in
   ``governance/codename-cutover-decision-2026-12-18.json``, or a blob digest recorded
   by a governed register) must carry provenance. This is what forces a *new* vector
   file to be authored with provenance instead of adding to the residue, and it is
   also the honest statement of the residue: the files that still lack metadata are
   listed together with the specific mechanism that prevents repairing them.

The protected-residue half of OAIF-C14 cannot be closed inside a code change: those
files are byte-frozen by digest pins and by an immutability declaration, so repairing
them requires an owner action that re-pins or that publishes a semantic ``-v2``
successor per family. No assertion here claims otherwise.
"""
import glob
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
VECTOR_DIRECTORY = "test-vectors"
CUTOVER_DECISION = "governance/codename-cutover-decision-2026-12-18.json"
REGISTER_GLOBS = ("governance/**/*.json", "registry/*.json")
PROVENANCE_SCHEMA = "oaif.vector-provenance/1"
REQUIRED_FIELDS = ("schema", "derivation", "clause", "reference", "author", "date",
                   "independent_signoff")
# A provenance block maps its expectations onto the cases the document carries. The
# d08 golden files key that map by vector id (``per_case``, the shape enforced by
# conformance/verification_golden_runner.py) and the version-compatibility file keys
# it by family (``per_family``). Either is complete; a block with neither is not.
CASE_MAP_FIELDS = ("per_case", "per_family")

# OAIF-C14 as measured on the reviewed tree: 7 files carried author/date metadata.
# This is a defect figure, never a target: coverage must stay strictly above it.
MEASURED_DEFECT_BASELINE = 7
# Coverage achieved by the 2026-12-18 remediation: the five pre-existing d08 golden
# files plus the six numeric-semantics -v2 families and the floating-point -v2
# fixture published by this track. Raise with each new provenanced family.
PROVENANCE_FLOOR = 12
DATE_RULE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
UNRECORDED = ("NOT_RECORDED", "NOT RUN", "NOT ASSESSED")


def documents():
    """Every test-vectors JSON document, keyed by repository-relative POSIX path."""
    loaded = {}
    for path in sorted((ROOT / VECTOR_DIRECTORY).glob("*.json")):
        loaded[VECTOR_DIRECTORY + "/" + path.name] = json.loads(
            path.read_text(encoding="utf-8"))
    return loaded


def complete_provenance(document):
    """Is this document's author/date/oracle provenance structurally complete?"""
    block = document.get("oracle_provenance")
    if not isinstance(block, dict):
        return False
    if any(field not in block for field in REQUIRED_FIELDS):
        return False
    if block["schema"] != PROVENANCE_SCHEMA:
        return False
    if not isinstance(block["author"], str) or not block["author"].strip():
        return False
    if not isinstance(block["date"], str) or not DATE_RULE.match(block["date"]):
        return False
    signoff = block["independent_signoff"]
    if not (signoff in UNRECORDED or (isinstance(signoff, str) and signoff.strip())):
        return False
    if not isinstance(block["clause"], list) or not block["clause"]:
        return False
    per_case = None
    for field in CASE_MAP_FIELDS:
        if isinstance(block.get(field), dict):
            per_case = block[field]
            break
    if not per_case:
        return False
    vectors = document.get("vectors")
    if isinstance(vectors, list) and vectors:
        ids = {vector["id"] for vector in vectors if isinstance(vector, dict)
               and "id" in vector}
        if ids and ids != set(per_case):
            return False
    for row in per_case.values():
        if not isinstance(row, dict) or not str(row.get("method", "")).strip():
            return False
    return True


def indexed_blobs():
    raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z", "-s",
                                   "--", VECTOR_DIRECTORY])
    blobs = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        blobs[path.decode("utf-8", "surrogateescape").replace("\\", "/")] = \
            metadata.split()[1].decode("ascii")
    return blobs


def register_text():
    parts = []
    for pattern in REGISTER_GLOBS:
        for name in sorted(glob.glob(str(ROOT / pattern), recursive=True)):
            with open(name, encoding="utf-8", errors="replace") as handle:
                parts.append(handle.read())
    return "".join(parts)


def immutable_declaration():
    document = json.loads((ROOT / CUTOVER_DECISION).read_text(encoding="utf-8"))
    return set(document["preserved_immutable_vectors"])


def protection_of(name, blobs, text, immutable):
    """Why this vector file's bytes cannot be repaired by a normal change, if so."""
    reasons = []
    if name in immutable:
        reasons.append("declared immutable in " + CUTOVER_DECISION +
                       " preserved_immutable_vectors")
    blob = blobs.get(name)
    if blob and blob in text:
        reasons.append("git blob " + blob + " is digest-pinned by a governed register")
    return reasons


class VectorProvenanceCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = documents()
        cls.blobs = indexed_blobs()
        cls.register_text = register_text()
        cls.immutable = immutable_declaration()
        cls.provenanced = sorted(name for name, data in cls.documents.items()
                                 if complete_provenance(data))
        cls.unprovenanced = sorted(set(cls.documents) - set(cls.provenanced))
        cls.protected = {name: protection_of(name, cls.blobs, cls.register_text,
                                             cls.immutable)
                         for name in cls.unprovenanced}

    def test_vector_sweep_is_aware_of_the_tree(self):
        self.assertGreaterEqual(len(self.documents), 40,
                                "the provenance sweep sees too few vector files; a glob "
                                "or path bug would silence this gate")
        self.assertEqual(self.blobs, dict(sorted(self.blobs.items())))
        self.assertTrue(self.register_text, "no governed register text was readable")
        self.assertTrue(self.immutable, "the cutover immutability declaration is empty")

    def test_provenance_coverage_exceeds_the_measured_defect(self):
        self.assertGreater(MEASURED_DEFECT_BASELINE, 0)
        self.assertGreater(len(self.provenanced), MEASURED_DEFECT_BASELINE,
                           "author/date/oracle provenance coverage fell back to the "
                           "OAIF-C14 defective baseline of {} files".format(
                               MEASURED_DEFECT_BASELINE))
        self.assertGreaterEqual(len(self.provenanced), PROVENANCE_FLOOR,
                                "provenance coverage regressed below the floor of {} "
                                "files; the floor is raised by new provenanced families"
                                " and must never be lowered to accommodate a regression"
                                .format(PROVENANCE_FLOOR))
        self.assertGreater(PROVENANCE_FLOOR, MEASURED_DEFECT_BASELINE,
                           "the floor was lowered onto the defect it is supposed to "
                           "clear")

    def test_every_provenanced_file_still_is(self):
        """Name the covered files so a single regression is attributable."""
        for name in self.provenanced:
            with self.subTest(file=name):
                self.assertTrue(complete_provenance(self.documents[name]),
                                name + " lost a complete provenance block")
                block = self.documents[name]["oracle_provenance"]
                self.assertEqual(block["schema"], PROVENANCE_SCHEMA)
                self.assertTrue(block["author"].strip())
                self.assertTrue(DATE_RULE.match(block["date"]),
                                name + " provenance date is not YYYY-MM-DD")

    def test_no_unprotected_vector_file_lacks_provenance(self):
        """Any file nothing freezes must carry provenance.

        A brand new vector file added without author/date/oracle metadata lands in
        the unprotected set and fails here, so the residue cannot grow.
        """
        unprotected = sorted(name for name in self.unprovenanced
                             if not self.protected[name])
        self.assertEqual(unprotected, [],
                         "{} vector file(s) carry no provenance and nothing freezes "
                         "their bytes: ".format(len(unprotected)) + ", ".join(unprotected))

    def test_remaining_residue_states_its_freeze_mechanism(self):
        """The residue is only acceptable while a specific governed fact blocks it."""
        for name in self.unprovenanced:
            with self.subTest(file=name):
                reasons = self.protected[name]
                self.assertTrue(reasons,
                                name + " has no provenance and no freeze mechanism")
                for reason in reasons:
                    self.assertTrue(reason.strip(), name + " carries an empty reason")
                self.assertIn("test-vectors/", name)

    def test_executed_numeric_and_floating_point_sets_are_fully_provenanced(self):
        """Every file an evaluator actually runs must say where its oracle came from."""
        from conformance.numeric_semantics_vectors import CURRENT_VECTOR_FILES
        from conformance.floating_point import CURRENT_VECTOR_FILE
        executed = list(CURRENT_VECTOR_FILES) + [CURRENT_VECTOR_FILE]
        self.assertEqual(len(executed), 7)
        for name in executed:
            with self.subTest(file=name):
                self.assertIn(name, self.documents, name + " is executed but not swept")
                self.assertIn(name, self.provenanced,
                              "the executed vector file {} carries no oracle provenance".format(
                                  name))

    def test_no_provenance_block_claims_independent_signoff(self):
        """Review-only ceiling: provenance records derivation, never an approval.

        ``GOVERNANCE.md`` keeps reviewer/approver/sign-off state unrecorded for this
        candidate, and ``governance/release_readiness.py`` refuses while the eight
        admission decisions stay NOT RECORDED. A provenance block that quietly
        recorded a sign-off would launder review evidence into approval.
        """
        checked = 0
        for name in self.provenanced:
            block = self.documents[name]["oracle_provenance"]
            with self.subTest(file=name):
                self.assertEqual(block["independent_signoff"], "NOT_RECORDED",
                                 name + " records an independent sign-off")
                self.assertNotIn("normative_admission", block)
                checked += 1
        self.assertEqual(checked, len(self.provenanced))


if __name__ == "__main__":
    unittest.main()
