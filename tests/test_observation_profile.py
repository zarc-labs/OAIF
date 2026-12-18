"""Check review vectors against the Python and JSON Schema implementations."""
import copy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator
from conformance.observation import admit, CONTRACT

ROOT = Path(__file__).resolve().parents[1]


class ObservationProfileTests(unittest.TestCase):
    def test_registry_and_review_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C012, OAIF-REQ-C013, OAIF-REQ-C082 (see conformance/verification_disposition.py).
        registry = json.loads((ROOT / "registry/draft-interfaces.json").read_text())
        self.assertIs(registry["normative_admission"], False)
        entries = registry["entries"]
        self.assertEqual(len({entry["id"] for entry in entries}), len(entries))
        entry = next(entry for entry in entries if entry["id"] == CONTRACT)
        self.assertEqual(entry["rights_clearance"], "NOT_RECORDED")
        self.assertEqual(entry["status"], "DRAFT")
        self.assertTrue((ROOT / entry["specification"]).is_file())
        fixture = json.loads((ROOT / entry["vectors"]).read_text())
        self.assertEqual(fixture["contract"], CONTRACT)
        self.assertEqual(fixture["revision"], entry["revision"])
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        schema = json.loads((ROOT / entry["schema"]).read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        vectors = fixture["vectors"]
        self.assertTrue(vectors)
        self.assertEqual(len({v["id"] for v in vectors}), len(vectors))
        self.assertEqual({v["expected"] for v in vectors}, {True, False})
        for vector in vectors:
            with self.subTest(case=vector["id"]):
                record = copy.deepcopy(vector["record"])
                self.assertIs(type(vector["expected"]), bool)
                self.assertIs(admit(record), vector["expected"])
                self.assertIs(validator.is_valid(record), vector["expected"])
                self.assertEqual(record, vector["record"])


if __name__ == "__main__":
    unittest.main()
