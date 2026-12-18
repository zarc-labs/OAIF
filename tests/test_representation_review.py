"""Cross-language review fixtures for the synthetic exact-value sample."""
import json
import subprocess
import unittest
from pathlib import Path
from metamodel.representation_review import encode, decode

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/representation-review-01"


class RepresentationReviewTests(unittest.TestCase):
    def test_python_fixtures(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C005, OAIF-REQ-C011, OAIF-REQ-C016, OAIF-REQ-C025, OAIF-REQ-C078 (see conformance/verification_disposition.py).
        f = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        for row in f["roundTrips"]:
            for case in row["cases"]:
                with self.subTest(id=row["id"], representation=case["context"]["representation"]):
                    self.assertEqual(encode(case["context"], row["value"]), {"status": "OK", "data": case["data"]})
                    self.assertEqual(decode(case["context"], case["data"]), {"status": "OK", "value": row["value"]})
        for row in f["encodeRefusals"]:
            self.assertEqual(encode(row["context"], row["value"]), {"status": "REFUSED"}, row["id"])
        for row in f["decodeRefusals"]:
            self.assertEqual(decode(row["context"], row["data"]), {"status": "REFUSED"}, row["id"])

    def test_js_fixtures(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C005, OAIF-REQ-C025 (see conformance/verification_disposition.py).
        f = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        expected = {"roundTrips": sum(len(r["cases"]) for r in f["roundTrips"]),
                    "encodeRefusals": len(f["encodeRefusals"]),
                    "decodeRefusals": len(f["decodeRefusals"])}
        run = subprocess.run(["node", str(ROOT / "metamodel/check_representation_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), expected)
