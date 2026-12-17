# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute review-only floating-point checks using the existing Node tool."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FloatingPointModelTest(unittest.TestCase):
    def test_review_campaign(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-floating-point.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=60, check=True)
        report = json.loads(completed.stdout)
        fixture = json.loads((ROOT / "test-vectors/draft-floating-point-model-v1.json").read_text(encoding="utf-8"))
        legacy = json.loads((ROOT / "test-vectors/draft-binary32-v1.json").read_text(encoding="utf-8"))
        self.assertEqual(report["value_cases"], len(fixture["vectors"]))
        self.assertEqual(report["legacy_cases"], len(legacy["vectors"]))
        self.assertEqual(report["invalid_models"], 5)
        self.assertEqual(report["binary16_finite"], 63488)
        self.assertEqual(report["binary16_nonfinite"], 2048)
        self.assertGreater(report["host_comparisons"], 1000)


if __name__ == "__main__":
    unittest.main()
