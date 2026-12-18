# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Programme D track observation-stream review vectors for the epoch/restart/sequence/clock-domain model.

Review-only, draft, non-normative. No durable store, trusted epoch allocator,
clock authority or physical qualification is claimed.
"""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.epoch_model import CONTRACT, admit

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "test-vectors" / "d04-epoch-stream-v1.json"


def load_vectors():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["vectors"]


class EpochModelVectorTests(unittest.TestCase):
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
                before = copy.deepcopy(row["document"])
                actual = admit(row["document"])
                self.assertEqual(actual, row["expected"])
                self.assertEqual(row["document"], before)

    def test_js_metamodel_checker(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel" / "check_epoch_model.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), {"vectors": len(load_vectors())})

    def test_js_conformance_checker(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance" / "check_observation_stream.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertIn("observation-stream stream review vectors passed: " + str(len(load_vectors())), run.stdout)


class EpochModelMandatoryNegativeTests(unittest.TestCase):
    """The brief mandates refusal of unknown clock domains, duplicate sequence
    ids and post-restart epoch violations, with explicit outcomes."""

    def outcomes(self):
        return {row["id"]: row["expected"] for row in load_vectors()}

    def test_unknown_clock_domain_is_refused(self):
        outcome = self.outcomes()["unknown-clock-domain"]
        self.assertEqual(outcome, {"status": "REFUSED", "outcome": "UNKNOWN_CLOCK_DOMAIN"})

    def test_duplicate_sequence_ids_are_refused(self):
        outcome = self.outcomes()["duplicate-sequence-id"]
        self.assertEqual(outcome, {"status": "REFUSED", "outcome": "DUPLICATE_SEQUENCE_ID"})

    def test_post_restart_epoch_violations_are_refused(self):
        outcomes = self.outcomes()
        self.assertEqual(outcomes["restart-epoch-mismatch"],
                         {"status": "REFUSED", "outcome": "RESTART_EPOCH_MISMATCH"})
        self.assertEqual(outcomes["epoch-regression-after-restart"],
                         {"status": "REFUSED", "outcome": "EPOCH_REGRESSION"})

    def test_continuity_and_annotation_outcomes_are_explicit(self):
        outcomes = self.outcomes()
        for vector_id, outcome in (
                ("sequence-gap", "SEQUENCE_GAP"),
                ("sequence-regression", "SEQUENCE_REGRESSION"),
                ("sequence-not-initial", "SEQUENCE_NOT_INITIAL"),
                ("first-epoch-mismatch", "FIRST_EPOCH_MISMATCH"),
                ("unannotated-epoch-transition", "UNANNOTATED_EPOCH_TRANSITION"),
                ("restart-without-predecessor", "RESTART_WITHOUT_PREDECESSOR"),
                ("restart-same-epoch", "RESTART_SAME_EPOCH"),
                ("timestamp-regression", "TIMESTAMP_REGRESSION"),
                ("synchronized-missing-uncertainty", "INVALID_CLOCK_ANNOTATION"),
                ("local-with-uncertainty", "INVALID_CLOCK_ANNOTATION"),
                ("lost-with-timestamp", "INVALID_CLOCK_ANNOTATION"),
                ("empty-records", "INVALID_DOCUMENT"),
                ("empty-clock-domains", "INVALID_DOCUMENT"),
                ("duplicate-clock-domains", "INVALID_DOCUMENT"),
                ("non-identifier-epoch", "INVALID_DOCUMENT")):
            with self.subTest(id=vector_id):
                self.assertEqual(outcomes[vector_id], {"status": "REFUSED", "outcome": outcome})

    def test_cross_domain_timestamps_are_not_compared(self):
        outcomes = self.outcomes()
        self.assertEqual(outcomes["valid-cross-domain-order-not-compared"],
                         {"status": "ACCEPTED", "record_count": 3})
        self.assertEqual(outcomes["duplicate-sequence-across-epochs-allowed"],
                         {"status": "ACCEPTED", "record_count": 3})

    def test_refusal_does_not_mutate(self):
        for row in load_vectors():
            with self.subTest(id=row["id"]):
                before = copy.deepcopy(row["document"])
                admit(row["document"])
                self.assertEqual(row["document"], before)


if __name__ == "__main__":
    unittest.main()