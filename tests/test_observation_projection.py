"""Both language implementations consume the same explicit review fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import unittest

from conformance.observation_projection import project

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "test-vectors/review-observation-projection-v1.json").read_text())


class ObservationProjectionTests(unittest.TestCase):
    def test_python_shared_vectors(self):
        self.assertEqual(FIXTURE["status"], "REVIEW_ONLY")
        self.assertIs(FIXTURE["normative_admission"], False)
        self.assertEqual(len({v["id"] for v in FIXTURE["vectors"]}), len(FIXTURE["vectors"]))
        for vector in FIXTURE["vectors"]:
            with self.subTest(case=vector["id"]):
                before = deepcopy(vector)
                self.assertEqual(project(vector["record"], vector["context"]), vector["expected"])
                self.assertEqual(vector, before)

    def test_javascript_shared_vectors(self):
        run = subprocess.run(["node", "conformance/check-observation-projection.mjs"],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True)
        self.assertEqual(run.stdout.strip(), f"Observation projection review vectors passed: {len(FIXTURE['vectors'])}")

    def test_success_output_does_not_alias_inputs(self):
        source = deepcopy(FIXTURE["vectors"][0])
        result = project(source["record"], source["context"])
        result["context"]["stream"] = "changed"
        result["record"]["mandatory"].append("changed")
        self.assertEqual(source, FIXTURE["vectors"][0])
