# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Regression checks for review evidence consistency, not source authentication."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from governance.review_execution import validate_report


class ReviewExecutionTests(TestCase):
    def setUp(self):
        self.coverage = {"draft.test/1": {"revision": "1.0.0", "vectors": ["case"],
                         "checks": ["py-observation"], "independent_review": "NOT_RECORDED"}}
        self.hashes = {"registry": "a" * 64}
        self.revision = "b" * 40
        result = {"name": "py-observation", "status": "PASS", "exit_code": 0,
                  "stdout": "", "stderr": "Ran 1 test in 0.1s\n\nOK\n", "tests_executed": 1}
        self.report = {"schema": "oaif.draft-conformance-report/2",
                       "source_commit": self.revision, "execution_source": "EXACT_COMMIT_ARCHIVE",
                       "fixture_and_specification_sha256": self.hashes, "contracts": sorted(self.coverage),
                       "scope": "REVIEW_ONLY", "normative_admission": False,
                       "tracked_worktree_dirty": False, "independent_qualification": "NOT RUN",
                       "coverage": deepcopy(self.coverage), "results": [result],
                       "environment": {"tools": [{"name": n, "status": "PASS", "exit_code": 0,
                                                   "stdout": "version", "stderr": ""}
                                                  for n in ("node", "cc", "c++")]}, "status": "PASS"}
        self.report["coverage"]["draft.test/1"]["status"] = "PASS"

    def check(self, report):
        with patch("governance.review_execution.COMMANDS", {"py-observation": []}):
            return validate_report(report, self.revision, self.hashes, self.coverage)

    def test_consistent_review(self):
        self.assertEqual(self.check(self.report), {"draft.test/1": "PASS"})

    def test_missing_duplicate_or_unknown_check(self):
        for rows in ([], self.report["results"] * 2, [{**self.report["results"][0], "name": "other"}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.check({**self.report, "results": rows})

    def test_false_pass(self):
        for changed in ({"exit_code": 1}, {"exit_code": False}, {"stderr": "Ran 0 tests"},
                        {"tests_executed": 2}, {"status": "FAIL"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.check({**self.report, "results": [{**self.report["results"][0], **changed}]})

    def test_tool_failure_and_missing_tool(self):
        for tools in (self.report["environment"]["tools"][:-1],
                      [{**x, "status": "NOT_COMPLETED"} if x["name"] == "cc" else x
                       for x in self.report["environment"]["tools"]]):
            with self.subTest(tools=tools), self.assertRaises(ValueError):
                self.check({**self.report, "environment": {"tools": tools}})

    def test_honest_failure_is_reported(self):
        report = deepcopy(self.report)
        report["results"][0]["status"] = "FAIL"
        report["coverage"]["draft.test/1"]["status"] = "FAIL"
        report["status"] = "FAIL"
        self.assertEqual(self.check(report), {"draft.test/1": "FAIL"})

    def test_claimed_independence_or_wrong_overall_outcome_refused(self):
        for changed in ({"independent_qualification": "PASS"}, {"status": "FAIL"},
                        {"tracked_worktree_dirty": True}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.check({**self.report, **changed})
