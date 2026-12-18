# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Drive the stateful-service publication/subscription review pair in both language implementations."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from metamodel.publication_subscription_model import new_broker, subscribe, publish, poll, close

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/publication-subscription-review-01"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def call(broker, action):
    kind = action["kind"]
    if kind == "subscribe":
        return subscribe(broker, action["topic"], action["subscriber"])
    if kind == "publish":
        return publish(broker, action["topic"], action["sequence"], action["value"])
    if kind == "poll":
        return poll(broker, action["subscriber"])
    if kind == "close":
        return close(broker, action["subscriber"])
    raise AssertionError(kind)


class PublicationSubscriptionReviewTests(unittest.TestCase):
    def test_review_vectors_python(self):
        fixture = load(BASE / "vectors.json")
        expected = {"brokers": len(fixture["brokers"]),
                    "steps": sum(len(b["steps"]) for b in fixture["brokers"]),
                    "invalidInitializations": len(fixture["invalidInitializations"])}
        refusals = {"INVALID", "DUPLICATE_SUBSCRIPTION", "LIFECYCLE_VIOLATION",
                    "DUPLICATE_PUBLICATION", "FULL", "UNKNOWN_SUBSCRIBER", "SUBSCRIBER_CLOSED"}
        for case in fixture["brokers"]:
            broker = new_broker(case["capacity"])
            for step in case["steps"]:
                before = copy.deepcopy(broker)
                got = call(broker, step["action"])
                self.assertEqual(got, step["expected"], case["id"])
                if got["status"] in refusals:
                    self.assertEqual(broker, before, case["id"])
        for case in fixture["invalidInitializations"]:
            with self.assertRaises(ValueError, msg=case["id"]):
                new_broker(case["capacity"])
        run = subprocess.run(["node", str(ROOT / "metamodel/check_publication_subscription_review.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(run.stdout), expected)

    def test_duplicate_publication_is_refused_without_mutation(self):
        broker = new_broker(4)
        subscribe(broker, "t1", "sub.a")
        self.assertEqual(publish(broker, "t1", 0, 1), {"status": "PUBLISHED"})
        before = copy.deepcopy(broker)
        self.assertEqual(publish(broker, "t1", 0, 2), {"status": "DUPLICATE_PUBLICATION"})
        self.assertEqual(publish(broker, "t1", -1, 2), {"status": "INVALID"})
        self.assertEqual(broker, before)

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