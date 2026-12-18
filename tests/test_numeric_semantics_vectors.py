# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Cross-language agreement for the numeric-semantics numeric vector protocol (review only).

Runs the Python, Node ESM, C and C++ evaluators over the same numeric-semantics vector
files and asserts byte-identical outcome lines that also match every
vector's recorded per-language expected outcome. Also differentially checks
the numeric-semantics fixed-point scaling reference against the existing committed
conformance/numeric.py semantics. No normative admission and no IEEE-754
conformance claim beyond what the executed vectors prove.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTORS = sorted((ROOT / "test-vectors").glob("d03-*.json"))
NODE = shutil.which("node")
CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
CXX = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
LANGUAGES = ("python", "node", "c", "cpp")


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


class D03CrossLanguageVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vectors = []
        for path in VECTORS:
            data = json.loads(path.read_text(encoding="utf-8"))
            cls.vectors.extend(data["vectors"])
        cls.expected_lines = {
            language: [expected_line(vector, language) for vector in cls.vectors]
            for language in LANGUAGES
        }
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

    def test_vector_files_are_present_and_review_only(self):
        self.assertTrue(VECTORS, "no numeric-semantics vector files found")
        self.assertEqual(len(self.vectors), 112)
        for path in VECTORS:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "REVIEW_ONLY")
            self.assertEqual(data["contract"], "draft.oaif.d03-numeric-semantics/1")
            ids = [vector["id"] for vector in data["vectors"]]
            self.assertEqual(len(ids), len(set(ids)))

    def test_python_evaluator_verifies_expected(self):
        lines = self.run_evaluator("python")
        self.assertEqual(lines, self.expected_lines["python"])

    @unittest.skipIf(NODE is None, "node runtime not installed")
    def test_node_evaluator_verifies_expected(self):
        lines = self.run_evaluator("node")
        self.assertEqual(lines, self.expected_lines["node"])

    @unittest.skipIf(CC is None, "no C11 compiler (cc/gcc/clang) available")
    def test_c_evaluator_verifies_expected(self):
        lines = self.run_evaluator("c")
        self.assertEqual(lines, self.expected_lines["c"])

    @unittest.skipIf(CXX is None, "no C++ compiler (c++/g++/clang++) available")
    def test_cpp_evaluator_verifies_expected(self):
        lines = self.run_evaluator("cpp")
        self.assertEqual(lines, self.expected_lines["cpp"])

    def test_available_languages_agree_line_by_line(self):
        available = {"python": self.run_evaluator("python")}
        if NODE is not None:
            available["node"] = self.run_evaluator("node")
        if self.c_binary is not None:
            available["c"] = self.run_evaluator("c")
        if self.cpp_binary is not None:
            available["cpp"] = self.run_evaluator("cpp")
        reference = available["python"]
        self.assertGreaterEqual(len(available), 2,
                                "at least one additional evaluator must run")
        for language, lines in available.items():
            self.assertEqual(lines, reference,
                             "{} outcomes differ from the Python reference".format(language))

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