"""Shared review-only conversion fixtures, not independent conformance."""
import json
import unittest
from copy import deepcopy
from metamodel.quantity_review import BASE, convert, load_catalog


class QuantityReviewTests(unittest.TestCase):
    def test_all_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C003 (see conformance/verification_disposition.py).
        catalog = load_catalog()
        fixtures = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        self.assertEqual(fixtures["status"], "REVIEW_ONLY")
        for vector in fixtures["vectors"]:
            with self.subTest(vector=vector["id"]):
                original = deepcopy(vector["request"])
                self.assertEqual(convert(catalog, vector["request"]), vector["expected"])
                self.assertEqual(vector["request"], original)

    def test_catalog_structure(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C012 (see conformance/verification_disposition.py).
        catalog = load_catalog()
        self.assertIs(catalog["normative_admission"], False)
        for key in ("dimensions", "units", "quantities", "types"):
            self.assertEqual(len(catalog[key]), len({r["id"] for r in catalog[key]}))
        units = {u["id"]: u for u in catalog["units"]}
        dimensions = {d["id"]: d for d in catalog["dimensions"]}
        for unit in units.values():
            self.assertIn(unit["dimension"], dimensions)
        for q in catalog["quantities"]:
            for name in q["units"]:
                self.assertEqual(units[name]["dimension"], q["dimension"])
                self.assertEqual(units[name]["kind"], q["kind"])
