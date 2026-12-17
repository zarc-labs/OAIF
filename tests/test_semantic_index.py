# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exact-checkout metamodel discovery review."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SemanticIndexTests(unittest.TestCase):
    def test_exact_artifact_and_relationship_campaign(self):
        result = subprocess.run(
            ["node", str(ROOT / "conformance/check-semantic-index.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(result.stdout)
        index = json.loads((ROOT / "governance/semantic-metamodel-index-review.json").read_text())
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["independent_qualification"], "NOT RUN")
        self.assertEqual(report["profile_cases"], len(index["profiles"]))
        self.assertEqual(report["operation_cases"], len(index["operation_bindings"]))
        self.assertEqual(report["relation_cases"], sum(len(p["relations"]) for p in index["profiles"]))
        self.assertEqual(report["inventory"]["models"], len(index["models"]))
        pins = {m["path"]: m["blob"] for m in [index["registry"], *index["models"]]}
        self.assertEqual(set(report["artifact_sha256"]), set(pins))
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        self.assertEqual(report["source_commit"], commit)
        for path, digest in report["artifact_sha256"].items():
            data = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            self.assertEqual(hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(), pins[path])


if __name__ == "__main__":
    unittest.main()
