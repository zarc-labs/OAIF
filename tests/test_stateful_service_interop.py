# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exercise the two separately implemented stateful-service local interop participants.

Both conformance gates, the unchanged interoperability campaign, direct negative
cases against each participant, and both peer-relay directions are covered.
Local stdio subprocess fixtures only: no network services, no external
infrastructure. Review-only; no product execution or independent qualification.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from conformance.check_stateful_service import NODE_PARTICIPANT, PYTHON_PARTICIPANT, ROOT, run_case

PY = sys.executable
NODE = "node"
ENV = {**os.environ, "PYTHON": PY}


def gate(command):
    run = subprocess.run(command, cwd=ROOT, check=True, capture_output=True,
                         text=True, timeout=600, env=ENV)
    report = json.loads(run.stdout)
    return report


def negative_case():
    """Mandatory negative vectors as a direct conversation per participant."""
    return {
        "id": "mandatory-negatives",
        "frames": [
            {"method": "register", "params": {"service": "svc.a", "contract": "contract.a",
                                              "revision": "1.0.0", "available": True, "dependencies": []},
             "expect": {"result": {"status": "REGISTERED"}}},
            # unknown service id
            {"method": "invoke", "params": {"service": "svc.unknown", "request_id": "r0",
                                            "time": 0, "deadline": 5},
             "expect": {"error": "UNKNOWN_SERVICE"}},
            # dependency unavailable
            {"method": "register", "params": {"service": "svc.b", "contract": "contract.a",
                                              "revision": "1.0.0", "available": True,
                                              "dependencies": ["svc.missing"]},
             "expect": {"result": {"status": "REGISTERED"}}},
            {"method": "start", "params": {"service": "svc.b"}, "expect": {"result": {"status": "RUNNING"}}},
            {"method": "invoke", "params": {"service": "svc.b", "request_id": "r1",
                                            "time": 0, "deadline": 5},
             "expect": {"error": "DEPENDENCY_UNAVAILABLE"}},
            # duplicate publication
            {"method": "subscribe", "params": {"topic": "t1", "subscriber": "sub.a"},
             "expect": {"result": {"status": "SUBSCRIBED"}}},
            {"method": "publish", "params": {"topic": "t1", "sequence": 0, "value": 1},
             "expect": {"result": {"status": "PUBLISHED"}}},
            {"method": "publish", "params": {"topic": "t1", "sequence": 0, "value": 2},
             "expect": {"error": "DUPLICATE_PUBLICATION"}},
            # lifecycle violation after terminal state
            {"method": "start", "params": {"service": "svc.a"}, "expect": {"result": {"status": "RUNNING"}}},
            {"method": "stop", "params": {"service": "svc.a"}, "expect": {"result": {"status": "STOPPED"}}},
            {"method": "invoke", "params": {"service": "svc.a", "request_id": "r2",
                                            "time": 0, "deadline": 5},
             "expect": {"error": "LIFECYCLE_VIOLATION"}},
            {"method": "stop", "params": {"service": "svc.a"}, "expect": {"error": "LIFECYCLE_VIOLATION"}},
            # governed deadline and duplicate request
            {"method": "invoke", "params": {"service": "svc.b", "request_id": "r3",
                                            "time": 9, "deadline": 5},
             "expect": {"error": "DEADLINE_EXCEEDED"}},
        ],
    }


class D05InteropTests(unittest.TestCase):
    def test_node_conformance_gate_passes(self):
        report = gate([NODE, str(ROOT / "conformance/check_stateful_service.mjs")])
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["product_execution"], "NOT RUN")
        self.assertEqual(report["interop"]["phases"],
                         ["direct-python-host", "relay-node-host-to-python-peer"])
        self.assertEqual(report["interop"]["cases"], 12)
        self.assertEqual(report["interop"]["frames"], 82)

    def test_python_conformance_gate_passes(self):
        report = gate([PY, "-m", "conformance.check_stateful_service"])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["interop"]["phases"],
                         ["direct-node-host", "relay-python-host-to-node-peer"])
        self.assertEqual(report["interop"]["cases"], 12)
        self.assertEqual(report["interop"]["frames"], 82)

    def test_interop_campaign_still_passes_unchanged(self):
        run = subprocess.run([PY, "-m", "conformance.interop_campaign"], cwd=ROOT, check=True,
                             capture_output=True, text=True, timeout=300)
        self.assertIn("Review interoperability checks passed: 22", run.stdout)

    def test_both_participants_refuse_mandatory_negative_vectors(self):
        for label, command in (("python", [PY, str(PYTHON_PARTICIPANT)]),
                               ("node", [NODE, str(NODE_PARTICIPANT)])):
            with self.subTest(participant=label):
                result = run_case(command, negative_case())
                self.assertEqual(result["frames"], 13)

    def test_peer_relay_exchanges_identity(self):
        for host, peer, expected in ((NODE_PARTICIPANT, PYTHON_PARTICIPANT, "python"),
                                     (PYTHON_PARTICIPANT, NODE_PARTICIPANT, "node")):
            command = ([PY, str(host), "--peer", str(peer)] if host == PYTHON_PARTICIPANT
                       else [NODE, str(host), "--peer", str(peer)])
            case = {"id": "handshake-" + expected,
                    "frames": [{"method": "describe", "params": {},
                                "expect": {"result": {"protocol": "oaif.d05-interop/1",
                                                     "participant": expected}}}]}
            self.assertEqual(run_case(command, case, env=ENV)["frames"], 1)

    def test_scenario_covers_mandatory_negatives(self):
        scenario = json.loads((ROOT / "test-vectors/d05-interop-scenario-v1.json").read_text(encoding="utf-8"))
        self.assertEqual(scenario["status"], "REVIEW_ONLY")
        ids = {case["id"] for case in scenario["cases"]}
        self.assertLessEqual({"dependency-unavailable", "lifecycle-terminal",
                              "request-governance", "pubsub-governed"}, ids)
        errors = {frame["expect"]["error"] for case in scenario["cases"] for frame in case["frames"]
                  if "error" in frame["expect"]}
        self.assertLessEqual({"UNKNOWN_SERVICE", "DEPENDENCY_UNAVAILABLE",
                              "DUPLICATE_PUBLICATION", "LIFECYCLE_VIOLATION"}, errors)


if __name__ == "__main__":
    unittest.main()