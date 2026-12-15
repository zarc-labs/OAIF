"""Structural review of future capability design plans, not acceptance execution."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "requirements/draft-increment-01"


def read(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


class FutureProfileDesignReviewTests(unittest.TestCase):
    def test_scope_and_trace(self):
        model = read("future-profile-design-review.json")
        requirements = {r["id"]: r for r in read("candidates.json")["records"]}
        profiles = {r["id"]: r for r in read("profile-families.json")["profiles"]}
        self.assertEqual(model["status"], "REVIEW_ONLY")
        self.assertIs(model["normative_admission"], False)
        cards = model["cards"]
        self.assertEqual(len(cards), 10)
        self.assertEqual(len({c["requirement"] for c in cards}), len(cards))
        for card in cards:
            r = requirements[card["requirement"]]
            f = profiles[card["profile"]]
            self.assertEqual(r["target"], "future")
            self.assertEqual(card["target"], r["target"])
            self.assertIn(r["domain"], f["domains"])
            self.assertEqual(card["dependencies"], f["proposed_semantic_dependencies"])
            self.assertEqual(card["status"], "PROPOSED_DESIGN_NOT_IMPLEMENTED")
            for key in ("scope", "excluded", "remaining"):
                self.assertTrue(card[key].strip())
            self.assertTrue(card["proposed_fields"])
            self.assertEqual(len(card["proposed_fields"]), len(set(card["proposed_fields"])))

    def test_verification_plans_not_executed(self):
        cards = read("future-profile-design-review.json")["cards"]
        cases = [v for c in cards for v in c["verification_plan"]]
        self.assertEqual(len(cases), 30)
        self.assertEqual(len({v["id"] for v in cases}), len(cases))
        for case in cases:
            self.assertEqual(case["state"], "PLANNED_NOT_EXECUTED")
            self.assertTrue(case["scenario"].strip() and case["expected"].strip())
