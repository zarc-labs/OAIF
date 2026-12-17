# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Existing scoped outcome vectors and all catalogue labels in Python."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from metamodel.outcome_review import classify_outcome

BASE = Path(__file__).resolve().parents[1] / "metamodel/outcome-review-01"
CATALOG = json.loads((BASE / "catalog.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))


class OutcomePythonReviewTests(unittest.TestCase):
    def test_existing_classification_vectors(self):
        cases = [v for v in FIXTURE["vectors"] if v["kind"] == "classification"]
        self.assertEqual(len(cases), 21)
        for case in cases:
            with self.subTest(case=case["id"]):
                request = deepcopy(case["request"])
                catalog = deepcopy(CATALOG)
                self.assertEqual(classify_outcome(catalog, request), case["expected"])
                self.assertEqual(request, case["request"])
                self.assertEqual(catalog, CATALOG)

    def test_every_catalogue_label_retains_identity(self):
        count = 0
        for group in CATALOG["groups"]:
            for row in group["labels"]:
                request = {key: group[key] for key in ("contract", "revision", "facet")}
                request["label"] = row["label"]
                with self.subTest(request=request):
                    result = classify_outcome(CATALOG, request)
                    self.assertEqual(result, {"status": "CLASSIFIED", "identity": request,
                                     "semantic_class": row["semantic_class"],
                                     "state_effect": row["state_effect"]})
                    result["identity"]["label"] = "local"
                    self.assertEqual(request["label"], row["label"])
                count += 1
        self.assertEqual(count, 51)

    def test_ambiguous_scopes_and_labels_are_unmapped(self):
        catalog = deepcopy(CATALOG)
        group = catalog["groups"][0]
        request = {key: group[key] for key in ("contract", "revision", "facet")}
        request["label"] = group["labels"][0]["label"]
        catalog["groups"].append(deepcopy(group))
        self.assertEqual(classify_outcome(catalog, request), {"status": "UNMAPPED"})
        catalog["groups"].pop()
        group["labels"].append(deepcopy(group["labels"][0]))
        self.assertEqual(classify_outcome(catalog, request), {"status": "UNMAPPED"})

    def test_malformed_inputs_refused(self):
        request = FIXTURE["vectors"][0]["request"]
        for bad in (None, {}, {**request, "extra": 0}, {**request, "label": True}):
            self.assertEqual(classify_outcome(CATALOG, bad), {"status": "INVALID"})
        for bad in (None, {}, {**CATALOG, "normative_admission": True},
                    {**CATALOG, "groups": [None]}, {**CATALOG, "groups": [{}]}):
            self.assertEqual(classify_outcome(bad, request), {"status": "INVALID"})
        catalog = deepcopy(CATALOG)
        catalog["groups"][0]["labels"] = [None]
        self.assertEqual(classify_outcome(catalog, request), {"status": "INVALID"})

    def test_same_label_does_not_imply_same_effect(self):
        results = [classify_outcome(CATALOG, case["request"])
                   for case in FIXTURE["vectors"] if case["id"] in
                   ("numeric_ok", "freshness_ok", "service_ok")]
        self.assertEqual(len(results), 3)
        self.assertEqual(len({result["state_effect"] for result in results}), 3)
