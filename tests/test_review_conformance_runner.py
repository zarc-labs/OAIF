import json
from pathlib import Path
import tempfile
import unittest
from conformance.run_review import ROOT, inventory, read_file, run_command, verify_execution


class ReviewConformanceRunnerTests(unittest.TestCase):
    def test_registry_inventory(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C028 (see conformance/verification_disposition.py).
        digests, contracts = inventory(ROOT)
        self.assertIn("draft.oaif.observation/1", contracts)
        self.assertEqual(len(contracts), len(set(contracts)))
        self.assertIn("registry/draft-interfaces.json", digests)
        self.assertTrue(all(len(v) == 64 for v in digests.values()))

    def test_reject_outside_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_file(Path(directory), "../not-allowed")

    def test_missing_tool_is_not_pass(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C028 (see conformance/verification_disposition.py).
        result = run_command("missing", ["oaif-review-no-such-tool-1763"])
        self.assertEqual(result["status"], "NOT_COMPLETED")

    def test_registered_runner_requires_complete_success_summary(self):
        base = {"name": "py-observation", "status": "PASS", "exit_code": 0, "stdout": "", "stderr": "Ran 1 test in 0.1s\n\nOK\n"}
        self.assertEqual(verify_execution(dict(base), {})["status"], "PASS")
        for output in ("Ran 1 test in 0.1s", "Ran 0 tests in 0.1s\nOK\n",
                       "Ran 1 test in 0.1s\nFAILED (failures=1)\n",
                       "Ran 1 test in 0.1s\nOK (skipped=1)\n",
                       "Ran 1 test in 0.1s\nRan 1 test in 0.1s\nOK\n",
                       "prefix Ran 1 test in 0.1s\nOK\n",
                       "Ran 1 test in 0.1s\nFAILED (failures=1)\nOK\n"):
            with self.subTest(output=output):
                self.assertEqual(verify_execution({**base, "stderr": output}, {})["status"], "FAIL")
        for code in (False, 1, None):
            with self.subTest(code=code):
                self.assertEqual(verify_execution({**base, "exit_code": code}, {})["status"], "FAIL")
