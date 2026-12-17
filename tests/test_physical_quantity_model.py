# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute the standalone physical quantity review campaign in Node."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PhysicalQuantityModelTest(unittest.TestCase):
    def test_review_campaign(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-physical-quantities.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(completed.stdout)
        fixture = json.loads((ROOT / "test-vectors/draft-physical-quantity-model-v1.json").read_text(encoding="utf-8"))
        model = json.loads((ROOT / "idl/draft-physical-quantity-model-v1.json").read_text(encoding="utf-8"))
        self.assertEqual(report["value_cases"], len(fixture["vectors"]))
        self.assertEqual(report["quantities"], len(model["quantities"]))
        self.assertEqual(report["units"], len(model["units"]))
        self.assertEqual(report["invalid_models"], 14)
        self.assertGreater(report["roundtrips"], 0)
        self.assertEqual(report["mutation_isolation"], 1)
        counts = {}
        for unit in model["units"]:
            kind = unit["quantity"]
            counts[kind] = counts.get(kind, 0) + 1
        self.assertEqual(report["availability_pairs"], len(model["units"]) ** 2)
        self.assertEqual(report["incompatible_pairs"],
                         len(model["units"]) ** 2 - sum(n ** 2 for n in counts.values()))
        self.assertEqual(report["compositions"],
                         sum(n ** 3 * (2 if kind == "absolute-temperature" else 3)
                             for kind, n in counts.items()))


if __name__ == "__main__":
    unittest.main()
