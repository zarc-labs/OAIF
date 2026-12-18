# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Drive the stateful-service governed communication review pair in both language implementations."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.governed_communication_model import compatible, open_channel, begin, settle, close, publish

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/governed-communication-review-01"
TRACK = ROOT / "test-vectors/d05-service-lifecycle-v1.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def call(channel, spec):
    method, args = spec["method"], spec["args"]
    if method == "begin":
        return begin(channel, args["request_id"], args["deadline"])
    if method == "settle":
        return settle(channel, args["request_id"], args["kind"], args["time"])
    if method == "close":
        return close(channel)
    if method == "publish":
        return publish(channel, args["sequence"], args["value"])
    raise AssertionError(method)


class GovernedCommunicationReviewTests(unittest.TestCase):
    def test_review_vectors_python(self):
        fixture = load(BASE / "vectors.json")
        expected = {"channels": len(fixture["channels"]),
                    "steps": sum(len(c["steps"]) for c in fixture["channels"]),
                    "compatibilityCases": len(fixture["compatibility"])}
        refusals = {"INVALID", "DUPLICATE_REQUEST", "LIFECYCLE_VIOLATION", "UNKNOWN_REQUEST",
                    "NOT_DUE", "DEADLINE_EXCEEDED", "MODE_NOT_GOVERNED", "DUPLICATE_PUBLICATION"}
        for case in fixture["compatibility"]:
            self.assertEqual(compatible(case["left"], case["right"]), case["expected"], case["id"])
        for case in fixture["channels"]:
            channel = open_channel(case["contract"], case["mode"])
            for step in case["steps"]:
                before = copy.deepcopy(channel)
                got = call(channel, step["call"])
                self.assertEqual(got, step["expected"], case["id"])
                if got["status"] in refusals:
                    self.assertEqual(channel, before, case["id"])
        run = subprocess.run(["node", str(ROOT / "metamodel/check_governed_communication_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_track_vectors_python(self):
        fixture = load(TRACK)
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        self.assertEqual(fixture["contract"], "draft.oaif.d05-governed-communication/1")
        terminal = [c for c in fixture["channels"]
                    if any(s["expected"]["status"] == "LIFECYCLE_VIOLATION" for s in c["steps"])]
        self.assertTrue(terminal, "mandatory terminal-state lifecycle violation vector missing")
        from metamodel.governed_communication_model import verify
        counts = verify(fixture)
        self.assertEqual(counts["channels"], len(fixture["channels"]))
        self.assertEqual(counts["steps"], sum(len(c["steps"]) for c in fixture["channels"]))
        self.assertEqual(counts["compatibilityCases"], len(fixture["compatibility"]))

    def test_close_is_terminal_in_both_directions(self):
        channel = open_channel({"id": "contract.a", "revision": "1.0.0"}, "request-response")
        self.assertEqual(begin(channel, "r1", 5), {"status": "OK"})
        self.assertEqual(close(channel), {"status": "OK"})
        self.assertEqual(begin(channel, "r2", 5), {"status": "LIFECYCLE_VIOLATION"})
        self.assertEqual(settle(channel, "r1", "complete", 1), {"status": "LIFECYCLE_VIOLATION"})
        self.assertEqual(close(channel), {"status": "LIFECYCLE_VIOLATION"})
        self.assertEqual(compatible({"id": "contract.a", "revision": "1.0.0"},
                                    {"id": "contract.a", "revision": "1.0.1"}), "INCOMPATIBLE_REVISION")

    def test_model_scope_and_requirements(self):
        model = load(BASE / "model.json")
        candidates = load(ROOT / "requirements/draft-increment-01/candidates.json")
        self.assertEqual(model["status"], "REVIEW_ONLY")
        self.assertIs(model["normative_admission"], False)
        self.assertLessEqual(set(model["requirements"]), {r["id"] for r in candidates["records"]})
        self.assertEqual(model["gap"], "G11")
        self.assertEqual(model["source_commit"], "8b700b63491f097409cd7e05661aab4b0918aabe")


if __name__ == "__main__":
    unittest.main()