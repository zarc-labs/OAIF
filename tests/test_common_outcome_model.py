# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Shared outcome catalogue and existing Python operation checks."""
import json
from pathlib import Path
import subprocess
import unittest

from conformance.common_outcomes import Outcomes
from conformance.numeric import scale
from conformance.binary32 import convert
from conformance.governed_service import create, request
from conformance.stateful import anchor, project
from conformance.measurement import counter_delta

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


MODEL = read("idl/draft-common-outcome-model-v1.json")
FIXTURE = read("test-vectors/draft-common-outcome-model-v1.json")


class CommonOutcomeModelTests(unittest.TestCase):
    def setUp(self):
        self.engine = Outcomes(MODEL)

    def test_javascript_campaign(self):
        completed = subprocess.run(
            ["node", str(ROOT / "conformance/check-common-outcomes.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        report = json.loads(completed.stdout)
        self.assertEqual(report["explicit_vectors"], len(FIXTURE["vectors"]))
        self.assertEqual(report["source_status_rows"], sum(len(o["rows"]) for o in MODEL["operations"]))
        self.assertEqual(report["evidence_cases"], 4 * report["source_status_rows"])

    def test_python_shared_vectors(self):
        for v in FIXTURE["vectors"]:
            with self.subTest(case=v["id"]):
                actual = self.engine.classify(v["operation"], v["local"], v["context"])
                self.assertEqual(actual["local"], v["local"])
                self.assertEqual(actual["context"], v["context"])
                for key, value in v["expected"].items():
                    self.assertEqual(actual[key], value)

    def test_python_catalogue_and_evidence(self):
        for op in MODEL["operations"]:
            for row in op["rows"]:
                actual = self.engine.classify(op["id"], row["local"])
                self.assertEqual(actual["source"], MODEL["sources"][op["source"]])
                for key, value in row.items():
                    self.assertEqual(actual[key], value)
                for present in (False, True):
                    for changed in (False, True):
                        expected = present == (row["result"] == "required") and (row["effect"] == "may-change" or not changed)
                        self.assertEqual(self.engine.check_evidence(op["id"], row["local"], {
                            "result_present": present, "state_changed": changed}), expected)

    def test_python_invalid_inputs(self):
        for operation, status in (("missing", "OK"), ("numeric.scale", "LOST"), ("types.admit", 0), ("types.admit", "false")):
            with self.assertRaises(ValueError):
                self.engine.classify(operation, status)
        with self.assertRaises(ValueError):
            self.engine.classify("numeric.scale", "OK", None)
        with self.assertRaises(ValueError):
            self.engine.classify("numeric.scale", "OK", {"causes": [{"operation": "numeric.scale", "local": "LOST"}]})
        with self.assertRaises(ValueError):
            self.engine.check_evidence("numeric.scale", "OK", {"result_present": 1, "state_changed": False})

    def test_existing_numeric(self):
        for args in ((1, 1, 1), (1, 1, 0), (2147483647, 2, 1)):
            status, value = scale(*args)
            self.assertTrue(self.engine.check_evidence("numeric.scale", status, {
                "result_present": value is not None, "state_changed": False}))
        for vector in read("test-vectors/draft-binary32-v1.json")["vectors"]:
            status, value = convert(vector["bits"])
            self.assertEqual((status, value), (vector["status"], vector["value"]))
            self.assertTrue(self.engine.check_evidence("binary32.convert", status, {
                "result_present": value is not None, "state_changed": False}))

    def test_existing_service_and_cancellation(self):
        for vector in read("test-vectors/draft-governed-service-v1.json")["vectors"]:
            registry = create("config.a", vector["descriptors"])
            for step in vector["steps"]:
                old = registry
                registry, status = request(registry, *step["input"])
                self.assertEqual(status, step["expected"])
                self.assertTrue(self.engine.check_evidence("governed-service.request", status, {
                    "result_present": False, "state_changed": old != registry}))
                if status != "OK":
                    self.assertIs(registry, old)
        registry = create("config.a", [{"id": "a", "dependencies": [], "deadline_ms": 2}])
        registry, status = request(registry, "config.a", "a", "STARTING", 0, 1, True)
        self.assertEqual(status, "OK")
        registry, status = request(registry, "config.a", "a", "STOPPED", 1, 2, True)
        self.assertEqual(status, "OK")
        self.assertEqual(dict(registry.states)["a"], "STOPPED")
        self.assertEqual(self.engine.classify("governed-service.request", status)["decision"], "accepted")

    def test_existing_clock_and_measurement(self):
        state = anchor("clock.a", "epoch.a", 0, 100, 10, 5, 1000, 15, 20)
        for time, source_lost, expected in ((0, False, "SYNCHRONIZED"), (6, False, "HOLDOVER"), (21, True, "LOST"), (-1, False, "INVALID")):
            old = state
            state, (status, stamp, uncertainty) = project(state, time, source_lost)
            self.assertEqual(status, expected)
            self.assertTrue(self.engine.check_evidence("clock.project", status, {
                "result_present": stamp is not None and uncertainty is not None, "state_changed": old != state}))
        for vector in read("test-vectors/draft-resource-measurement-v1.json")["delta"]:
            status, value = counter_delta(vector["before"], vector["after"])
            self.assertEqual([status, value], vector["expected"])
            self.assertTrue(self.engine.check_evidence("measurement.counter-delta", status, {
                "result_present": value is not None, "state_changed": False}))


if __name__ == "__main__":
    unittest.main()
