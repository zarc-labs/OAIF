# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Cross-language agreement for the numeric-semantics numeric vector protocol (review only).

Runs the Python, Node ESM, C and C++ evaluators over the same numeric-semantics vector
files and asserts byte-identical outcome lines that also match every
vector's recorded expected outcome. The executed set is the CURRENT revision of each
family, named explicitly (see CURRENT_VECTOR_FILES): all six families published a
semantic -v2 revision on 2026-12-18, so the executed set is the six -v2 files and
every byte-frozen -v1 file is retained as unexecuted history (see
PIN_BLOCKED_HISTORY for the repair debt each -v1 could not carry in its own bytes).
Every comparison is made against the ONE
authoritative expectation the vector file records, never against the output of
one of the evaluators: an evaluator cannot certify itself, so the Python
evaluator is checked against the committed value exactly like the other three,
and the committed value is folded from the four replicated keys without any one
language acting as the reference (finding OAIF-C03).
Each vector file additionally carries an ``oracle_provenance`` block naming how
its expectations were derived; the four per-language keys replicate a single
value, so agreement here is a consistency check and not independent
verification (the four evaluators were authored in one campaign). Also
differentially checks the numeric-semantics fixed-point scaling reference
against the existing committed conformance/numeric.py semantics. Where a
km_to_miles expectation is asserted, a physically anchored cross-check is
computed inside this test with ``decimal`` so the direction of the conversion is
pinned by a fact rather than by any evaluator. No normative admission and no
IEEE-754 conformance claim beyond what the executed vectors prove.
"""
import json
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, getcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The executed set is the CURRENT revision of each family, named explicitly, and
# imported from the evaluator module so this test and the runner cannot drift.
# A family that published a semantic -v2 revision executes ONLY its -v2 file:
# the -v1 file is byte-frozen immutable history (docs/codename-rename-map.md
# section 8 step 1), so a plain "test-vectors/d03-*.json" glob would evaluate the
# same operation twice against two different committed expectations. Frozen -v1
# bytes are checked by tests/test_numeric_vector_revision_freeze.py, not here.
from conformance.numeric_semantics_vectors import CURRENT_VECTOR_FILES

VECTORS = [ROOT / name for name in CURRENT_VECTOR_FILES]
# The superseded -v1 revisions, listed explicitly rather than globbed, and read
# only by the pin-debt check below. No evaluator ever sees these documents: a -v1
# file that has published a -v2 successor is byte-frozen immutable history.
# tests/test_numeric_vector_revision_freeze.py pins their bytes and proves none of
# them is reachable from VECTORS.
FROZEN_V1_HISTORY = (
    "d03-fixed-point-v1.json",
    "d03-integer-edge-v1.json",
    "d03-precision-boundary-v1.json",
    "d03-rounding-modes-v1.json",
    "d03-saturation-v1.json",
    "d03-unit-conversion-v1.json",
)
HISTORY_VECTORS = [ROOT / "test-vectors" / name for name in FROZEN_V1_HISTORY]
NODE = shutil.which("node")
CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
CXX = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
LANGUAGES = ("python", "node", "c", "cpp")
PROVENANCE_KEYS = {"schema", "derivation", "clause", "reference", "author", "date",
                   "independent_signoff", "per_case"}
DERIVATIONS = {"SPECIFICATION_CLAUSE", "AUTHORITATIVE_REFERENCE", "HAND_COMPUTED",
               "IMPLEMENTATION_CAPTURED"}
# The exact number of vectors in the EXECUTED numeric-semantics set: the six -v2
# family revisions published on 2026-12-18. The -v1 files are frozen history and
# are deliberately not counted here.
# 14 + 22 + 14 + 32 + 17 + 16 = 115.
VECTOR_COUNT = 115
# 1 km in miles, and 1 mile in km, as exact decimal facts (International Yard and
# Pound Agreement, 1959: the international mile is exactly 1609.344 m).
MILE_IN_KILOMETRES = Decimal("1.609344")
MARATHON_KILOMETRES = Decimal("42.195")

# Frozen -v1 documents whose own bytes could never carry a repair, because a
# governed register pins their digest (docs/codename-rename-map.md section 8 step 1
# and governance/codename-cutover-decision-2026-12-18.json
# preserved_immutable_vectors). This is the debt ledger for those files: each entry
# names the repair that had to land somewhere else and the -v2 successor that now
# carries it. test_pin_blocked_history_repairs_landed_in_the_successor fails if a
# successor disappears, if it stops carrying the repair, or if a frozen file starts
# carrying a repair in place (which would mean its pinned bytes moved). No executed
# document is exempt from the provenance gate because of this ledger: the frozen
# files are history, and every file an evaluator actually runs must be provenanced.
PIN_BLOCKED_HISTORY = {
    "d03-fixed-point-v1.json": {
        "blocker": "byte-frozen by governance/semantic-release-scope-review.json "
                   "(git_blob eaaa8ddbef00d4129565a0ed556fb582192c1531) and asserted "
                   "byte-identical by tests/test_semantic_release_scope.py",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
        ],
        # The -v2 publication that discharges this entry. The fixed-point values
        # are exact rational arithmetic and none of them was wrong, so the
        # successor reproduces every -v1 expectation unchanged.
        "successor": "d03-fixed-point-v2.json",
        "expectations_preserved": True,
    },
    "d03-integer-edge-v1.json": {
        "blocker": "declared immutable by governance/codename-cutover-decision-"
                   "2026-12-18.json preserved_immutable_vectors and pinned in "
                   "tests/test_numeric_vector_revision_freeze.py "
                   "(git_blob 3e459f17f8e0de03c9fd32304868e94337726d35)",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
        ],
        "successor": "d03-integer-edge-v2.json",
        "expectations_preserved": True,
    },
    "d03-precision-boundary-v1.json": {
        "blocker": "declared immutable by governance/codename-cutover-decision-"
                   "2026-12-18.json preserved_immutable_vectors and pinned in "
                   "tests/test_numeric_vector_revision_freeze.py "
                   "(git_blob 8afcc1c6d96b5b212b89bd622cb574f9ca9aed76)",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
            "the two km_to_miles expectations regenerated from the corrected divisor "
            "(d03-precision-km-one-ulp, d03-precision-km-near-2048)",
        ],
        "successor": "d03-precision-boundary-v2.json",
        "expectations_preserved": False,
    },
    "d03-rounding-modes-v1.json": {
        "blocker": "declared immutable by governance/codename-cutover-decision-"
                   "2026-12-18.json preserved_immutable_vectors and pinned in "
                   "tests/test_numeric_vector_revision_freeze.py "
                   "(git_blob 141c1ca32a9db0ebd328400f9b7acc654c3d6262)",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
        ],
        "successor": "d03-rounding-modes-v2.json",
        "expectations_preserved": True,
    },
    "d03-saturation-v1.json": {
        "blocker": "declared immutable by governance/codename-cutover-decision-"
                   "2026-12-18.json preserved_immutable_vectors and pinned in "
                   "tests/test_numeric_vector_revision_freeze.py "
                   "(git_blob 957e3235a8d7f0252360dd27afca7a7bd7ed1f72)",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
        ],
        "successor": "d03-saturation-v2.json",
        "expectations_preserved": True,
    },
    "d03-unit-conversion-v1.json": {
        "blocker": "declared immutable by governance/codename-cutover-decision-"
                   "2026-12-18.json preserved_immutable_vectors and pinned in "
                   "tests/test_numeric_vector_revision_freeze.py "
                   "(git_blob 2e31f4a9c0083aeed178ea95eaafe1100cea83f9)",
        "repairs": [
            "oracle_provenance and note (finding OAIF-C09)",
            "protocol.evaluators dead pre-cutover module paths (finding OAIF-C10)",
            "all six km_to_miles expectations regenerated from the corrected divisor "
            "plus the three physical-anchor cases",
        ],
        "successor": "d03-unit-conversion-v2.json",
        "expectations_preserved": False,
    },
}


def authoritative_expectation(vector):
    """The single expectation a vector records, plus any disagreement found.

    Finding OAIF-C03: the committed value is the oracle, so this fold must not
    start from any one language's key. It checks every declared key is present and
    pairwise equal, then returns the agreed object. Which key the value is read
    through cannot matter, and the caller fails if they ever disagree.
    """
    expected = vector["expected"]
    for language in LANGUAGES:
        if language not in expected:
            return None, "expected.{} is missing".format(language)
    keys = sorted(expected)
    reference = expected[keys[0]]
    for other in keys[1:]:
        if expected[other] != reference:
            return None, "expected.{} differs from the authoritative expectation".format(
                other)
    return reference, None


def committed_value(vector):
    """The committed expected value, read through the language-neutral fold.

    Used by the physical-anchor checks so they cite the oracle itself rather than
    the Python key (finding OAIF-C03); the four keys were already proven equal.
    """
    reference, problem = authoritative_expectation(vector)
    if problem is not None:
        raise AssertionError("{}: {}".format(vector["id"], problem))
    return reference["value"]


def expected_line(vector, language):
    expected = vector["expected"][language]
    if expected["value"] is None:
        rendered = "null"
    else:
        rendered = str(expected["value"])
    return "{} {} {}".format(vector["id"], expected["status"], rendered)


def flattened_line(vector):
    return " ".join([vector["id"], vector["op"]] + [str(arg) for arg in vector["args"]])


def outcome_lines(text):
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def bits_to_float(value):
    return struct.unpack(">d", bytes.fromhex(value))[0]


def evaluator_targets(command):
    """Repository paths a declared evaluator command points at."""
    targets = []
    for token in command.replace("(", " ").replace(")", " ").split():
        if "/" in token and "." in token:
            targets.append(Path(token))
        elif token.split(".")[0] in ("conformance", "tests", "governance"):
            targets.append(Path(*token.split(".")).with_suffix(".py"))
    return targets


class D03CrossLanguageVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = {}
        cls.vectors = []
        for path in VECTORS:
            data = json.loads(path.read_text(encoding="utf-8"))
            cls.documents[path.name] = data
            cls.vectors.extend(data["vectors"])
        # Frozen -v1 bytes are read here for the pin-debt ledger only. Nothing in
        # this set is handed to an evaluator; the executed set is cls.vectors.
        cls.history_documents = {}
        for path in HISTORY_VECTORS:
            cls.history_documents[path.name] = json.loads(
                path.read_text(encoding="utf-8"))
        cls.authoritative_lines = []
        for vector in cls.vectors:
            reference, problem = authoritative_expectation(vector)
            if problem is not None:
                raise AssertionError("{}: {}".format(vector["id"], problem))
            cls.authoritative_lines.append(
                "{} {} {}".format(vector["id"], reference["status"],
                                  "null" if reference["value"] is None
                                  else str(reference["value"])))
        directory = tempfile.mkdtemp(prefix="d03-vectors-")
        cls.addClassCleanup(shutil.rmtree, directory, True)
        cls.flattened = Path(directory) / "flattened.txt"
        cls.flattened.write_text(
            "\n".join(flattened_line(vector) for vector in cls.vectors) + "\n",
            encoding="utf-8", newline="\n")
        cls.c_binary = None
        cls.cpp_binary = None
        if CC is not None:
            cls.c_binary = Path(directory) / "d03c"
            subprocess.run([CC, "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            str(ROOT / "tests" / "native" / "numeric_semantics_vectors.c"),
                            "-o", str(cls.c_binary)],
                           check=True, timeout=120, cwd=str(ROOT))
        if CXX is not None:
            cls.cpp_binary = Path(directory) / "d03cpp"
            subprocess.run([CXX, "-std=c++11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            str(ROOT / "tests" / "native" / "numeric_semantics_vectors.cpp"),
                            "-o", str(cls.cpp_binary)],
                           check=True, timeout=120, cwd=str(ROOT))

    def run_evaluator(self, language):
        paths = [str(path) for path in VECTORS]
        if language == "python":
            result = subprocess.run(
                [sys.executable, "-m", "conformance.numeric_semantics_vectors", *paths],
                check=True, capture_output=True, text=True, timeout=120, cwd=str(ROOT))
            return outcome_lines(result.stdout)
        if language == "node":
            result = subprocess.run(
                [NODE, "conformance/check-numeric-semantics-vectors.mjs", *paths],
                check=True, capture_output=True, text=True, timeout=120, cwd=str(ROOT))
            return outcome_lines(result.stdout)
        binary = self.c_binary if language == "c" else self.cpp_binary
        result = subprocess.run(
            [str(binary), str(self.flattened)],
            check=True, capture_output=True, text=True, timeout=120, cwd=str(ROOT))
        return outcome_lines(result.stdout)

    def provenanced_files(self):
        """Every executed document: no executed file is exempt from the gate."""
        return dict(self.documents)

    def test_vector_files_are_present_and_review_only(self):
        self.assertTrue(VECTORS, "no numeric-semantics vector files found")
        self.assertEqual(len(self.vectors), VECTOR_COUNT)
        for path in VECTORS:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "REVIEW_ONLY")
            self.assertEqual(data["contract"], "draft.oaif.d03-numeric-semantics/1")
            ids = [vector["id"] for vector in data["vectors"]]
            self.assertEqual(len(ids), len(set(ids)))

    def test_every_vector_records_one_authoritative_expectation(self):
        for vector in self.vectors:
            reference, problem = authoritative_expectation(vector)
            with self.subTest(vector=vector["id"]):
                self.assertIsNone(problem)
                self.assertIn(reference["status"],
                              {"OK", "OVERFLOW", "INVALID", "SATURATED", "NOT_EXACT"})

    def test_python_evaluator_verifies_expected(self):
        lines = self.run_evaluator("python")
        self.assertEqual(lines, self.authoritative_lines)

    @unittest.skipIf(NODE is None, "node runtime not installed")
    def test_node_evaluator_verifies_expected(self):
        lines = self.run_evaluator("node")
        self.assertEqual(lines, self.authoritative_lines)

    @unittest.skipIf(CC is None, "no C11 compiler (cc/gcc/clang) available")
    def test_c_evaluator_verifies_expected(self):
        lines = self.run_evaluator("c")
        self.assertEqual(lines, self.authoritative_lines)

    @unittest.skipIf(CXX is None, "no C++ compiler (c++/g++/clang++) available")
    def test_cpp_evaluator_verifies_expected(self):
        lines = self.run_evaluator("cpp")
        self.assertEqual(lines, self.authoritative_lines)

    def test_available_languages_agree_with_the_recorded_expectation(self):
        """Each evaluator is judged by the vector set, not by another evaluator."""
        available = {"python": self.run_evaluator("python")}
        if NODE is not None:
            available["node"] = self.run_evaluator("node")
        if self.c_binary is not None:
            available["c"] = self.run_evaluator("c")
        if self.cpp_binary is not None:
            available["cpp"] = self.run_evaluator("cpp")
        self.assertGreaterEqual(len(available), 2,
                                "at least one additional evaluator must run")
        for language, lines in available.items():
            self.assertEqual(lines, self.authoritative_lines,
                             "{} outcomes differ from the committed authoritative "
                             "expectation".format(language))

    def test_available_language_outputs_are_byte_identical(self):
        """Residual cross-language equality; explicitly NOT independent evidence.

        The Python evaluator is one of the four implementations under review, so
        using it as a second lens is a consistency check only. The oracle for
        every language is the committed expectation asserted above.
        """
        outputs = {"python": self.run_evaluator("python")}
        if NODE is not None:
            outputs["node"] = self.run_evaluator("node")
        if self.c_binary is not None:
            outputs["c"] = self.run_evaluator("c")
        if self.cpp_binary is not None:
            outputs["cpp"] = self.run_evaluator("cpp")
        for language, lines in outputs.items():
            self.assertEqual(lines, outputs["python"],
                             "{} is labelled non-independent yet still differs from "
                             "the Python evaluator output".format(language))

    def test_every_vector_file_declares_oracle_provenance(self):
        """Per-language expected keys carry one value, so say where it came from."""
        for name, data in self.provenanced_files().items():
            with self.subTest(file=name):
                provenance = data["oracle_provenance"]
                self.assertEqual(set(provenance), PROVENANCE_KEYS)
                self.assertEqual(provenance["schema"], "oaif.vector-provenance/1")
                self.assertEqual(provenance["author"], "DELEGATED_AGENT")
                self.assertEqual(provenance["independent_signoff"], "NOT_RECORDED")
                self.assertIn(provenance["derivation"], DERIVATIONS)
                if provenance["derivation"] == "SPECIFICATION_CLAUSE":
                    self.assertTrue(provenance["clause"])
                if provenance["derivation"] == "AUTHORITATIVE_REFERENCE":
                    self.assertTrue(provenance["reference"].strip())
                self.assertEqual(set(provenance["per_case"]),
                                 {vector["id"] for vector in data["vectors"]})
                for case_id, row in provenance["per_case"].items():
                    self.assertEqual(set(row), {"derivation", "method"}, case_id)
                    self.assertIn(row["derivation"], DERIVATIONS, case_id)
                    self.assertTrue(row["method"].strip(), case_id)
                self.assertIn("one specification-derived expectation",
                              data["note"].lower())

    def test_declared_evaluator_paths_resolve(self):
        """A fixture must not tell a reviewer to run a module that no longer exists."""
        for name, data in self.provenanced_files().items():
            for language, command in data["protocol"]["evaluators"].items():
                for target in evaluator_targets(command):
                    with self.subTest(file=name, language=language, target=str(target)):
                        self.assertTrue((ROOT / target).is_file(),
                                        "{} declares {} evaluator {} which is not in "
                                        "the tree".format(name, language, target))

    def test_pin_blocked_history_repairs_landed_in_the_successor(self):
        """A frozen file's repair must be visible in the tree, not just promised.

        Every numeric -v1 file is byte-frozen by a governed declaration, so a
        repair can only land in a semantic -v2 successor. This gate sweeps ALL
        frozen -v1 history (not a hand-curated subset), so a file cannot be
        dropped from the ledger to hide unaddressed debt, and it demands that the
        named successor is actually executed, actually provenanced, actually
        names live evaluators, and - where the -v1 expectations were correct -
        reproduces them unchanged.
        """
        executed = {path.name for path in VECTORS}
        for name, data in sorted(self.history_documents.items()):
            with self.subTest(file=name):
                self.assertNotIn(name, executed,
                                 "{} is a byte-frozen -v1 file but is still executed; "
                                 "its pinned digest cannot move".format(name))
                self.assertNotIn("oracle_provenance", data,
                                 "{} gained a provenance block in place, which means "
                                 "its frozen bytes moved".format(name))
                record = PIN_BLOCKED_HISTORY.get(name)
                self.assertIsNotNone(
                    record,
                    "{} is frozen -v1 history with an unrecorded repair debt: add it "
                    "to PIN_BLOCKED_HISTORY with the -v2 that discharges it".format(name))
                successor_name = record["successor"]
                self.assertIn(successor_name, executed,
                              "{} is the recorded discharge for {} but is not in the "
                              "executed set".format(successor_name, name))
                successor = self.documents[successor_name]
                self.assertEqual(successor["supersedes"], "test-vectors/" + name,
                                 "{} does not name the -v1 it replaces".format(successor_name))
                self.assertIn("oracle_provenance", successor,
                              "{} was recorded to carry the provenance repair for {} "
                              "but has none".format(successor_name, name))
                for repair in record["repairs"]:
                    self.assertIsInstance(repair, str)
                    self.assertTrue(repair.strip(),
                                    "{} carries an empty repair description".format(name))
                self.assertNotIn("numeric_vectors_d03",
                                 json.dumps(successor["protocol"]["evaluators"]),
                                 "{} still names the pre-cutover dead modules".format(
                                     successor_name))
                by_id = {vector["id"]: vector for vector in successor["vectors"]}
                for vector in data["vectors"]:
                    self.assertIn(vector["id"], by_id,
                                  "{} lost {} from {}".format(
                                      successor_name, vector["id"], name))
                if record["expectations_preserved"]:
                    for vector in data["vectors"]:
                        self.assertEqual(by_id[vector["id"]]["expected"], vector["expected"],
                                         "{} claims to preserve every -v1 expectation but"
                                         " changed {}".format(
                                             successor_name, vector["id"]))
                else:
                    divergent = [vector["id"] for vector in data["vectors"]
                                 if by_id[vector["id"]]["expected"] != vector["expected"]]
                    self.assertTrue(
                        divergent,
                        "{} is recorded as NOT preserving the -v1 expectations, yet it"
                        " reproduces every one of them: either the ledger entry is stale"
                        " or the -v2 failed to repair the value".format(successor_name))
                    for vector_id in divergent:
                        self.assertTrue(
                            any("km_to_miles" in repair or "physical-anchor" in repair
                                for repair in record["repairs"]),
                            "{} changed {} without the ledger naming a value-level "
                            "repair for it".format(successor_name, vector_id))
        for name in sorted(PIN_BLOCKED_HISTORY):
            self.assertIn(name, self.history_documents,
                          "{} is in the debt ledger but is not frozen -v1 "
                          "history".format(name))

    def test_km_to_miles_shortens_every_positive_distance(self):
        """Physical anchor: one kilometre is less than one mile, so km -> mi shrinks.

        Derived from the definition of the international mile, not from any
        evaluator: this reads only the vector inputs and committed expectations.
        """
        checked = 0
        for vector in self.vectors:
            if vector["op"] != "km_to_miles" or committed_value(vector) is None:
                continue
            kilometres = float.fromhex(vector["args"][0])
            miles = bits_to_float(committed_value(vector))
            with self.subTest(vector=vector["id"]):
                if kilometres == 0.0:
                    # Dividing a zero by the finite non-zero mile factor keeps the
                    # zero and its sign; any other encoding means a different factor.
                    self.assertEqual(
                        committed_value(vector),
                        struct.pack(">d", kilometres).hex(),
                        "km_to_miles must map a signed zero to the same signed zero")
                elif kilometres > 0:
                    self.assertLess(miles, kilometres,
                                    "km_to_miles grew: {} km reported as {} mi - the "
                                    "conversion divides by 1.609344".format(
                                        kilometres, miles))
                elif kilometres < 0:
                    self.assertGreater(miles, kilometres)
                checked += 1
        self.assertGreaterEqual(checked, 9, "the km_to_miles family disappeared")

    def test_km_to_miles_matches_decimal_arithmetic(self):
        """Independent decimal cross-check of the corrected conversion direction."""
        getcontext().prec = 40
        anchors = {
            "d03-unit-km-one": Decimal(1),
            "d03-unit-km-marathon": MARATHON_KILOMETRES,
            "d03-unit-km-thousand": Decimal(1000),
            "d03-anchor-hundred-km": Decimal(100),
        }
        by_id = {vector["id"]: vector for vector in self.vectors}
        for case_id, exact in anchors.items():
            vector = by_id[case_id]
            miles = Decimal(bits_to_float(committed_value(vector)))
            with self.subTest(case=case_id):
                expected = exact / MILE_IN_KILOMETRES
                self.assertLess(abs(miles - expected), Decimal("0.0001"),
                                "{} expects {} mi, decimal says {} mi for {} km".format(
                                    case_id, miles, expected, exact))

    def test_one_mile_in_kilometres_converts_to_exactly_one_mile(self):
        """The identity anchor needs no arithmetic oracle: x / x is exactly 1."""
        by_id = {vector["id"]: vector for vector in self.vectors}
        vector = by_id["d03-anchor-one-mile-in-km"]
        self.assertEqual(float.fromhex(vector["args"][0]), 1.609344)
        self.assertEqual(bits_to_float(committed_value(vector)), 1.0)

    def test_fixed_point_scaling_agrees_with_existing_reference(self):
        from conformance import numeric
        from conformance.numeric_semantics_vectors import fixed_scale, q16_mul
        rng = random.Random(20261215)
        for _ in range(256):
            a = rng.randint(-(2**31), 2**31 - 1)
            b = rng.randint(-(2**31), 2**31 - 1)
            d = rng.randint(1, 2**31 - 1)
            self.assertEqual(numeric.scale(a, b, d), fixed_scale(a, b, d, "half_away"))
            self.assertEqual(numeric.q16(a, b), q16_mul(a, b))


if __name__ == "__main__":
    unittest.main()
