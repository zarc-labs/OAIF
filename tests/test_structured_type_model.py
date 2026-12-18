# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute version-2 structured type review checks in the existing Node tool."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StructuredTypeModelTest(unittest.TestCase):
    def test_review_campaign(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C072 (see conformance/verification_disposition.py).
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-structured-types.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(completed.stdout)
        fixture = json.loads((ROOT / "test-vectors/draft-structured-type-model-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(report["value_cases"], len(fixture["values"]))
        self.assertEqual(report["serialization_cases"], len(fixture["serialization"]))
        self.assertEqual(report["rejected_encodings"], len(fixture["rejected"]))
        self.assertEqual(report["invalid_models"], 12)
        self.assertEqual(report["compatibility_cases"], 19)
        self.assertEqual(report["additional_checks"], 4)


if __name__ == "__main__":
    unittest.main()
