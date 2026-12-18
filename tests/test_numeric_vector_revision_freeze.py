# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Machine-checked freeze of the numeric ``-v1`` vector revisions.

``docs/codename-rename-map.md`` §3 lists each ``test-vectors/d03-*-v1.json`` as
"_no rename_ (immutable ``-v1``; publish semantic ``-v2`` revision at 1.0.0)" and
§8 step 1 says the ``-v2`` publication must leave the ``-v1`` files "byte-identical
and pinned forever". ``governance/codename-cutover-decision-2026-12-18.json``
repeats the same list under ``preserved_immutable_vectors``. Before this module
nothing in the repository enforced either sentence: the claim lived only in prose,
and a WIP commit had already rewritten five ``-v1`` files in place (the
``km_to_miles`` direction repair, three physical-anchor cases and the evaluator
name cutover) -- exactly the mutation the doctrine forbids.

What this gate proves, from file bytes alone (no build, no compiler, no suite):

1. Each frozen ``-v1`` file's committed Git blob equals a hard-coded reviewed
   baseline digest, and its working-tree bytes hash to the same digest. The pins
   are the blob ids those paths held on ``origin/pre-main`` at the merge base of
   this change (``f669bbf``; identical on the earlier ``328ab79`` for every path
   listed). They are deliberately literals rather than a live ref lookup: the
   baseline must stay checkable in a checkout with no remote ref, and a moving
   upstream tip must not be able to quietly re-approve a mutation.
2. The digest method actually detects a change. A mutated copy of a real ``-v1``
   document is asserted NOT to reproduce its pin, so point 1 cannot pass vacuously.
3. No executed vector selector loads a ``-v1`` file that has published a ``-v2``
   successor, and no selector executes two revisions of one family. The frozen
   files stay in the tree as history; they are simply never evaluated.
4. The Python, Node ESM and test-side selectors name the same files, so the
   revision chain cannot drift language by language.

Scope honesty: this gate freezes the numeric-semantics and floating-point model
families for which this change published ``-v2`` revisions. The remaining
``preserved_immutable_vectors`` entries (``d04-*``, ``d05-*``, ``d06-*``,
``d08-golden-*``) belong to other tracks and carry no pin here; pinning them is a
separate owner action, and test_governance_declarations_still_name_the_frozen_files
only asserts that the doctrine still names the files this gate does freeze.
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER_DECISION = ROOT / "governance/codename-cutover-decision-2026-12-18.json"
RENAME_MAP = "docs/codename-rename-map.md"

# path -> reviewed baseline Git blob id, read from origin/pre-main at the merge
# base of the -v2 publication. A frozen file's bytes must never move off these.
FROZEN_V1_VECTOR_BLOBS = {
    "test-vectors/d03-fixed-point-v1.json":
        "eaaa8ddbef00d4129565a0ed556fb582192c1531",
    "test-vectors/d03-integer-edge-v1.json":
        "3e459f17f8e0de03c9fd32304868e94337726d35",
    "test-vectors/d03-precision-boundary-v1.json":
        "8afcc1c6d96b5b212b89bd622cb574f9ca9aed76",
    "test-vectors/d03-rounding-modes-v1.json":
        "141c1ca32a9db0ebd328400f9b7acc654c3d6262",
    "test-vectors/d03-saturation-v1.json":
        "957e3235a8d7f0252360dd27afca7a7bd7ed1f72",
    "test-vectors/d03-unit-conversion-v1.json":
        "2e31f4a9c0083aeed178ea95eaafe1100cea83f9",
    # Not in preserved_immutable_vectors (this path carries no codename), but it is
    # the -v1 baseline of the floating-point review fixture and the digest pinned by
    # governance/2026-12-16-exact-main-review-register.json, so the -v2 publication
    # leaves it untouched for the same reason.
    "test-vectors/draft-floating-point-model-v1.json":
        "37fcdf4ac03257b860fc1517f3f6b85fb8a4d395",
}

# family -> (frozen -v1, executed -v2). All six numeric-semantics families plus the
# floating-point model now have a published -v2 successor, so no frozen -v1 file is
# executed any more.
REVISION_CHAINS = {
    "d03-fixed-point": ("test-vectors/d03-fixed-point-v1.json",
                        "test-vectors/d03-fixed-point-v2.json"),
    "d03-integer-edge": ("test-vectors/d03-integer-edge-v1.json",
                         "test-vectors/d03-integer-edge-v2.json"),
    "d03-precision-boundary": ("test-vectors/d03-precision-boundary-v1.json",
                               "test-vectors/d03-precision-boundary-v2.json"),
    "d03-rounding-modes": ("test-vectors/d03-rounding-modes-v1.json",
                           "test-vectors/d03-rounding-modes-v2.json"),
    "d03-saturation": ("test-vectors/d03-saturation-v1.json",
                       "test-vectors/d03-saturation-v2.json"),
    "d03-unit-conversion": ("test-vectors/d03-unit-conversion-v1.json",
                            "test-vectors/d03-unit-conversion-v2.json"),
    "draft-floating-point-model": ("test-vectors/draft-floating-point-model-v1.json",
                                   # The successor drops the draft- prefix on purpose:
                                   # conformance/verification_version_compat.py sweeps
                                   # test-vectors/draft-*.json against the fixture inventory
                                   # carried by the byte-frozen d08-version-compat-v1.json, so
                                   # a draft-prefixed successor could only be registered by
                                   # editing that frozen file. Registering the -v2 in the d08
                                   # inventory instead is an owner action.
                                   "test-vectors/floating-point-model-v2.json"),
}

HEX40 = re.compile(r"^[0-9a-f]{40}$")
ZERO_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def git(*args):
    completed = subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), *args],
                               capture_output=True, text=True)
    return completed.returncode, completed.stdout


def blob_of_bytes(data):
    """Git's blob object id for these bytes: sha1 of b"blob <len>\\0" + payload."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def committed_blob(path):
    code, out = git("rev-parse", "HEAD:" + path)
    return out.strip() if code == 0 else None


def worktree_blob(path):
    """What committing this working file now would store (applies Git's filters)."""
    code, out = git("hash-object", "--path", path, path)
    return out.strip() if code == 0 else None


def posix(path):
    """Repository-relative forward-slash form, so every selector compares alike."""
    resolved = Path(path)
    if resolved.is_absolute():
        resolved = resolved.relative_to(ROOT)
    return resolved.as_posix()


def numeric_test_vectors():
    """VECTORS from the cross-language suite, read without running any evaluator.

    ``tests`` is not a package, so the module is loaded from its file path; only its
    module level executes (path constants and shutil.which lookups).
    """
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    target = ROOT / "tests/test_numeric_semantics_vectors.py"
    spec = importlib.util.spec_from_file_location("_numeric_vectors_probe", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [posix(path) for path in module.VECTORS]


def declared_selectors():
    """label -> executed vector paths, for every selector that picks files itself."""
    from conformance.floating_point import CURRENT_VECTOR_FILE
    from conformance.numeric_semantics_vectors import CURRENT_VECTOR_FILES

    mjs_text = (ROOT / "conformance/check-numeric-semantics-vectors.mjs").read_text(encoding="utf-8")
    block = re.search(r"const CURRENT_VECTOR_FILES = \[(.*?)\];", mjs_text, re.S)
    node_d03 = re.findall(r"'([^']+\.json)'", block.group(1)) if block else []
    fp_text = (ROOT / "conformance/check-floating-point.mjs").read_text(encoding="utf-8")
    fp_node = [name for name in
               re.findall(r"'(?:\.\./)?(test-vectors/[^']+\.json)'", fp_text)
               if "floating-point-model" in name]
    return {
        "conformance/numeric_semantics_vectors.py": [posix(n) for n in CURRENT_VECTOR_FILES],
        "conformance/check-numeric-semantics-vectors.mjs": [posix(n) for n in node_d03],
        "tests/test_numeric_semantics_vectors.py": numeric_test_vectors(),
        "conformance/floating_point.py": [posix(CURRENT_VECTOR_FILE)],
        "conformance/check-floating-point.mjs": [posix(n) for n in fp_node],
    }


class NumericVectorRevisionFreezeTests(unittest.TestCase):
    def test_pin_table_is_well_formed(self):
        """Every pin is a blob-shaped digest of a file that exists in the tree."""
        self.assertEqual(len(FROZEN_V1_VECTOR_BLOBS), 7,
                         "the frozen set changed shape; review the baseline instead of "
                         "quietly extending this table")
        for path, digest in sorted(FROZEN_V1_VECTOR_BLOBS.items()):
            with self.subTest(path=path):
                self.assertTrue(HEX40.match(digest), path + " pin is not a 40-hex blob id")
                self.assertTrue((ROOT / path).is_file(), path + " is missing from the tree")
                self.assertIsNotNone(committed_blob(path), path + " is not tracked at HEAD")

    def test_frozen_v1_committed_blobs_match_the_reviewed_baseline(self):
        """The -v1 files are the bytes the doctrine says they must stay."""
        drifted = []
        for path, digest in sorted(FROZEN_V1_VECTOR_BLOBS.items()):
            actual = committed_blob(path)
            if actual != digest:
                drifted.append("%s: HEAD blob %s != reviewed baseline %s"
                               % (path, actual, digest))
        self.assertEqual(drifted, [],
                         "immutable -v1 vector file(s) mutated in place, which "
                         "docs/codename-rename-map.md section 8 step 1 forbids; publish a "
                         "semantic -v2 revision instead: " + "; ".join(drifted))

    def test_frozen_v1_working_bytes_match_the_reviewed_baseline(self):
        """An uncommitted edit to a frozen file is caught before it can be committed."""
        for path, digest in sorted(FROZEN_V1_VECTOR_BLOBS.items()):
            with self.subTest(path=path):
                raw = blob_of_bytes((ROOT / path).read_bytes())
                self.assertEqual(raw, digest,
                                 "working bytes hash to %s, not the reviewed baseline %s"
                                 % (raw, digest))
                self.assertEqual(worktree_blob(path), digest,
                                 "committing this working file now would store a blob that"
                                 " is not the reviewed baseline")

    def test_the_digest_method_detects_a_mutated_copy(self):
        """Positive control: the freeze assertions above are falsifiable, not vacuous.

        Without this, a broken digest helper would make every pin check pass while the
        -v1 bytes were in fact different.
        """
        self.assertEqual(blob_of_bytes(b""), ZERO_BLOB, "the blob helper itself is wrong")
        for path, digest in sorted(FROZEN_V1_VECTOR_BLOBS.items()):
            data = (ROOT / path).read_bytes()
            with self.subTest(path=path):
                self.assertEqual(blob_of_bytes(data), digest,
                                 "control failed: the unmutated file already hashes away"
                                 " from its pin, so the freeze test proves nothing")
                flipped = bytearray(data)
                flipped[-2] ^= 0x01
                self.assertNotEqual(blob_of_bytes(bytes(flipped)), digest,
                                    "a one-bit change still hashes to the pin")
                replaced = data.replace(b'"status": "REVIEW_ONLY"',
                                         b'"status": "NORMATIVE_A"', 1)
                self.assertNotEqual(replaced, data,
                                    "the mutation targeted a string that is not present")
                self.assertNotEqual(blob_of_bytes(replaced), digest,
                                    "a changed -v1 document still hashes to the pin")
                with tempfile.TemporaryDirectory() as tmp:
                    copy = Path(tmp) / Path(path).name
                    copy.write_bytes(replaced)
                    self.assertNotEqual(blob_of_bytes(copy.read_bytes()), digest)
                self.assertEqual((ROOT / path).read_bytes(), data,
                                 "the control must not touch the tracked file")

    def test_frozen_v1_files_are_absent_from_every_executed_selector(self):
        """A superseded -v1 revision is history: no runner may evaluate it again."""
        superseded = {v1 for v1, _v2 in REVISION_CHAINS.values()}
        selectors = declared_selectors()
        self.assertEqual(len(selectors), 5, "selector discovery regressed")
        for label, selected in sorted(selectors.items()):
            with self.subTest(selector=label):
                self.assertTrue(selected, label + " selects no vector file")
                for name in selected:
                    self.assertTrue((ROOT / name).is_file(),
                                    "%s selects %s which is not in the tree" % (label, name))
                overlap = sorted(superseded & set(selected))
                self.assertEqual(overlap, [],
                                 "%s still executes superseded -v1 file(s): %s"
                                 % (label, ", ".join(overlap)))

    def test_every_frozen_v1_is_superseded_or_still_executed(self):
        """No frozen revision may drop out of the reviewed set without a successor.

        A pinned -v1 file is immutable, so the only way its vectors can stay under
        review is either to keep executing it (no successor published) or to publish
        a -v2 successor that supersedes it. Silence is the failure this gate
        refuses: dropping a -v1 file from a selector without declaring a chain would
        quietly delete reviewed vectors, and declaring a chain whose -v2 is not
        executed would do the same. Both directions are checked, over every pinned
        file, so adding a frozen file cannot slip past the ledger.
        """
        selectors = declared_selectors()
        d03_selectors = ("conformance/numeric_semantics_vectors.py",
                         "conformance/check-numeric-semantics-vectors.mjs",
                         "tests/test_numeric_semantics_vectors.py")
        superseded = {v1: v2 for v1, v2 in REVISION_CHAINS.values()}
        for path in sorted(FROZEN_V1_VECTOR_BLOBS):
            with self.subTest(frozen=path):
                if path in superseded:
                    successor = superseded[path]
                    self.assertTrue((ROOT / successor).is_file(),
                                    "%s declares %s as its successor but that file is"
                                    " not in the tree" % (path, successor))
                    for label in d03_selectors + ("conformance/floating_point.py",
                                                  "conformance/check-floating-point.mjs"):
                        if successor in selectors[label]:
                            break
                    else:
                        self.fail("no executed selector loads %s, so the vectors of the"
                                  " frozen file %s have left the reviewed set"
                                  % (successor, path))
                    continue
                self.assertNotIn(path, superseded, path + " has no declared successor")
                for label in d03_selectors:
                    self.assertIn(path, selectors[label],
                                  "%s no longer executes %s and no -v2 successor is"
                                  " declared, so its vectors would vanish from the"
                                  " reviewed set" % (label, path))

    def test_no_selector_executes_two_revisions_of_one_family(self):
        """A glob backslide would evaluate one operation against two expectations."""
        for label, selected in sorted(declared_selectors().items()):
            with self.subTest(selector=label):
                stems = [Path(name).name.rsplit("-v", 1)[0] for name in selected]
                self.assertEqual(len(stems), len(set(stems)),
                                 "%s selects more than one revision of a family: %s"
                                 % (label, sorted(selected)))

    def test_d03_selectors_agree_across_languages(self):
        """The Python, Node and test-side executed sets are the same files in order."""
        selectors = declared_selectors()
        reference = selectors["conformance/numeric_semantics_vectors.py"]
        self.assertEqual(len(reference), 6,
                         "the executed numeric-semantics set is no longer six files")
        self.assertEqual(reference, sorted(reference),
                         "the executed set must stay in sorted order so the four evaluator"
                         " outputs remain byte-comparable")
        for label in ("conformance/check-numeric-semantics-vectors.mjs",
                      "tests/test_numeric_semantics_vectors.py"):
            self.assertTrue(selectors[label],
                            "%s selector could not be read; the revision chain is unpinned"
                            % label)
            self.assertEqual(selectors[label], reference,
                             "%s diverges from conformance/numeric_semantics_vectors.py"
                             % label)
        self.assertEqual(sorted(selectors["conformance/floating_point.py"]),
                         selectors["conformance/check-floating-point.mjs"],
                         "the floating-point Python and Node selectors name different files")

    def test_no_glob_discovers_the_numeric_vector_set(self):
        """The executed set is named, so a new -v1 or -v2 file cannot join by itself."""
        for relative in ("tests/test_numeric_semantics_vectors.py",
                         "conformance/numeric_semantics_vectors.py",
                         "conformance/check-numeric-semantics-vectors.mjs"):
            text = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                self.assertNotIn('glob("d03-', text,
                                 relative + " discovers d03 vectors by glob again; a glob"
                                 " would execute frozen -v1 and published -v2 together")
                self.assertNotRegex(text, r"startsWith\(\s*'d03-'\s*\)",
                                    relative + " filters d03 files by prefix again")

    def test_revision_successors_exist_and_declare_their_chain(self):
        """Each published -v2 names the -v1 it supersedes and bumps its revision."""
        for family, (v1, v2) in sorted(REVISION_CHAINS.items()):
            with self.subTest(family=family):
                self.assertIn(v1, FROZEN_V1_VECTOR_BLOBS, family + " -v1 is not pinned")
                self.assertTrue((ROOT / v1).is_file(), v1 + " frozen file disappeared")
                document = json.loads((ROOT / v2).read_text(encoding="utf-8"))
                self.assertEqual(document["supersedes"], v1,
                                 v2 + " does not name the -v1 revision it replaces")
                self.assertEqual(document["status"], "REVIEW_ONLY",
                                 v2 + " must stay review only")
                self.assertEqual(document["revision"], "2.0.0",
                                 v2 + " must declare revision 2.0.0")
                note = document["note"].lower()
                self.assertIn("one specification-derived expectation", note,
                              v2 + " note lost the honest single-oracle claim")
                if family.startswith("d03-"):
                    self.assertIn("not four independent", note,
                                  v2 + " note lost the four-keys replication disclaimer")
                else:
                    self.assertIn("not independent oracle verification", note,
                                  v2 + " note lost the independence disclaimer")
                self.assertEqual(document["oracle_provenance"]["schema"],
                                 "oaif.vector-provenance/1", v2 + " provenance schema drift")

    def test_published_v2_files_select_current_evaluators(self):
        """The live-evaluator repair landed in -v2 instead of rewriting frozen -v1 bytes."""
        current_evaluators = {
            "python": "python -m conformance.numeric_semantics_vectors",
            "node": "node conformance/check-numeric-semantics-vectors.mjs",
            "c": "tests/native/numeric_semantics_vectors.c (gcc -std=c11)",
            "cpp": "tests/native/numeric_semantics_vectors.cpp (g++ -std=c++11)",
        }
        targets = ("conformance/numeric_semantics_vectors.py",
                   "conformance/check-numeric-semantics-vectors.mjs",
                   "tests/native/numeric_semantics_vectors.c",
                   "tests/native/numeric_semantics_vectors.cpp")
        for family, (v1, v2) in sorted(REVISION_CHAINS.items()):
            if not family.startswith("d03-"):
                continue
            with self.subTest(family=family):
                frozen = json.loads((ROOT / v1).read_text(encoding="utf-8"))
                self.assertIn("numeric_vectors_d03",
                              json.dumps(frozen["protocol"]["evaluators"]),
                              v1 + " lost the pre-cutover evaluator names it records as"
                              " historical fact")
                current = json.loads((ROOT / v2).read_text(encoding="utf-8"))
                rendered = json.dumps(current["protocol"]["evaluators"])
                self.assertNotIn("numeric_vectors_d03", rendered,
                                 v2 + " still names the removed pre-cutover modules")
                self.assertNotIn("d03_numeric_vectors", rendered,
                                 v2 + " still names the removed native harnesses")
                self.assertEqual(current["protocol"]["evaluators"], current_evaluators,
                                 v2 + " no longer names the current evaluator modules")
                for fragment in targets:
                    self.assertTrue((ROOT / fragment).is_file(),
                                    "%s declares evaluator %s which is not in the tree"
                                    % (v2, fragment))

    def test_unit_conversion_v2_asserts_the_corrected_divisor(self):
        """1 km is 0.621371... mi: the direction fix is carried by the executed set."""
        import struct
        document = json.loads(
            (ROOT / "test-vectors/d03-unit-conversion-v2.json").read_text(encoding="utf-8"))
        by_id = {vector["id"]: vector for vector in document["vectors"]}
        current = by_id["d03-unit-km-one"]["expected"]["python"]["value"]
        self.assertEqual(current, "3fe3e245d6aabf84",
                         "the executed -v2 set does not assert the corrected 1 km value")
        self.assertAlmostEqual(struct.unpack(">d", bytes.fromhex(current))[0],
                               0.621371192237334, places=12)
        self.assertNotEqual(current, "3ff9bfdf7e8038a0",
                            "the superseded multiply-instead-of-divide value is back")
        # Every km_to_miles expectation in -v2 must be x / 1.609344, regenerated here
        # from the definition rather than copied from any evaluator.
        for vector in document["vectors"]:
            if vector["op"] != "km_to_miles":
                continue
            with self.subTest(case=vector["id"]):
                value = float.fromhex(vector["args"][0]) / 1.609344
                self.assertEqual(vector["expected"]["python"]["value"],
                                 struct.pack(">d", value).hex())
        frozen = json.loads(
            (ROOT / "test-vectors/d03-unit-conversion-v1.json").read_text(encoding="utf-8"))
        frozen_by_id = {vector["id"]: vector for vector in frozen["vectors"]}
        self.assertEqual(frozen_by_id["d03-unit-km-one"]["expected"]["python"]["value"],
                         "3ff9bfdf7e8038a0",
                         "the frozen -v1 history was rewritten instead of superseded")

    def test_governance_declarations_still_name_the_frozen_files(self):
        """The prose doctrine this gate enforces must not silently disappear."""
        decision = json.loads(CUTOVER_DECISION.read_text(encoding="utf-8"))
        preserved = decision["preserved_immutable_vectors"]
        self.assertTrue(preserved, "preserved_immutable_vectors went empty")
        for path in sorted(FROZEN_V1_VECTOR_BLOBS):
            if "floating-point" in path:
                continue  # no codename, so the cutover list never carried this path
            self.assertIn(path, preserved,
                          "%s left governance preserved_immutable_vectors while this gate"
                          " still freezes it; reconcile the two, do not unfreeze the file"
                          % path)
        code, map_text = git("show", "HEAD:" + RENAME_MAP)
        self.assertEqual(code, 0, RENAME_MAP + " is not readable at HEAD")
        for path in sorted(FROZEN_V1_VECTOR_BLOBS):
            if "floating-point" in path:
                continue
            self.assertIn("`%s` | _no rename_ (immutable `-v1`" % path, map_text,
                          "%s is no longer declared immutable in the rename map" % path)
        self.assertIn("byte-identical and pinned forever", map_text,
                      "the rename map lost the §8 step 1 freeze sentence this gate enforces")

    def test_scratch_probe_files_are_not_tracked(self):
        """Interactive QA probes must not ride along into the release branch."""
        _code, listing = git("ls-files")
        tracked = listing.splitlines()
        probes = sorted(name for name in tracked
                        if "/" not in name and name.startswith(".qa-"))
        self.assertEqual(probes, [],
                         "scratch probe file(s) tracked at the repository root: "
                         + ", ".join(probes))


if __name__ == "__main__":
    unittest.main()
