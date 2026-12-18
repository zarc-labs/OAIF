# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""D07 binding runtime tests: semantic consistency of the C, Python and JS views.

Each generated/hand-written binding is exercised against expected CONTENT
derived from the committed review IDLs, not merely against compilation.
Review-only; no normative admission or ABI claim.
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_python_binding():
    path = ROOT / "bindings" / "python" / "oaif_d07.py"
    spec = importlib.util.spec_from_file_location("oaif_d07_binding", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _compiler():
    for name in ("cc", "gcc", "clang"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def _cxx_compiler():
    for name in ("c++", "g++", "clang++"):
        if shutil.which(name):
            return shutil.which(name)
    return None


class D07PythonBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d07 = _load_python_binding()

    def test_lookup_semantics(self):
        d07 = self.d07
        self.assertEqual(d07.METADATA["generator"], "model-metadata/1")
        self.assertEqual(list(d07.MODEL_KEYS),
                         ["common-outcomes", "dependency", "floating-point",
                          "physical-quantity", "portable-types-1", "portable-types-2"])
        self.assertEqual(d07.model_format("portable-types-2"), "oaif.portable-types-review/2")
        self.assertEqual(len(d07.portable_types("portable-types-1")), 9)
        self.assertEqual(len(d07.portable_types("portable-types-2")), 17)
        self.assertEqual(d07.type_kind("portable-types-2", "matrix"), "array")
        self.assertIsNone(d07.type_kind("portable-types-1", "matrix"))
        self.assertEqual(d07.enum_members("portable-types-1", "quality"),
                         ["valid", "degraded", "unknown"])
        self.assertIsNone(d07.enum_members("portable-types-1", "flag"))
        self.assertEqual(d07.record_fields("portable-types-2", "frame"),
                         [(f["name"], f["type"], bool(f["required"]))
                          for f in next(t for t in d07.portable_types("portable-types-2")
                                        if t["id"] == "frame")["fields"]])
        self.assertEqual(len(d07.operation_ids()), 24)
        self.assertEqual(d07.operation_ids()[0], "numeric.scale")
        self.assertEqual(d07.contract_ids(),
                         ["app", "core", "telemetry", "cycle-a", "cycle-b", "leaf"])
        self.assertEqual(d07.floating_point_format("binary64"),
                         {"id": "binary64", "exponent_bits": 11,
                          "fraction_bits": 52, "bias": 1023})
        self.assertIsNone(d07.floating_point_format("binary128"))
        self.assertEqual(d07.rounding_modes(),
                         ["exact", "nearest-even", "nearest-away", "toward-zero",
                          "toward-positive", "toward-negative"])
        self.assertEqual(d07.dimension_order(),
                         ["length", "mass", "time", "electric_current", "temperature",
                          "amount", "luminous_intensity"])
        self.assertEqual(len(d07.quantities()), 19)
        self.assertEqual(len(d07.units()), 46)
        self.assertEqual(d07.unit_scale("ppm"), (1, 1000000))
        self.assertEqual(d07.unit_scale("degF"), (5, 9))
        self.assertEqual(d07.unit("km-per-h")["quantity"], "speed")
        self.assertIsNone(d07.unit_scale("furlongs"))

    def test_python_consumer_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "sdk/consumer-examples/consume_model_metadata.py")],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("D07 Python consumer OK", result.stdout)


@unittest.skipIf(_compiler() is None, "no C compiler available")
class D07NativeBindingTests(unittest.TestCase):
    def test_native_semantic_test_c11(self):
        compiler = _compiler()
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_native"
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            str(ROOT / "tests/native/d07_model_metadata.c"),
                            str(ROOT / "bindings/c/d07_model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("D07 native semantic consistency OK", result.stdout)

    def test_cpp11_source_level_consumption(self):
        compiler = _cxx_compiler()
        if compiler is None:
            self.skipTest("no C++ compiler available")
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_cpp"
            subprocess.run([compiler, "-std=c++11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            "-x", "c++", str(ROOT / "tests/native/d07_model_metadata.c"),
                            "-x", "c++", str(ROOT / "bindings/c/d07_model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("D07 native semantic consistency OK", result.stdout)

    def test_c_consumer_example_runs(self):
        compiler = _compiler()
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_consumer"
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            str(ROOT / "sdk/consumer-examples/model_metadata_consumer.c"),
                            str(ROOT / "bindings/c/d07_model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("D07 C consumer OK", result.stdout)


@unittest.skipIf(shutil.which("node") is None, "node unavailable")
class D07JsBindingTests(unittest.TestCase):
    def test_js_consumer_example_runs(self):
        result = subprocess.run(
            ["node", str(ROOT / "sdk/consumer-examples/consume_model_metadata.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("D07 JavaScript consumer OK", result.stdout)


if __name__ == "__main__":
    unittest.main()