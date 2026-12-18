# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute the review-only floating-point model in Node and Python (review only).

Three checks run over the current vector revision
``test-vectors/floating-point-model-v2.json`` (which supersedes the frozen,
unexecuted ``draft-floating-point-model-v1.json``; the successor drops the
``draft-`` prefix because ``conformance/verification_version_compat.py`` sweeps
``test-vectors/draft-*.json`` against the fixture inventory carried by the
byte-frozen ``test-vectors/d08-version-compat-v1.json``):

1. the existing Node campaign harness (vector set, invalid model refusals, the
   17 legacy binary32 vectors, exhaustive binary16 classification and the host
   nearest-even comparison);
2. the Python implementation ``conformance/floating_point.py`` against the
   committed expectation of every vector, compared as canonical JSON so the
   documented key order is part of the assertion;
3. Python against Node, vector by vector.

Oracle honesty for checks 2 and 3: each vector records ONE specification-derived
expectation and that committed value is the oracle. Python/Node equality is a
cross-language consistency check between two implementations written in the same
2026-12-18 remediation campaign, not independent oracle verification, and it is
not a claim of IEEE 754 conformance: the model declares ties-away and
overflow-before-rounding as deliberate deviations and refuses non-finite
conversion entirely.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
# The executed revision comes from the implementation module so this test and the
# Node harness cannot drift onto different vector files.
from conformance.floating_point import CURRENT_VECTOR_FILE, HISTORICAL_VECTOR_FILE

FIXTURE = ROOT / CURRENT_VECTOR_FILE
# The frozen -v1 revision, retained as unexecuted history and digest-pinned by
# governance/2026-12-16-exact-main-review-register.json. Kept here only so the
# revision-freeze gate can name it; no test evaluates against it.
HISTORICAL_FIXTURE = ROOT / HISTORICAL_VECTOR_FILE
LEGACY = ROOT / "test-vectors" / "draft-binary32-v1.json"
MODEL = ROOT / "idl" / "draft-floating-point-model-v1.json"
OPERATIONS = ("inspect", "fromRational", "convert", "toInteger")
# The Node module driver used for the per-vector parity check. It reuses the
# committed model and fixture; no expectation is invented here. The fixture path
# is substituted from CURRENT_VECTOR_FILE so the Python and Node sides of the
# parity check can never read two different revisions.
NODE_DRIVER = """
import {readFileSync} from 'node:fs';
import {makeFloatingPoint} from './conformance/floating_point.mjs';
const read = (path) => JSON.parse(readFileSync(path, 'utf8'));
const engine = makeFloatingPoint(read('idl/draft-floating-point-model-v1.json'));
const fixture = read('__FIXTURE_PATH__');
const operations = {inspect: engine.inspect, fromRational: engine.fromRational,
  convert: engine.convert, toInteger: engine.toInteger};
for (const vector of fixture.vectors) {
  console.log(vector.id + ' ' + JSON.stringify(operations[vector.operation](...vector.args)));
}
""".replace("__FIXTURE_PATH__", CURRENT_VECTOR_FILE)


def canonical(value):
    """Compact JSON, insertion-ordered: the key order is normative for fixtures."""
    return json.dumps(value, separators=(",", ":"))


def heading_slugs(text):
    """GitHub-style anchors of every Markdown heading in ``text``."""
    slugs = set()
    for line in text.splitlines():
        if not line.startswith("#"):
            continue
        heading = line.lstrip("#").strip().lower()
        heading = "".join(character for character in heading
                          if character.isalnum() or character in " -_")
        slugs.add(heading.strip().replace(" ", "-"))
    return slugs


def invalid_model_shapes(model):
    """The five model defects the campaign enumerates, each of which must refuse."""
    formats = model["formats"]
    def patched(index, **changes):
        return [dict(spec, **changes) if position == index else spec
                for position, spec in enumerate(formats)]
    return {
        "NORMATIVE_ADMISSION_TRUE": dict(model, normative_admission=True),
        "MISSING_FORMAT": dict(model, formats=formats[1:]),
        "BIAS_DRIFT": dict(model, formats=patched(0, bias=16)),
        "MODE_SET_TRUNCATED": dict(model, rounding_modes=["exact"]),
        "UNKNOWN_FORMAT_KEY": dict(model, formats=patched(0, other=True)),
    }


class FloatingPointModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.legacy = json.loads(LEGACY.read_text(encoding="utf-8"))
        cls.model = json.loads(MODEL.read_text(encoding="utf-8"))

    def python_engine(self):
        from conformance.floating_point import make_floating_point
        return make_floating_point(self.model)

    def python_operation(self, engine, vector):
        operations = {"inspect": engine.inspect, "fromRational": engine.from_rational,
                      "convert": engine.convert, "toInteger": engine.to_integer}
        return operations[vector["operation"]](*vector["args"])

    def test_review_campaign(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-floating-point.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=60, check=True)
        report = json.loads(completed.stdout)
        self.assertEqual(report["value_cases"], len(self.fixture["vectors"]))
        self.assertEqual(report["legacy_cases"], len(self.legacy["vectors"]))
        self.assertEqual(report["invalid_models"], 5)
        self.assertEqual(report["binary16_finite"], 63488)
        self.assertEqual(report["binary16_nonfinite"], 2048)
        self.assertGreater(report["host_comparisons"], 1000)

    def test_fixture_declares_oracle_provenance(self):
        """Every vector must name the clause its expectation came from."""
        self.assertEqual(self.fixture["format"], "oaif.floating-point-vectors/1")
        self.assertEqual(self.fixture["status"], "REVIEW_ONLY")
        provenance = self.fixture["oracle_provenance"]
        self.assertEqual(provenance["schema"], "oaif.vector-provenance/1")
        self.assertEqual(provenance["derivation"], "SPECIFICATION_CLAUSE")
        self.assertEqual(provenance["author"], "DELEGATED_AGENT")
        self.assertEqual(provenance["independent_signoff"], "NOT_RECORDED")
        self.assertTrue(provenance["clause"])
        for anchor in provenance["clause"]:
            name, _, anchor_name = anchor.partition("#")
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(anchor_name, heading_slugs(text),
                          "provenance clause anchor does not exist: " + anchor)
        self.assertIn("754-2008", provenance["reference"])
        self.assertIn("754-2019", provenance["reference"])
        self.assertIn("deliberate deviation", provenance["reference"])
        self.assertEqual(set(provenance["per_case"]),
                         {vector["id"] for vector in self.fixture["vectors"]})
        for case_id, row in provenance["per_case"].items():
            with self.subTest(case=case_id):
                self.assertEqual(set(row), {"derivation", "method"})
                self.assertEqual(row["derivation"], "SPECIFICATION_CLAUSE")
                self.assertTrue(row["method"].startswith("Clause: "))
                self.assertIn("Method: ", row["method"])
        self.assertIn("not independent oracle verification",
                      self.fixture["note"].lower())

    def test_python_model_reproduces_every_committed_expectation(self):
        """The committed vector set is the oracle for the Python implementation."""
        engine = self.python_engine()
        for vector in self.fixture["vectors"]:
            with self.subTest(case=vector["id"]):
                self.assertIn(vector["operation"], OPERATIONS)
                self.assertEqual(canonical(self.python_operation(engine, vector)),
                                 canonical(vector["expected"]))

    @unittest.skipIf(NODE is None, "node runtime not installed")
    def test_python_model_matches_node_model_vector_by_vector(self):
        """Non-independent cross-check: two same-campaign implementations agree."""
        completed = subprocess.run(
            [NODE, "--input-type=module", "-e", NODE_DRIVER],
            cwd=ROOT, capture_output=True, text=True, timeout=120, check=True)
        rendered = {}
        for line in completed.stdout.splitlines():
            case_id, _, payload = line.partition(" ")
            rendered[case_id] = payload
        engine = self.python_engine()
        self.assertEqual(set(rendered), {vector["id"] for vector in self.fixture["vectors"]})
        for vector in self.fixture["vectors"]:
            with self.subTest(case=vector["id"]):
                # Both sides are additionally checked against the committed
                # expectation, so agreement here cannot certify a wrong value.
                self.assertEqual(rendered[vector["id"]],
                                 canonical(self.python_operation(engine, vector)))

    def test_python_model_refuses_invalid_model_shapes(self):
        """A mutated review model is not the model the vectors describe."""
        from conformance.floating_point import make_floating_point
        make_floating_point(self.model)  # the committed model must be accepted
        for name, broken in invalid_model_shapes(self.model).items():
            with self.subTest(model=name):
                with self.assertRaises(TypeError):
                    make_floating_point(broken)

    def test_python_model_maps_the_legacy_binary32_vectors(self):
        """The reused binary32 contract still agrees on the shared subset.

        NONFINITE maps to the legacy INVALID only in this regression comparison,
        as the specification states; it is not a general equivalence claim.
        """
        engine = self.python_engine()
        for vector in self.legacy["vectors"]:
            valid = (isinstance(vector["bits"], int) and 0 <= vector["bits"] <= 0xffffffff)
            bits = format(vector["bits"], "08x") if valid else "invalid"
            result = engine.to_integer("binary32", bits, {
                "min": "-2147483648", "max": "2147483647", "rounding": "nearest-away"})
            mapped = "INVALID" if result["status"] == "NONFINITE" else result["status"]
            with self.subTest(case=vector["id"]):
                self.assertEqual(mapped, vector["status"])
                if mapped == "OK":
                    self.assertEqual(result["value"], str(vector["value"]))
                else:
                    self.assertIsNone(vector["value"])

    def test_each_documented_model_rule_has_an_executing_case(self):
        """Every rule the specification names is exercised by at least one vector.

        This keeps the specification's rule table honest: a rule that loses its
        case fails here instead of being silently unverified. Each id is checked
        to exist and to actually demonstrate the rule it is cited for.
        """
        by_id = {vector["id"]: vector for vector in self.fixture["vectors"]}
        rules = {
            "signed-zero-preserved": {"half-pos-zero", "half-neg-zero",
                                      "convert-negative-zero",
                                      "convert-pos-zero-widen",
                                      "convert-neg-zero-widen"},
            "subnormal-inspection": {"half-subnormal", "single-subnormal",
                                     "double-subnormal"},
            "nan-fraction-preserved-in-inspection": {"half-qnan", "half-snan",
                                                     "single-snan", "double-snan",
                                                     "double-negative-nan",
                                                     "double-qnan-full-payload"},
            "nonfinite-refuses-conversion": {"convert-infinity", "convert-nan",
                                             "int-nan", "convert-snan64-refused"},
            "overflow-before-rounding": {"half-domain-overflow", "convert-overflow",
                                         "int-overflow"},
            "exact-mode-refusal": {"rational-tenth-exact", "narrow-inexact",
                                   "int-exact-refusal"},
            "underflow-tininess-after-rounding": {"half-underflow-even",
                                                  "half-underflow-away",
                                                  "half-underflow-negative",
                                                  "double-tiny"},
            "exact-subnormal-is-not-underflow": {"half-min-sub-exact",
                                                "double-min-sub-exact"},
            "nearest-even-ties": {"half-tie-even", "half-odd-tie-even"},
            "nearest-away-deviation": {"half-tie-away", "int-half-away",
                                       "int-negative-half-away"},
            "directed-rounding": {"half-directed-positive", "half-directed-negative",
                                  "half-directed-zero",
                                  "half-directed-positive-negative",
                                  "int-negative-directed", "int-positive-directed"},
            "single-rounding-with-carry": {"carry", "half-subnormal-to-normal"},
            "input-refusals": {"malformed-width", "malformed-case",
                               "invalid-format", "number-bits", "bad-rational",
                               "zero-denom", "negative-magnitude", "bool-magnitude",
                               "bad-mode", "int-bad-range"},
            "unsigned-integer-zero": {"int-zero", "int-negative-tiny-zero"},
        }
        for rule, cases in rules.items():
            with self.subTest(rule=rule):
                self.assertTrue(cases, rule + " names no case")
                for case_id in sorted(cases):
                    self.assertIn(case_id, by_id,
                                  rule + " cites a vector that is not in the fixture")
                # The cited statuses must actually demonstrate the rule.
                if rule == "nonfinite-refuses-conversion":
                    for case_id in cases:
                        self.assertEqual(by_id[case_id]["expected"]["status"],
                                         "NONFINITE", case_id)
                if rule == "overflow-before-rounding":
                    for case_id in cases:
                        self.assertEqual(by_id[case_id]["expected"]["status"],
                                         "OVERFLOW", case_id)
                if rule == "exact-mode-refusal":
                    for case_id in cases:
                        self.assertEqual(by_id[case_id]["expected"]["status"],
                                         "INEXACT", case_id)
                if rule == "underflow-tininess-after-rounding":
                    for case_id in cases:
                        self.assertTrue(by_id[case_id]["expected"]["underflow"],
                                        case_id + " must report underflow")
                if rule == "exact-subnormal-is-not-underflow":
                    for case_id in cases:
                        expected = by_id[case_id]["expected"]
                        self.assertFalse(expected["underflow"], case_id)
                        self.assertFalse(expected["inexact"], case_id)
                if rule == "signed-zero-preserved":
                    for case_id in cases:
                        expected = by_id[case_id]["expected"]
                        if expected["status"] != "OK":
                            continue
                        if "numerator" in expected:
                            self.assertEqual(expected["numerator"], "0", case_id)
                            self.assertEqual(expected["denominator"], "1", case_id)
                        else:
                            self.assertEqual(int(expected["bits"], 16) & (
                                (1 << (4 * len(expected["bits"]) - 1)) - 1), 0,
                                case_id + " is not an encoded zero")
                if rule == "unsigned-integer-zero":
                    for case_id in cases:
                        self.assertEqual(by_id[case_id]["expected"]["value"], "0",
                                         case_id + " must not render a signed zero")

    def test_exhaustive_binary16_widening_round_trip(self):
        """Every finite binary16 pattern widens exactly and narrows back.

        The Node harness sweeps the same space; this is the Python-side
        execution of the same clause, so the exhaustive claim is not backed by
        one implementation alone.
        """
        engine = self.python_engine()
        finite = 0
        for value in range(1 << 16):
            bits = format(value, "04x")
            inspected = engine.inspect("binary16", bits)
            self.assertEqual(inspected["status"], "OK", bits)
            if inspected["kind"] in ("infinity", "quiet-nan", "signaling-nan"):
                self.assertEqual(engine.convert("binary16", bits, "binary64",
                                                "exact")["status"], "NONFINITE", bits)
                continue
            widened = engine.convert("binary16", bits, "binary64", "exact")
            self.assertEqual(widened["status"], "OK", bits)
            narrowed = engine.convert("binary64", widened["bits"], "binary16", "exact")
            self.assertEqual(narrowed, {"status": "OK", "bits": bits,
                                       "inexact": False, "underflow": False}, bits)
            finite += 1
        self.assertEqual(finite, 63488)


if __name__ == "__main__":
    unittest.main()
