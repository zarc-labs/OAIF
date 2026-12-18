import json
from pathlib import Path
import unittest
from conformance.stateful import anchor, project, begin_sequence, observe, service_registry, transition, negotiate, MAX

ROOT = Path(__file__).resolve().parents[1]


class StatefulProfileTests(unittest.TestCase):
    def test_clock_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C014, OAIF-REQ-C015, OAIF-REQ-C083 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["clock"]:
            with self.subTest(case=case["id"]):
                clock = anchor(*case["anchor"])
                for step in case["steps"]:
                    clock, result = project(clock, *step["input"])
                    self.assertEqual(list(result), step["expected"])

    def test_invalid_anchor(self):
        for args in (("d","e",0,0,1,2,0,2,10),
                     ("d","e",0,0,2,1,0,0,10),
                     ("d","e",0,0,2,1,1000001,2,10)):
            with self.assertRaises(ValueError):
                anchor(*args)

    def test_sequence_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C017, OAIF-REQ-C018, OAIF-REQ-C084 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        observation = json.loads((ROOT / "test-vectors/draft-observation-v1.json").read_text())["vectors"][0]["record"]
        for case in fixture["sequence"]:
            with self.subTest(case=case["id"]):
                state = begin_sequence(observation["producer"], observation["epoch"], observation["clock_domain"])
                for step in case["steps"]:
                    before = state
                    state, result = observe(state, dict(observation, **step["changes"]))
                    self.assertEqual(result, step["expected"])
                    if result != "OK":
                        self.assertEqual(state, before)

    def test_service_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C020 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["service"]:
            with self.subTest(case=case["id"]):
                deps = case["dependencies"]
                states = service_registry(deps)
                for step in case["steps"]:
                    previous = dict(states)
                    states, result = transition(deps, states, *step["input"])
                    self.assertEqual(result, step["expected"])
                    self.assertEqual(states, step["states"])
                    if result != "OK":
                        self.assertEqual(states, previous)

    def test_invalid_graphs(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C020 (see conformance/verification_disposition.py).
        for deps in ({"a":["a"]}, {"a":["b"]}, {"a":["b"],"b":["a"]}, {"a":[],"b":["a","a"]}):
            with self.assertRaises(ValueError):
                service_registry(deps)

    def test_negotiation_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C021 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["compatibility"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(list(negotiate(case["left"], case["right"])), case["expected"])
