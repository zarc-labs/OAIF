# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Dependency review campaign and existing pair-negotiation regression."""
import json
from pathlib import Path
import subprocess
import unittest

from conformance.negotiated import negotiate

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class DependencyModelTests(unittest.TestCase):
    def test_javascript_campaign(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-dependency-negotiation.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(completed.stdout)
        fixture = read("test-vectors/draft-dependency-model-v1.json")
        self.assertEqual(report["explicit_vectors"], len(fixture["vectors"]))
        self.assertEqual(report["order_invariance"], len(fixture["vectors"]))
        self.assertEqual(report["invalid_catalogues"], 12)
        self.assertEqual(report["isolation"], 2)
        self.assertEqual(report["legacy_vectors"], len(read("test-vectors/draft-negotiated-admission-v1.json")["vectors"]))

    def test_existing_pair_negotiation_remains_unchanged(self):
        fixture = read("test-vectors/draft-negotiated-admission-v1.json")
        for v in fixture["vectors"]:
            registry = {(v["left"]["contract"], "1.0.0"): fixture["digest"]}
            status, context = negotiate(v["left"], v["right"], registry)
            self.assertEqual(status, v["expected"])
            self.assertEqual(context is not None, status == "OK")


if __name__ == "__main__":
    unittest.main()
