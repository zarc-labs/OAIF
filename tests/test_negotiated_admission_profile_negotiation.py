# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only negotiated-admission profile and capability negotiation tests.

Covers the negotiated-admission metamodel pair, conformance checkers and vectors: structured
outcomes for every refusal (never a silent default), input immutability,
vendor neutrality, and cross-language agreement between the Python and
JavaScript models. Nothing here admits normative status or approves a release.
"""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
VECTORS_DIR = ROOT / "test-vectors"

from metamodel.profile_declaration_model import (  # noqa: E402
    DIMENSIONS, REFUSAL_STATUSES, compose, negotiate, select_capabilities,
)
from conformance.check_profile_negotiation import run as run_python_check  # noqa: E402

CATALOG = json.loads((VECTORS_DIR / "d06-abstract-catalog-v1.json").read_text(encoding="utf-8"))
NEGOTIATION = json.loads((VECTORS_DIR / "d06-negotiation-vectors-v1.json").read_text(encoding="utf-8"))
RESOURCES = json.loads((VECTORS_DIR / "d06-resource-requirement-vectors-v1.json").read_text(encoding="utf-8"))

D06_FILES = [
    "metamodel/profile_declaration_model.mjs",
    "metamodel/profile_declaration_model.py",
    "conformance/check_profile_negotiation.mjs",
    "conformance/check_profile_negotiation.py",
    "test-vectors/d06-abstract-catalog-v1.json",
    "test-vectors/d06-negotiation-vectors-v1.json",
    "test-vectors/d06-resource-requirement-vectors-v1.json",
]
FORBIDDEN_TOKENS = ["zarc", "oaif-consumer", "profile-families.json",
                    "registry/draft-interfaces.json"]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


class NegotiationVectorTests(unittest.TestCase):
    def test_negotiation_vectors(self):
        for vector in NEGOTIATION["negotiation_vectors"]:
            provider = copy.deepcopy(vector["provider"])
            consumer = copy.deepcopy(vector["consumer"])
            before = canonical({"provider": provider, "consumer": consumer})
            result = negotiate(CATALOG, provider, consumer)
            self.assertEqual(canonical({"provider": provider, "consumer": consumer}),
                             before, vector["id"] + ": input mutated")
            self.assertIsInstance(result, dict, vector["id"])
            self.assertEqual(result["status"], vector["expected"]["status"], vector["id"])
            for key, expected in vector["expected"].items():
                self.assertIn(key, result, vector["id"] + ": missing " + key)
                self.assertEqual(canonical(result[key]), canonical(expected),
                                 vector["id"] + ": " + key)

    def test_selection_vectors(self):
        for vector in NEGOTIATION["selection_vectors"]:
            profile = copy.deepcopy(vector["profile"])
            requested = copy.deepcopy(vector["requested"])
            before = canonical({"profile": profile, "requested": requested})
            result = select_capabilities(CATALOG, profile, requested)
            self.assertEqual(canonical({"profile": profile, "requested": requested}),
                             before, vector["id"] + ": input mutated")
            self.assertEqual(result["status"], vector["expected"]["status"], vector["id"])
            for key, expected in vector["expected"].items():
                self.assertIn(key, result, vector["id"] + ": missing " + key)
                self.assertEqual(canonical(result[key]), canonical(expected),
                                 vector["id"] + ": " + key)

    def test_composition_vectors(self):
        for vector in NEGOTIATION["composition_vectors"]:
            refs = copy.deepcopy(vector["refs"])
            before = canonical(refs)
            result = compose(CATALOG, refs)
            self.assertEqual(canonical(refs), before, vector["id"] + ": input mutated")
            self.assertEqual(result["status"], vector["expected"]["status"], vector["id"])
            for key, expected in vector["expected"].items():
                self.assertIn(key, result, vector["id"] + ": missing " + key)
                self.assertEqual(canonical(result[key]), canonical(expected),
                                 vector["id"] + ": " + key)

    def test_resource_vectors(self):
        for vector in RESOURCES["vectors"]:
            provider = copy.deepcopy(vector["provider"])
            consumer = copy.deepcopy(vector["consumer"])
            before = canonical({"provider": provider, "consumer": consumer})
            result = negotiate(CATALOG, provider, consumer)
            self.assertEqual(canonical({"provider": provider, "consumer": consumer}),
                             before, vector["id"] + ": input mutated")
            self.assertEqual(result["status"], vector["expected"]["status"], vector["id"])
            for key, expected in vector["expected"].items():
                self.assertIn(key, result, vector["id"] + ": missing " + key)
                self.assertEqual(canonical(result[key]), canonical(expected),
                                 vector["id"] + ": " + key)


class StructuredOutcomeTests(unittest.TestCase):
    """Every refusal case must produce a structured outcome, never a default."""

    def provider(self):
        return {"profile": {"id": "alpha.telemetry", "revision": "1.0.0"},
                "offers": ["sampling"]}

    def consumer(self, **overrides):
        base = {"profile": {"id": "beta.controller", "revision": "2.1.0"},
                "needs": [{"id": "sampling"}],
                "representations": ["parsed-json"],
                "budget": {"memory_bytes": 8192}}
        base.update(overrides)
        return base

    def assert_structured_refusal(self, result):
        self.assertIsInstance(result, dict)
        self.assertIsNot(result, None)
        self.assertIsInstance(result.get("status"), str)
        self.assertNotEqual(result["status"], "OK")
        self.assertIn(result["status"], REFUSAL_STATUSES)
        self.assertIsInstance(result.get("details"), dict)
        self.assertTrue(result["details"])

    def test_unsupported_feature_is_never_silent(self):
        result = negotiate(CATALOG, self.provider(),
                           self.consumer(needs=[{"id": "aggregation"}]))
        self.assert_structured_refusal(result)
        self.assertEqual(result["status"], "UNSUPPORTED_FEATURE")
        self.assertEqual(result["details"], {"capability": "aggregation"})
        self.assertEqual(result["matrix"]["capability"], "INCOMPATIBLE")

    def test_unknown_profile_is_structured(self):
        provider = self.provider()
        provider["profile"] = {"id": "alpha.telemetry", "revision": "9.9.9"}
        result = negotiate(CATALOG, provider, self.consumer())
        self.assert_structured_refusal(result)
        self.assertEqual(result["status"], "UNKNOWN_PROFILE_REVISION")

    def test_invalid_inputs_are_structured(self):
        for provider, consumer in ((self.provider(), self.consumer(needs="sampling")),
                                   ({"profile": {"id": "x"}, "offers": ["a"]}, self.consumer()),
                                   (self.provider(), self.consumer(budget={"memory_bytes": -1}))):
            result = negotiate(CATALOG, provider, consumer)
            self.assert_structured_refusal(result)
            self.assertEqual(result["status"], "INVALID_ENDPOINT")

    def test_invalid_catalog_is_structured(self):
        broken = copy.deepcopy(CATALOG)
        broken["normative_admission"] = True
        for result in (negotiate(broken, self.provider(), self.consumer()),
                       select_capabilities(broken, self.provider()["profile"], ["sampling"]),
                       compose(broken, [self.provider()["profile"]])):
            self.assert_structured_refusal(result)
            self.assertEqual(result["status"], "INVALID_CATALOG")

    def test_matrix_dimensions_complete(self):
        result = negotiate(CATALOG, self.provider(), self.consumer())
        self.assertEqual(result["status"], "OK")
        self.assertEqual(set(result["matrix"]), set(DIMENSIONS))
        self.assertTrue(all(v == "COMPATIBLE" for v in result["matrix"].values()))


class VendorNeutralityTests(unittest.TestCase):
    def test_no_implementation_specific_assumptions(self):
        for relative in D06_FILES:
            text = (ROOT / relative).read_text(encoding="utf-8").lower()
            for forbidden in FORBIDDEN_TOKENS:
                self.assertNotIn(forbidden.lower(), text,
                                 relative + " references " + forbidden)

    def test_two_abstract_profiles_are_sufficient(self):
        # Negotiation works purely between abstract declarations: alpha.telemetry
        # and beta.controller carry no vendor or implementation identity.
        result = negotiate(CATALOG,
                           {"profile": {"id": "alpha.telemetry", "revision": "1.0.0"},
                            "offers": ["sampling"]},
                           {"profile": {"id": "beta.controller", "revision": "2.1.0"},
                            "needs": [{"id": "sampling"}],
                            "representations": ["parsed-json"],
                            "budget": {"memory_bytes": 8192}})
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["closure"],
                         ["alpha.telemetry@1.0.0", "beta.controller@2.1.0"])

    def test_review_only_status_everywhere(self):
        self.assertEqual(CATALOG["status"], "REVIEW_ONLY")
        self.assertIs(CATALOG["normative_admission"], False)
        self.assertEqual(NEGOTIATION["status"], "REVIEW_ONLY")
        self.assertIs(NEGOTIATION["normative_admission"], False)
        self.assertEqual(RESOURCES["status"], "REVIEW_ONLY")
        self.assertIs(RESOURCES["normative_admission"], False)


class ConformanceCheckTests(unittest.TestCase):
    def test_python_check_summary(self):
        summary = run_python_check()
        self.assertEqual(summary["status"], "PASS")
        self.assertIs(summary["normative_admission"], False)
        self.assertEqual(summary["format"], "oaif.d06-negotiation-check/1")
        self.assertEqual(summary["negotiation_vectors"], 14)
        self.assertEqual(summary["selection_vectors"], 5)
        self.assertEqual(summary["composition_vectors"], 4)
        self.assertEqual(summary["resource_vectors"], 6)
        self.assertEqual(summary["refusal_outcomes"], 17)
        self.assertEqual(summary["invalid_catalogs"], 39)
        self.assertEqual(summary["invalid_endpoints"], 7)

    @unittest.skipUnless(shutil.which("node"), "node not available")
    def test_cross_language_consistency(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance" / "check_profile_negotiation.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=120)
        node_summary = json.loads(completed.stdout.strip())
        self.assertEqual(node_summary, run_python_check())


if __name__ == "__main__":
    unittest.main()