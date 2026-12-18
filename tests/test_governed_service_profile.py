import json
from pathlib import Path
import unittest
from conformance.governed_service import create, request

FIXTURE = json.loads((Path(__file__).resolve().parents[1] / "test-vectors/draft-governed-service-v1.json").read_text())


class GovernedServiceTests(unittest.TestCase):
    def test_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C019, OAIF-REQ-C020, OAIF-REQ-C084 (see conformance/verification_disposition.py).
        for case in FIXTURE["vectors"]:
            registry = create("config.a", case["descriptors"])
            for step in case["steps"]:
                old = registry
                registry, outcome = request(registry, *step["input"])
                self.assertEqual(outcome, step["expected"])
                self.assertEqual(dict(registry.states), step["states"])
                if outcome != "OK":
                    self.assertIs(registry, old)
            self.assertEqual(len(registry.events), case["events"])

    def test_config_immutable(self):
        descriptors = [{"id":"a","dependencies":[],"deadline_ms":2}]
        registry = create("config.a", descriptors)
        descriptors[0]["deadline_ms"] = 100
        self.assertEqual(request(registry,"config.a","a","STARTING",0,3,True)[1], "DEADLINE")
