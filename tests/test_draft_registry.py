# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import unittest
from governance.draft_registry import inventory, REGISTRY

ROOT = Path(__file__).resolve().parents[1]


class DraftRegistryTests(unittest.TestCase):
    def test_inventory(self):
        files, coverage = inventory(lambda name: (ROOT / name).read_bytes())
        self.assertIn(REGISTRY, files)
        self.assertTrue(all(row["vectors"] and row["checks"] for row in coverage.values()))

    def test_missing_and_duplicate_identity(self):
        registry = json.loads((ROOT / REGISTRY).read_bytes())
        for mutation in ("duplicate", "missing-check", "missing-spec"):
            candidate = json.loads(json.dumps(registry))
            if mutation == "duplicate":
                candidate["entries"].append(candidate["entries"][0])
            elif mutation == "missing-check":
                candidate["entries"][0].pop("review_checks")
            else:
                candidate["entries"][0].pop("specification")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                inventory(lambda name: json.dumps(candidate).encode() if name == REGISTRY else (ROOT / name).read_bytes())
