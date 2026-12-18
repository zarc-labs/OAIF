"""Review-only behavior model and existing implementation comparison."""
import json
from pathlib import Path
import subprocess
import unittest

from conformance.stateful import TRANSITIONS
from conformance.governed_service import create, request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/behavior-review-01"


class BehaviorReviewTests(unittest.TestCase):
    def test_node_fixtures(self):
        fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        expected = {
            "edgeChecks": len(fixture["edges"]),
            "serviceSteps": sum(len(t["steps"]) for t in fixture["services"]),
            "sequenceSteps": sum(len(t["steps"]) for t in fixture["sequences"]),
            "registryRefusals": len(fixture["registries"]),
        }
        run = subprocess.run(["node", str(ROOT / "metamodel/check_behavior_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_existing_transition_table(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C019 (see conformance/verification_disposition.py).
        model = json.loads((BASE / "models.json").read_text(encoding="utf-8"))
        legacy = {(a, b) for a, targets in TRANSITIONS.items() for b in targets}
        self.assertEqual({tuple(x) for x in model["service"][0]["edges"]}, legacy)
        self.assertEqual({tuple(x) for x in model["service"][1]["edges"]},
                         legacy | {("STARTING", "STOPPED")})

    def test_governed_source_behavior(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C019 (see conformance/verification_disposition.py).
        fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        for case in fixture["services"]:
            if case["model"] != 1:
                continue
            registry = create("config.a", case["descriptors"])
            for step in case["steps"]:
                old = registry
                r = step["request"]
                registry, outcome = request(registry, r["configuration"], r["service"],
                                            r["target"], r["start"], r["completion"], r["preconditions"])
                self.assertEqual(outcome, step["status"])
                self.assertEqual(dict(registry.states), step["states"])
                self.assertEqual(len(registry.events), step["events"])
                if outcome != "OK":
                    self.assertIs(registry, old)
                if "changes" in step:
                    self.assertEqual([list(c) for c in registry.events[-1][3]], step["changes"])
