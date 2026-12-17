# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Validate the #59 interop profile qualification document references.

Extracts the machine-readable artifact block from
docs/interop-profile-qualification-2026-12-17.md and verifies that every
referenced path exists, that referenced vectors are REVIEW_ONLY, and that the
document keeps its honest review-only status markers. The test never infers
normative admission, rights clearance or external mapping approval.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/interop-profile-qualification-2026-12-17.md"
BLOCK = re.compile(r"```oaif-qualification-artifacts\n(.*?)```", re.DOTALL)


class InteropProfileQualificationTests(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        match = BLOCK.search(self.text)
        self.assertIsNotNone(match, "qualification artifact block missing")
        self.artifacts = json.loads(match.group(1))

    def test_every_referenced_path_exists(self):
        referenced = []
        for group in ("specifications", "test_vectors", "models_and_checks", "tests"):
            rows = self.artifacts[group]
            self.assertIsInstance(rows, list)
            self.assertTrue(rows)
            self.assertEqual(len(rows), len(set(rows)), f"duplicate {group} reference")
            referenced.extend(rows)
        self.assertEqual(len(referenced), len(set(referenced)))
        for path in referenced:
            self.assertTrue((ROOT / path).is_file(), f"missing referenced path: {path}")

    def test_referenced_vectors_are_review_only(self):
        for path in self.artifacts["test_vectors"]:
            fixture = json.loads((ROOT / path).read_text(encoding="utf-8"))
            self.assertEqual(fixture.get("status"), "REVIEW_ONLY", path)

    def test_honest_review_status_markers(self):
        self.assertIn("Status: REVIEW_INPUT_ONLY", self.text)
        self.assertIn("rights_clearance: NOT_RECORDED", self.text)
        self.assertIn("NOT RUN", self.text)
        self.assertIn("not qualified mappings", self.text)
        self.assertIn("No normative admission", self.text)
        self.assertIn("Product internals, vendor copies and product-only material are excluded",
                      self.text)

    def test_qualified_contracts_remain_draft_in_registry(self):
        registry = json.loads((ROOT / "registry/draft-interfaces.json").read_text(encoding="utf-8"))
        self.assertIs(registry["normative_admission"], False)
        registered = {entry["id"]: entry for entry in registry["entries"]}
        for contract in ("draft.oaif.observation/1", "draft.oaif.observation-envelope/1",
                         "draft.oaif.observation-stream/1",
                         "draft.oaif.observation-envelope-extension/1",
                         "draft.oaif.envelope-json/1", "draft.oaif.governed-service/1",
                         "draft.oaif.service-lifecycle/1",
                         "draft.oaif.negotiated-admission/1",
                         "draft.oaif.resource-measurement/1",
                         "draft.oaif.diagnostic-correlation/1",
                         "draft.oaif.d03-numeric-semantics/1"):
            entry = registered.get(contract)
            self.assertIsNotNone(entry, f"contract not registered: {contract}")
            self.assertEqual(entry["status"], "DRAFT")
            self.assertEqual(entry["rights_clearance"], "NOT_RECORDED")


if __name__ == "__main__":
    unittest.main()