# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Run the unchanged shared synthetic communication fixture in Python."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from metamodel.communication_review import subscription, pub_step, begin, rpc_step, discover

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "metamodel/communication-review-01/vectors.json").read_text(encoding="utf-8"))


class CommunicationPythonReviewTests(unittest.TestCase):
    def test_subscriptions(self):
        for case in F["subscriptions"]:
            state = subscription(case["capacity"])
            for index, step in enumerate(case["steps"]):
                with self.subTest(case=case["id"], step=index):
                    before, action = deepcopy(state), deepcopy(step["action"])
                    result = pub_step(state, action)
                    self.assertEqual(result, step["expected"])
                    self.assertEqual(state, before)
                    self.assertEqual(action, step["action"])
                    if result["status"] not in ("OK", "ENQUEUED", "TAKEN"):
                        self.assertIs(result["next"], state)
                    state = result["next"]

    def test_requests(self):
        for case in F["requests"]:
            state = begin(*case["initial"])
            for index, step in enumerate(case["steps"]):
                with self.subTest(case=case["id"], step=index):
                    before, action = deepcopy(state), deepcopy(step["action"])
                    result = rpc_step(state, action)
                    self.assertEqual(result, step["expected"])
                    self.assertEqual(state, before)
                    self.assertEqual(action, step["action"])
                    if result["status"] != "OK":
                        self.assertIs(result["next"], state)
                    state = result["next"]

    def test_discovery(self):
        for case in F["discovery"]:
            with self.subTest(case=case["id"]):
                before = deepcopy(case)
                self.assertEqual(discover(case["rows"], case["query"]), case["expected"])
                self.assertEqual(case, before)

    def test_invalid_initialization(self):
        for case in F["invalidInitializations"]:
            with self.subTest(case=case["id"]), self.assertRaises((ValueError, TypeError)):
                if case["kind"] == "subscription":
                    subscription(case["input"])
                else:
                    begin(*case["input"])

    def test_unsigned_boundary_and_boolean_refusal(self):
        state = pub_step(subscription(1), {"kind": "open"})["next"]
        self.assertEqual(pub_step(state, {"kind": "publish", "sequence": (1 << 53)-1})["status"], "ENQUEUED")
        for value in (True, -1, 1 << 53, float("inf"), 1.5):
            result = pub_step(state, {"kind": "publish", "sequence": value})
            self.assertEqual(result["status"], "INVALID")
            self.assertIs(result["next"], state)
