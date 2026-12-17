# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Shared branching service fixtures against existing review implementations."""
import json
from pathlib import Path
import subprocess
import unittest

from conformance.governed_service import create, request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/branching-service-review-01"


def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


def snapshot(registry):
    return {"states": dict(registry.states), "completed": registry.completed,
            "events": [{"service": s, "start": a, "completion": b,
                        "changes": [list(x) for x in c]}
                       for s, a, b, c in registry.events]}


def effective(descriptors, states):
    # Test-only transitive projection of READY through mandatory dependencies.
    ready = set()
    for _ in descriptors:
        for d in descriptors:
            if states[d["id"]] == "READY" and set(d["dependencies"]) <= ready:
                ready.add(d["id"])
    return sorted(ready)


class BranchingServiceReviewTests(unittest.TestCase):
    def test_python_traces(self):
        f = load("vectors.json")
        for trace in f["traces"]:
            registry = create("config.a", trace["descriptors"])
            for step in trace["steps"]:
                with self.subTest(trace=trace["id"], step=step["id"]):
                    old = registry
                    before = snapshot(old)
                    r = step["request"]
                    registry, outcome = request(old, r["configuration"], r["service"],
                                                r["target"], r["start"], r["completion"],
                                                r["preconditions"])
                    self.assertEqual(outcome, step["status"])
                    self.assertEqual(snapshot(registry), step["expected"])
                    self.assertEqual(snapshot(old), before)
                    if outcome != "OK":
                        self.assertIs(registry, old)
                    self.assertEqual(effective(trace["descriptors"], dict(registry.states)),
                                     step["effective_ready"])
        for graph in f["invalid_graphs"]:
            with self.subTest(graph=graph["id"]):
                with self.assertRaises(ValueError):
                    create("config.a", graph["descriptors"])
        for s in f["readiness_snapshots"]:
            self.assertEqual(effective(f["traces"][0]["descriptors"], s["states"]),
                             s["effective_ready"])

    def test_node_traces(self):
        result = subprocess.run(
            ["node", str(ROOT / "metamodel/check_branching_service_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(result.stdout), load("model.json")["counts"])

    def test_scope_and_pins(self):
        m, f = load("model.json"), load("vectors.json")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["evidence_state"], "NOT_VERIFIED")
        self.assertEqual(m["counts"], {"traces": len(f["traces"]),
            "steps": sum(len(t["steps"]) for t in f["traces"]),
            "invalid_graphs": len(f["invalid_graphs"]),
            "readiness_snapshots": len(f["readiness_snapshots"])})
        for pin in m["sources"]:
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"])
