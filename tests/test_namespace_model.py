# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""D02 namespace and identifier review model checks; review-only, no admission."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.d02_namespace_model import replay

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/d02-namespace-review-01"


class D02NamespaceModelTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))

    def test_python_vectors(self):
        rows = self.fixture["vectors"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["input"])
                actual = replay(row["input"])
                self.assertEqual(actual, row["expected"])
                self.assertEqual(row["input"], before)

    def test_node_vectors(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_d02_namespace_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout),
                         {"vectors": self.model["fixture_count"],
                          "steps": self.model["event_count"]})

    def test_conformance_validator(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance/check_d02_namespace_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["scope"], "REVIEW_ONLY")

    def test_review_scope_and_pins(self):
        self.assertEqual(self.model["status"], "REVIEW_ONLY")
        self.assertIs(self.model["normative_admission"], False)
        self.assertEqual(self.model["evidence_state"], "NOT_VERIFIED")
        self.assertIs(self.fixture["normative_admission"], False)
        rows = self.fixture["vectors"]
        self.assertEqual(self.model["fixture_count"], len(rows))
        self.assertEqual(self.model["event_count"],
                         sum(len(r["expected"].get("steps", [])) for r in rows))
        idl = json.loads((ROOT / "idl/draft-namespace-model-v1.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(idl["format"], "oaif.namespace-model-review/1")
        self.assertIs(idl["normative_admission"], False)

    def test_python_negative_cases(self):
        self.assertEqual(replay({"events": "nope"}), {"status": "INVALID"})
        self.assertEqual(replay({"events": [], "extra": 1}), {"status": "INVALID"})
        self.assertEqual(
            replay({"events": [{"kind": "declare", "namespace": "a" * 65}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        self.assertEqual(
            replay({"events": [{"kind": "define", "namespace": "ns",
                                "identifier": "x", "revision": 1,
                                "body": "x" * 257}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        self.assertEqual(
            replay({"events": [{"kind": "define", "namespace": "ns",
                                "identifier": "x", "revision": 0,
                                "body": "b"}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        self.assertEqual(
            replay({"events": [{"kind": "define", "namespace": "ns",
                                "identifier": "x", "revision": 1,
                                "body": "line\nbreak"}]}),
            {"status": "OK", "steps": [{"status": "INVALID"}]})
        many = {"events": [{"kind": "declare", "namespace": "ns"}] * 129}
        self.assertEqual(replay(many), {"status": "INVALID"})

    def test_namespace_isolation(self):
        query = {"events": [
            {"kind": "declare", "namespace": "ns.one"},
            {"kind": "declare", "namespace": "ns.two"},
            {"kind": "define", "namespace": "ns.one", "identifier": "same",
             "revision": 1, "body": "one body"},
            {"kind": "define", "namespace": "ns.two", "identifier": "same",
             "revision": 1, "body": "two body"},
            {"kind": "resolve", "namespace": "ns.one", "identifier": "same"},
            {"kind": "resolve", "namespace": "ns.two", "identifier": "same"},
        ]}
        actual = replay(query)
        self.assertEqual(actual["steps"][4]["value"],
                         {"revision": 1, "body": "one body"})
        self.assertEqual(actual["steps"][5]["value"],
                         {"revision": 1, "body": "two body"})


if __name__ == "__main__":
    unittest.main()