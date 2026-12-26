import unittest
from pathlib import Path

from model import decode, replay, validate

ROOT = Path(__file__).parent
KEY = "org.example.exchange@1.0.0"


class Behavior(unittest.TestCase):
    def setUp(self):
        self.bundle = decode((ROOT / "exchange.json").read_text())
        self.traces = decode((ROOT / "traces.json").read_text())
        self.machine = self.bundle["modules"][KEY]["interactions"]["cabin"]

    def test_verticals(self):
        self.assertEqual(len(self.traces), 8)
        for name, trace in self.traces.items():
            with self.subTest(name=name):
                self.assertEqual(replay(self.bundle, KEY, name, trace), "success")
                trace[-1]["value"] = None
                with self.assertRaises(ValueError):
                    replay(self.bundle, KEY, name, trace)

    def test_error_and_timeout(self):
        trace = self.traces["cabin"]
        trace[-1].update(event="reject", value="invalid")
        self.assertEqual(replay(self.bundle, KEY, "cabin", trace), "failure")
        trace[-1].update(event="expired", value=101)
        with self.assertRaisesRegex(ValueError, "E_TIME"):
            replay(self.bundle, KEY, "cabin", trace)
        trace[-1]["at_ms"] = 102
        self.assertEqual(replay(self.bundle, KEY, "cabin", trace), "timeout")

    def test_trace_order(self):
        a, b = self.traces["cabin"]
        for trace in ([a], [b], [a, a], [a, b, b], [a, dict(b, at_ms=0)],
                      [a, dict(b, at_ms=102)], [a, dict(b, role="consumer")]):
            with self.assertRaises(ValueError):
                replay(self.bundle, KEY, "cabin", trace)

    def test_shapes(self):
        for name, value in [("telemetry", []), ("telemetry", ["1"]*17),
                            ("tensor", {"model_id": "demo", "matrix": [["0"]]}),
                            ("component", {"major": True, "minor": 1, "feature": True}),
                            ("cabin", {"quality": "other", "reading": "21"})]:
            trace = self.traces[name]
            trace[-1]["value"] = value
            with self.assertRaises(ValueError):
                replay(self.bundle, KEY, name, trace)

    def test_conflict(self):
        self.machine["profiles"].append("virtual@1")
        with self.assertRaisesRegex(ValueError, "E_PROFILE"):
            validate(self.bundle)

    def test_dead_end(self):
        self.machine["terminal"].append("unused")
        with self.assertRaisesRegex(ValueError, "E_REACHABILITY"):
            validate(self.bundle)

    def test_budget(self):
        self.machine["limit"] = 1
        with self.assertRaisesRegex(ValueError, "E_BUDGET"):
            validate(self.bundle)
