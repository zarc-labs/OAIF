# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""model-metadata binding runtime tests: semantic consistency of the C, Python and JS views.

Each generated/hand-written binding is exercised against expected CONTENT
derived from the committed review IDLs, not merely against compilation.
Review-only; no normative admission or ABI claim.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_python_binding():
    path = ROOT / "bindings" / "python" / "oaif_model_metadata.py"
    spec = importlib.util.spec_from_file_location("oaif_model_metadata_binding", path)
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
        cls.metadata_binding = _load_python_binding()

    def test_lookup_semantics(self):
        metadata_binding = self.metadata_binding
        self.assertEqual(metadata_binding.METADATA["generator"], "model-metadata/1")
        self.assertEqual(list(metadata_binding.MODEL_KEYS),
                         ["common-outcomes", "dependency", "floating-point",
                          "physical-quantity", "portable-types-1", "portable-types-2"])
        self.assertEqual(metadata_binding.model_format("portable-types-2"), "oaif.portable-types-review/2")
        self.assertEqual(len(metadata_binding.portable_types("portable-types-1")), 9)
        self.assertEqual(len(metadata_binding.portable_types("portable-types-2")), 17)
        self.assertEqual(metadata_binding.type_kind("portable-types-2", "matrix"), "array")
        self.assertIsNone(metadata_binding.type_kind("portable-types-1", "matrix"))
        self.assertEqual(metadata_binding.enum_members("portable-types-1", "quality"),
                         ["valid", "degraded", "unknown"])
        self.assertIsNone(metadata_binding.enum_members("portable-types-1", "flag"))
        self.assertEqual(metadata_binding.record_fields("portable-types-2", "frame"),
                         [(f["name"], f["type"], bool(f["required"]))
                          for f in next(t for t in metadata_binding.portable_types("portable-types-2")
                                        if t["id"] == "frame")["fields"]])
        self.assertEqual(len(metadata_binding.operation_ids()), 24)
        self.assertEqual(metadata_binding.operation_ids()[0], "numeric.scale")
        self.assertEqual(metadata_binding.contract_ids(),
                         ["app", "core", "telemetry", "cycle-a", "cycle-b", "leaf"])
        self.assertEqual(metadata_binding.floating_point_format("binary64"),
                         {"id": "binary64", "exponent_bits": 11,
                          "fraction_bits": 52, "bias": 1023})
        self.assertIsNone(metadata_binding.floating_point_format("binary128"))
        self.assertEqual(metadata_binding.rounding_modes(),
                         ["exact", "nearest-even", "nearest-away", "toward-zero",
                          "toward-positive", "toward-negative"])
        self.assertEqual(metadata_binding.dimension_order(),
                         ["length", "mass", "time", "electric_current", "temperature",
                          "amount", "luminous_intensity"])
        self.assertEqual(len(metadata_binding.quantities()), 19)
        self.assertEqual(len(metadata_binding.units()), 46)
        self.assertEqual(metadata_binding.unit_scale("ppm"), (1, 1000000))
        self.assertEqual(metadata_binding.unit_scale("degF"), (5, 9))
        self.assertEqual(metadata_binding.unit("km-per-h")["quantity"], "speed")
        self.assertIsNone(metadata_binding.unit_scale("furlongs"))

    def test_python_consumer_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "sdk/consumer-examples/consume_model_metadata.py")],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("model-metadata Python consumer OK", result.stdout)


@unittest.skipIf(_compiler() is None, "no C compiler available")
class D07NativeBindingTests(unittest.TestCase):
    def test_native_semantic_test_c11(self):
        compiler = _compiler()
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_native"
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            str(ROOT / "tests/native/model_metadata.c"),
                            str(ROOT / "bindings/c/model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("model-metadata native semantic consistency OK", result.stdout)

    def test_cpp11_source_level_consumption(self):
        compiler = _cxx_compiler()
        if compiler is None:
            self.skipTest("no C++ compiler available")
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_cpp"
            subprocess.run([compiler, "-std=c++11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            "-x", "c++", str(ROOT / "tests/native/model_metadata.c"),
                            "-x", "c++", str(ROOT / "bindings/c/model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("model-metadata native semantic consistency OK", result.stdout)

    def test_c_consumer_example_runs(self):
        compiler = _compiler()
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_consumer"
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            str(ROOT / "sdk/consumer-examples/model_metadata_consumer.c"),
                            str(ROOT / "bindings/c/model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("model-metadata C consumer OK", result.stdout)


@unittest.skipIf(shutil.which("node") is None, "node unavailable")
class D07JsBindingTests(unittest.TestCase):
    def test_js_consumer_example_runs(self):
        result = subprocess.run(
            ["node", str(ROOT / "sdk/consumer-examples/consume_model_metadata.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("model-metadata JavaScript consumer OK", result.stdout)


def _node(script):
    """Run an ESM snippet against the JavaScript binding; return stdout."""
    result = subprocess.run(["node", "--input-type=module", "-e", script],
                            cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    return result.stdout


# The binding modules are reached by file URL so the import resolves inside this
# checkout (or any copy of it) rather than through a package registry.
_BINDING_JS = (ROOT / "bindings" / "js" / "model_metadata.mjs").as_uri()


def _idl_unit_scales():
    """The source of truth: unit id -> (numerator, denominator) decimal strings."""
    physical = json.loads(
        (ROOT / "idl" / "draft-physical-quantity-model-v1.json").read_text(encoding="ascii"))
    return {u["id"]: (u["scale"]["numerator"], u["scale"]["denominator"])
            for u in physical["units"]}


class D07CrossBindingContractTests(unittest.TestCase):
    """OAIF-B04: one numeric contract and one error contract across C, Python and JS.

    The numeric rule under test is the documented one: unit scales are exact decimal
    integers, carried as decimal STRINGS on the wire and in C, as an ``int`` tuple in
    Python and as a ``BigInt`` tuple in JS, with no conversion through any
    floating-point type anywhere. The error rule is: a miss is ``NULL``/``None``/
    ``null`` and nothing else - no exception, no distinct cause.
    """

    @classmethod
    def setUpClass(cls):
        cls.source = _idl_unit_scales()
        cls.python_binding = _load_python_binding()

    def test_idl_covers_every_unit_and_uses_decimal_strings(self):
        self.assertEqual(len(self.source), 46)
        for unit_id, (numerator, denominator) in self.source.items():
            self.assertIsInstance(numerator, str, unit_id)
            self.assertIsInstance(denominator, str, unit_id)
            self.assertTrue(numerator.isdigit() and denominator.isdigit(), unit_id)

    def test_python_values_equal_the_idl_decimal_strings(self):
        for unit_id, expected in self.source.items():
            scale = self.python_binding.unit_scale(unit_id)
            self.assertIsNotNone(scale, unit_id)
            # Exact int arithmetic, never float: str(int) must reproduce the wire text.
            self.assertEqual([type(n).__name__ for n in scale], ["int", "int"], unit_id)
            self.assertEqual((str(scale[0]), str(scale[1])), expected, unit_id)

    @unittest.skipIf(shutil.which("node") is None, "node unavailable")
    def test_javascript_values_equal_the_idl_decimal_strings(self):
        script = (
            f"import({json.dumps(_BINDING_JS)}).then((m) => {{\n"
            "  const lines = m.units().map((u) => {\n"
            "    const scale = m.unitScale(u.id);\n"
            "    const kinds = typeof scale[0] + '/' + typeof scale[1];\n"
            "    return [u.id, scale[0].toString(), scale[1].toString(), kinds].join(' ');\n"
            "  });\n"
            "  process.stdout.write(lines.join('\\n') + '\\n');\n"
            "}).catch((error) => { process.stderr.write(String(error)); process.exit(1); });\n")
        rows = {}
        for line in _node(script).splitlines():
            unit_id, numerator, denominator, kinds = line.split(" ")
            self.assertEqual(kinds, "bigint/bigint", unit_id)
            rows[unit_id] = (numerator, denominator)
        self.assertEqual(rows, self.source)

    @unittest.skipIf(_compiler() is None, "no C compiler available")
    def test_c_values_equal_the_idl_decimal_strings(self):
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "d07_scales"
            subprocess.run([_compiler(), "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(ROOT / "bindings/c/include"),
                            str(ROOT / "tests/native/model_metadata.c"),
                            str(ROOT / "bindings/c/model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            result = subprocess.run([str(exe), "--scales"], capture_output=True,
                                    text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        rows = {}
        for line in result.stdout.splitlines():
            unit_id, numerator, denominator = line.split(" ")
            rows[unit_id] = (numerator, denominator)
        self.assertEqual(rows, self.source)

    @unittest.skipIf(shutil.which("node") is None, "node unavailable")
    def test_python_and_javascript_agree_line_by_line(self):
        script = (
            f"import({json.dumps(_BINDING_JS)}).then((m) => {{\n"
            "  const lines = m.units().map((u) => [u.id, m.unitScale(u.id)[0].toString(),"
            " m.unitScale(u.id)[1].toString()].join(' '));\n"
            "  process.stdout.write(lines.join('\\n') + '\\n');\n"
            "}).catch((error) => { process.stderr.write(String(error)); process.exit(1); });\n")
        js_rows = [tuple(line.split(" ")) for line in _node(script).splitlines()]
        # Declared IDL order on both sides, taken from each binding's own unit list.
        py_rows = [(u["id"],) + tuple(str(v) for v in
                                      self.python_binding.unit_scale(u["id"]))
                   for u in self.python_binding.units()]
        self.assertEqual(len(py_rows), 46)
        self.assertEqual(js_rows, py_rows)

    def test_python_miss_convention_is_none_and_never_raises(self):
        # Regression for the divergent half of OAIF-B04: model_format used to raise
        # KeyError while every other lookup returned None. One convention now holds.
        binding = self.python_binding
        for label, miss in (
                ("model_format", lambda: binding.model_format("no-such-model")),
                ("model_format_dunder", lambda: binding.model_format("__proto__")),
                ("portable_types", lambda: binding.portable_types("dependency")),
                ("type_kind", lambda: binding.type_kind("no-such-model", "flag")),
                ("enum_members", lambda: binding.enum_members("portable-types-1", "flag")),
                ("record_fields", lambda: binding.record_fields("portable-types-1", "quality")),
                ("floating_point_format", lambda: binding.floating_point_format("binary128")),
                ("unit", lambda: binding.unit("furlongs")),
                ("unit_scale", lambda: binding.unit_scale("furlongs"))):
            with self.subTest(miss=label):
                self.assertIsNone(miss())

    @unittest.skipIf(shutil.which("node") is None, "node unavailable")
    def test_javascript_miss_convention_is_null_and_never_throws(self):
        script = (
            f"import({json.dumps(_BINDING_JS)}).then((m) => {{\n"
            "  const misses = {\n"
            "    modelFormat: () => m.modelFormat('no-such-model'),\n"
            "    modelFormatInherited: () => m.modelFormat('constructor'),\n"
            "    portableTypes: () => m.portableTypes('dependency'),\n"
            "    typeKind: () => m.typeKind('no-such-model', 'flag'),\n"
            "    enumMembers: () => m.enumMembers('portable-types-1', 'flag'),\n"
            "    recordFields: () => m.recordFields('portable-types-1', 'quality'),\n"
            "    floatingPointFormat: () => m.floatingPointFormat('binary128'),\n"
            "    unit: () => m.unit('furlongs'),\n"
            "    unitScale: () => m.unitScale('furlongs'),\n"
            "  };\n"
            "  const out = [];\n"
            "  for (const [name, run] of Object.entries(misses)) {\n"
            "    let value;\n"
            "    try { value = run(); } catch (error) { value = 'THREW:' + error.name; }\n"
            "    out.push(name + ' ' + (value === null ? 'null' : String(value)));\n"
            "  }\n"
            "  process.stdout.write(out.join('\\n') + '\\n');\n"
            "}).catch((error) => { process.stderr.write(String(error)); process.exit(1); });\n")
        for line in _node(script).splitlines():
            name, outcome = line.split(" ", 1)
            with self.subTest(miss=name):
                self.assertEqual(outcome, "null")

    def test_documented_contracts_are_stated_where_they_are_enforced(self):
        """The contract text lives in the three binding surfaces it governs.

        Cheap drift guard: if a binding silently drops back to a different numeric or
        error convention, its own documented statement disappears and this fails.
        """
        header = (ROOT / "bindings/c/include/oaif/model_metadata/model_metadata.h"
                  ).read_text(encoding="ascii")
        for phrase in ("DECIMAL STRINGS", "static,", "process-lifetime",
                       "returns NULL when the index is >= the",
                       "absence and out-of-range are one and the same answer"):
            self.assertIn(phrase, header)
        # UTF-8, not ASCII: both runtime bindings carry a non-ASCII SPDX
        # copyright line, so an ascii read would fail on decoding rather than on
        # the wording this test is actually checking. The generated C header is
        # read as ascii on purpose - it is a generator artifact and ASCII purity
        # is part of what the generator must emit.
        python_text = (ROOT / "bindings/python/oaif_model_metadata.py").read_text(encoding="utf-8")
        self.assertIn("A lookup that misses returns ``None``", python_text)
        self.assertIn("no scale can overflow", python_text)
        js_text = (ROOT / "bindings/js/model_metadata.mjs").read_text(encoding="utf-8")
        self.assertIn("A lookup that misses returns null", js_text)
        self.assertIn("converting to Number is FORBIDDEN", js_text)


class D07CMakeSurfaceTests(unittest.TestCase):
    """OAIF-B01: the advertised CMake component must be the exported target name.

    Source-level guard so the drift is caught even on a host with no CMake: the
    package configuration template and the root project declare the same component
    names, and the retired campaign codename is advertised nowhere.

    Every check runs against the CODE text of these files, with whole-line comments
    removed. Two reasons, both measured here rather than assumed: the exports and
    the component list are properties, so prose must not be mistaken for one (an
    unstripped scan of the explanatory comments matches "EXPORT_NAME is" and
    "EXPORT_NAME list" as if they were declarations), and the codename ban exists to
    stop a retired name being RESOLVED, which a comment cannot do. A comment naming
    the retired spelling is what tells a consumer why their request is refused, so
    it is allowed and the code surface is not.
    """

    @staticmethod
    def _code(text):
        """Whole-line comments out; CMake has no other comment form."""
        return "\n".join(line for line in text.splitlines()
                         if not line.lstrip().startswith("#"))

    def test_component_names_match_exported_targets(self):
        project = self._code(
            (ROOT / "CMakeLists.txt").read_text(encoding="utf-8"))
        template = self._code(
            (ROOT / "cmake/OAIFReviewConfig.cmake.in").read_text(encoding="utf-8"))
        exported = re.findall(r"EXPORT_NAME\s+(\w+)", project)
        self.assertEqual(exported, ["numeric", "counter", "model_metadata"],
                         "unexpected CMake EXPORT_NAME surface")
        declared = re.search(r"set\(_OAIFReview_COMPONENTS\s+([^)]*)\)", template)
        self.assertIsNotNone(declared, "the config template declares no component list")
        self.assertEqual(declared.group(1).split(), exported,
                         "advertised components differ from the exported target names")
        self.assertNotIn("d07_model_metadata", template,
                         "the retired codename is still advertised as a component")

    def test_retired_codename_is_documented_not_declared(self):
        """The comments that explain the cutover are present, and name no alias.

        Without this, stripping comments above would leave the retired spelling
        unmentioned anywhere a consumer would look for it.
        """
        project = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        template = (ROOT / "cmake/OAIFReviewConfig.cmake.in").read_text(encoding="utf-8")
        for text in (project, template):
            self.assertIn("no alias is published", text)
        self.assertNotIn("d07_model_metadata", template,
                         "the retired spelling must not be declared as a component")

    def test_documentation_names_the_same_component(self):
        for name in ("sdk/packaging-model-metadata.md", "sdk/consumer-examples/README.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            # Match the request as a request: a find_package COMPONENTS list that
            # contains the exported name. An exact-substring check would be satisfied
            # by nothing a real document writes (the README lists all three components
            # on one line) and would not be satisfied by the correct alternative
            # spelling either.
            requests = re.findall(r"find_package\(OAIFReview[^\n]*COMPONENTS([^\n]*)\)", text)
            self.assertTrue(requests, f"{name} shows no find_package COMPONENTS request")
            self.assertTrue(any("model_metadata" in group for group in requests),
                            f"{name} never requests the model_metadata component: {requests}")
            self.assertIn("OAIFReview::model_metadata", text, name)
            # The defect this guards is a document telling a consumer to ASK for the
            # retired name. Explaining that asking for it is refused stays allowed, so
            # the ban is on the request form, not on the string appearing at all.
            self.assertNotIn("COMPONENTS d07", text, name)
        consumer = (ROOT / "examples/native/sdk_consumer/CMakeLists.txt"
                    ).read_text(encoding="utf-8")
        self.assertIn("REQUIRED COMPONENTS numeric counter model_metadata", consumer)


if __name__ == "__main__":
    unittest.main()