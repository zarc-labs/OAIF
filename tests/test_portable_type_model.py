# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute the standalone portable type review vectors in Node."""
import pathlib
import subprocess
import unittest
import json

ROOT = pathlib.Path(__file__).resolve().parents[1]

class PortableTypeModelTest(unittest.TestCase):
    def test_review_vectors(self):
        result = subprocess.run(
            ["node", str(ROOT / "conformance/check-portable-types.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(result.stdout)
        fixture = json.loads((ROOT / "test-vectors/draft-portable-type-model-v1.json").read_text(encoding="utf-8"))
        self.assertEqual(report["value_cases"], len(fixture["vectors"]))
        self.assertGreater(report["invalid_models"], 0)
        self.assertEqual(report["additional_checks"], 2)

if __name__ == "__main__":
    unittest.main()
