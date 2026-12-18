# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Drive the stateful-service availability/dependency review pair in both language implementations."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.availability_dependency_model import new_graph, declare, set_available, effective, invoke

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/availability-dependency-review-01"
TRACK = ROOT / "test-vectors/d05-dependency-unavailability-v1.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def call(graph, spec):
    method, args = spec["method"], spec["args"]
    if method == "declare":
        return declare(graph, args["service"], args["dependencies"], args["available"])
    if method == "set_available":
        return set_available(graph, args["service"], args["available"])
    if method == "effective":
        return {"status": effective(graph, args["service"])}
    if method == "invoke":
        return invoke(graph, args["service"], args["request_id"], args["time"], args["deadline"])
    raise AssertionError(method)


class AvailabilityDependencyReviewTests(unittest.TestCase):
    def test_review_vectors_python(self):
        fixture = load(BASE / "vectors.json")
        expected = {"graphs": len(fixture["graphs"]),
                    "steps": sum(len(g["steps"]) for g in fixture["graphs"])}
        refusals = {"INVALID", "DUPLICATE_SERVICE", "UNKNOWN_SERVICE", "DUPLICATE_REQUEST",
                    "DEADLINE_EXCEEDED", "UNAVAILABLE", "DEPENDENCY_MISSING",
                    "DEPENDENCY_UNAVAILABLE", "CYCLIC_DEPENDENCY"}
        for case in fixture["graphs"]:
            graph = new_graph()
            for step in case["steps"]:
                before = copy.deepcopy(graph)
                got = call(graph, step["call"])
                self.assertEqual(got, step["expected"], case["id"])
                if got["status"] in refusals:
                    self.assertEqual(graph, before, case["id"])
        run = subprocess.run(["node", str(ROOT / "metamodel/check_availability_dependency_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_track_vectors_python(self):
        fixture = load(TRACK)
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        self.assertEqual(fixture["contract"], "draft.oaif.d05-availability-dependency/1")
        causes = set()
        for case in fixture["graphs"]:
            for step in case["steps"]:
                if step["expected"]["status"] in {"DEPENDENCY_UNAVAILABLE", "DEPENDENCY_MISSING",
                                                  "CYCLIC_DEPENDENCY", "UNAVAILABLE"}:
                    causes.add(step["expected"]["status"])
        self.assertIn("DEPENDENCY_UNAVAILABLE", causes)
        self.assertIn("DEPENDENCY_MISSING", causes)
        self.assertIn("CYCLIC_DEPENDENCY", causes)
        from metamodel.availability_dependency_model import verify
        counts = verify(fixture)
        self.assertEqual(counts["graphs"], len(fixture["graphs"]))
        self.assertEqual(counts["steps"], sum(len(g["steps"]) for g in fixture["graphs"]))

    def test_dependency_outage_propagates_without_mutation(self):
        graph = new_graph()
        declare(graph, "svc.base", [], True)
        declare(graph, "svc.top", ["svc.base"], True)
        self.assertEqual(invoke(graph, "svc.top", "r1", 0, 5),
                         {"status": "COMPLETED", "response": {"service": "svc.top", "request_id": "r1"}})
        set_available(graph, "svc.base", False)
        before = copy.deepcopy(graph)
        self.assertEqual(invoke(graph, "svc.top", "r2", 0, 5), {"status": "DEPENDENCY_UNAVAILABLE"})
        self.assertEqual(graph, before)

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