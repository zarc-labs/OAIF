# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Programme D track observation-stream review vectors for the envelope provenance/restart/clock extension.

Review-only, draft, non-normative. Digests are syntactic only; no
authentication, trust, pin comparison or physical qualification claim.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from conformance.observation_extensions import CHAIN_MAX, CONTRACT, REVISION, VALUE_MAX, admit

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "test-vectors" / "d04-observation-provenance-v1.json"


def load_vectors():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["vectors"]


class ObservationExtensionVectorTests(unittest.TestCase):
    def test_fixture_is_review_only(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        self.assertIs(fixture["normative_admission"], False)
        self.assertEqual(fixture["contract"], CONTRACT)
        self.assertGreater(len(fixture["vectors"]), 0)
        ids = [row["id"] for row in fixture["vectors"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_python_vectors(self):
        for row in load_vectors():
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["record"])
                actual = admit(row["record"])
                self.assertEqual(actual, row["expected"])
                self.assertEqual(row["record"], before)

    def test_python_companion_checker(self):
        run = subprocess.run(
            [sys.executable, "-m", "conformance.check_observation_stream"],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        self.assertIn("observation-stream envelope extension review vectors passed: " + str(len(load_vectors())),
                      run.stdout)

    def test_js_conformance_checker(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance" / "check_observation_stream.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertIn("observation-stream envelope extension review vectors passed: " + str(len(load_vectors())),
                      run.stdout)


class ObservationExtensionNegativeTests(unittest.TestCase):
    def outcomes(self):
        return {row["id"]: row["expected"] for row in load_vectors()}

    def test_provenance_chain_violations_are_refused(self):
        outcomes = self.outcomes()
        self.assertEqual(outcomes["provenance-cycle-root-repeat"],
                         {"status": "REFUSED", "outcome": "PROVENANCE_CYCLE"})
        self.assertEqual(outcomes["provenance-cycle-duplicate-links"],
                         {"status": "REFUSED", "outcome": "PROVENANCE_CYCLE"})
        self.assertEqual(outcomes["provenance-malformed-digest"],
                         {"status": "REFUSED", "outcome": "PROVENANCE_MALFORMED"})
        self.assertEqual(outcomes["chain-too-long"],
                         {"status": "REFUSED", "outcome": "PROVENANCE_MALFORMED"})

    def test_restart_and_clock_annotation_violations_are_refused(self):
        outcomes = self.outcomes()
        self.assertEqual(outcomes["restart-same-epoch"],
                         {"status": "REFUSED", "outcome": "RESTART_EPOCH_MISMATCH"})
        self.assertEqual(outcomes["synchronized-missing-uncertainty"],
                         {"status": "REFUSED", "outcome": "INVALID_CLOCK_ANNOTATION"})
        self.assertEqual(outcomes["local-with-uncertainty"],
                         {"status": "REFUSED", "outcome": "INVALID_CLOCK_ANNOTATION"})

    def test_value_presence_rules_are_refused(self):
        outcomes = self.outcomes()
        for vector_id in ("unavailable-with-value", "available-without-value", "available-with-lost-clock"):
            with self.subTest(id=vector_id):
                self.assertEqual(outcomes[vector_id], {"status": "REFUSED", "outcome": "INVALID_VALUE"})

    def test_module_constants_match_scope(self):
        self.assertEqual(CONTRACT, "draft.oaif.observation-envelope-extension/1")
        self.assertEqual(REVISION, "1.0.0")
        self.assertEqual(VALUE_MAX, 1_000_000)
        self.assertEqual(CHAIN_MAX, 16)

    def test_refusal_does_not_mutate(self):
        for row in load_vectors():
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["record"])
                admit(row["record"])
                self.assertEqual(row["record"], before)


if __name__ == "__main__":
    unittest.main()