"""Synthetic maintenance policy review checks; not live governance enforcement."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "governance"


def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


def issue_allowed(model, row):
    if row["to"] not in model["issue_transitions"].get(row["from"], []):
        return False
    f = row["fields"]
    if row["to"] == "REVIEWED":
        return f.get("independent") is True
    if row["to"] in ("DEFERRED", "REJECTED"):
        return bool(f.get("rationale"))
    if row["to"] == "CORRECTED":
        return bool(f.get("correction"))
    if row["to"] == "CLOSED":
        return bool(f.get("correction") and f.get("support_disposition"))
    return True


def decision_disposition(row):
    if row["override"]:
        return "REJECT_CONDITION"
    if row["conflicted"] or not row["independent"]:
        return "DEFER"
    return "REVIEW_ELIGIBLE"


def recognition_disposition(row):
    if row["kind"] == "aspiration":
        return "LABEL_AS_ASPIRATION"
    if row["kind"] == "recognition" and all(row.get(k) for k in ("organization", "scope", "decision")) and row.get("independent") is True:
        return "REVIEW_ELIGIBLE"
    return "BLOCK"


class MaintenanceReviewTests(unittest.TestCase):
    def test_issue_lifecycle(self):
        m = load("maintenance-review-model.json")
        for r in load("maintenance-review-vectors.json")["issues"]:
            with self.subTest(id=r["id"]):
                self.assertEqual(issue_allowed(m, r), r["expected"])

    def test_conflict_dispositions(self):
        for r in load("maintenance-review-vectors.json")["decisions"]:
            with self.subTest(id=r["id"]):
                self.assertEqual(decision_disposition(r), r["expected"])

    def test_recognition_dispositions(self):
        for r in load("maintenance-review-vectors.json")["recognition"]:
            with self.subTest(id=r["id"]):
                self.assertEqual(recognition_disposition(r), r["expected"])

    def test_review_only_and_trace(self):
        m = load("maintenance-review-model.json")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["production_supported_versions"], [])
        self.assertEqual(m["channels"]["confidential"]["status"], "NOT_VERIFIED")
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text(encoding="utf-8"))
        self.assertLessEqual(set(m["requirements"]), {r["id"] for r in q["records"]})
