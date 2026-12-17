# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Cross-language review parity for existing composition fixtures."""
import copy
import json
from pathlib import Path
import unittest

from metamodel.compatibility_review import compose, validate_registry

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/compatibility-review-01"
MODEL = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
ROWS = MODEL["profiles"] + MODEL["synthetic_profiles"]


class CompatibilityPythonReviewTests(unittest.TestCase):
    def test_existing_compositions(self):
        for case in FIXTURE["compositions"]:
            with self.subTest(case=case["id"]):
                rows, selection = copy.deepcopy(ROWS), copy.deepcopy(case["selection"])
                self.assertEqual(compose(rows, selection), case["expected"])
                self.assertEqual(rows, ROWS)
                self.assertEqual(selection, case["selection"])

    def test_existing_invalid_registries(self):
        for case in FIXTURE["registries"]:
            with self.subTest(case=case["id"]):
                with self.assertRaises(ValueError):
                    validate_registry(case["rows"])
                self.assertEqual(compose(case["rows"], []), {"status": "INVALID_REGISTRY"})

    def test_selection_order_and_result_ownership(self):
        selection = [
            {"id": "candidate.numeric", "revision": "0.1.0", "features": []},
            {"id": "candidate.core", "revision": "0.1.0", "features": []},
        ]
        result = compose(ROWS, selection)
        self.assertEqual(result, compose(ROWS, list(reversed(selection))))
        result["selected"][0]["features"].append("local")
        self.assertEqual(selection[1]["features"], [])

    def test_invalid_revision_and_explicit_dependencies(self):
        for revision in ["0.1.0\n", "0.01.0", "65536.0.0", True, None]:
            with self.subTest(revision=revision):
                self.assertEqual(compose(ROWS, [{"id": "candidate.core", "revision": revision, "features": []}]),
                                 {"status": "INVALID_SELECTION"})
        self.assertEqual(compose(ROWS, [{"id": "candidate.numeric", "revision": "0.1.0", "features": []}]),
                         {"status": "MISSING_DEPENDENCY", "profile": "candidate.numeric@0.1.0",
                          "dependency": "candidate.core@0.1.0"})
