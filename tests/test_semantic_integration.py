# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exact-checkout cross-model review and independent Python representation comparison."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

from conformance.common_outcomes import Outcomes

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SemanticIntegrationTests(unittest.TestCase):
    def test_exact_checkout_cross_model_review(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-semantic-integration.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(completed.stdout)
        manifest = read("governance/semantic-review-integration.json")
        fixture = read("test-vectors/draft-semantic-integration-v1.json")
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["independent_qualification"], "NOT RUN")
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        self.assertEqual(report["source_commit"], revision)
        self.assertEqual(set(report["artifact_sha256"]), set(manifest["artifacts"]))
        for path, digest in report["artifact_sha256"].items():
            raw = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            self.assertEqual(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                             manifest["artifacts"][path])
        outcomes = Outcomes(read("idl/draft-common-outcome-model-v1.json"))
        self.assertEqual([v["id"] for v in report["vectors"]], [v["id"] for v in fixture["vectors"]])
        for row in report["vectors"]:
            if "packet" in row:
                canonical = json.dumps(row["packet"], sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                self.assertEqual(canonical, row["canonical"])
                self.assertEqual(json.loads(canonical), row["packet"])
            for description, evidence in zip(row["descriptions"], row["evidence"], strict=True):
                self.assertEqual(outcomes.classify(evidence["operation"], evidence["local"]), description)
                self.assertTrue(outcomes.check_evidence(evidence["operation"], evidence["local"],
                    {k: evidence[k] for k in ("result_present", "state_changed")}))
        self.assertEqual(report["structural_checks"], 2)
        self.assertEqual(report["negotiation_checks"], 3)
        self.assertEqual(len(report["negotiated_plan"]), 4)


if __name__ == "__main__":
    unittest.main()
