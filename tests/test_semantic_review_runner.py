# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check supplemental campaign result interpretation without inventing evidence."""
from pathlib import Path
import unittest

from conformance.run_semantic_review import SUITES, assess_execution

ROOT = Path(__file__).resolve().parents[1]


class SemanticReviewRunnerTests(unittest.TestCase):
    def test_existing_suites_are_distinct(self):
        self.assertEqual(len(SUITES), len(set(SUITES.values())))
        self.assertGreaterEqual(len(SUITES), 19)
        self.assertTrue(all((ROOT / "tests" / p).is_file() for p in SUITES.values()))

    def test_nonempty_execution_required(self):
        result = {"status": "PASS", "exit_code": 0, "stdout": "",
                  "stderr": "Ran 3 tests in 0.1s\n\nOK\n"}
        self.assertEqual(assess_execution(result)["tests_executed"], 3)
        for text in ("", "Ran 0 tests in 0.0s\nOK\n",
                     "Ran 1 test in 0.1s\nFAILED\n",
                     "Ran 1 test in 0.1s\nRan 1 test in 0.1s\nOK\n"):
            with self.subTest(text=text):
                self.assertEqual(assess_execution({**result, "stderr": text})["status"], "FAIL")

    def test_failure_remains_failure(self):
        for status in ("FAIL", "NOT_COMPLETED"):
            result = {"status": status}
            self.assertEqual(assess_execution(result), result)
