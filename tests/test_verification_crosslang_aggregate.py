# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle cross-language aggregator logic tests (no toolchain execution here;
the aggregator CLI is a separate gate run)."""
import json
from pathlib import Path
import unittest

from conformance.verification_crosslang_aggregate import (CHECKS, DEPENDENCIES, TOOLS,
                                                 aggregate, binary32_count,
                                                 golden_total, verify)

ROOT = Path(__file__).resolve().parents[1]


class CheckDeclarationTests(unittest.TestCase):
    def test_languages_are_covered(self):
        languages = {language for language, _cmd, _src, _mk in CHECKS.values()}
        self.assertEqual(languages, {"python", "javascript", "c11"})

    def test_every_referenced_vector_source_exists(self):
        for name, (_language, _command, sources, _markers) in CHECKS.items():
            with self.subTest(check=name):
                self.assertTrue(sources)
                for source in sources:
                    self.assertTrue((ROOT / source).is_file(), source)

    def test_no_duplicate_vector_ownership(self):
        # The aggregator must reference shared vectors, never re-declare them.
        for name, (_language, _command, sources, _markers) in CHECKS.items():
            with self.subTest(check=name):
                for source in sources:
                    self.assertTrue(source.startswith("test-vectors/"))

    def test_golden_total_matches_files(self):
        total = 0
        for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
            total += len(json.loads(path.read_text(encoding="utf-8"))["vectors"])
        self.assertEqual(golden_total(), total)
        self.assertGreater(total, 0)

    def test_tool_and_dependency_declarations_reference_known_checks(self):
        for name in TOOLS:
            self.assertIn(name, CHECKS)
        for name, modules in DEPENDENCIES.items():
            self.assertIn(name, CHECKS)
            self.assertTrue(modules)


class VerifyEvidenceTests(unittest.TestCase):
    def test_unittest_evidence_accepted(self):
        result = {"name": "py-numeric", "status": "PASS", "exit_code": 0,
                  "stdout": ".....\nRan 12 tests in 0.500s\n\nOK\n", "stderr": ""}
        verified = verify("py-numeric", dict(result))
        self.assertEqual(verified["status"], "PASS")
        self.assertEqual(verified["evidence"]["tests_executed"], 12)

    def test_unittest_evidence_rejected_when_missing(self):
        result = {"name": "py-numeric", "status": "PASS", "exit_code": 0,
                  "stdout": "no summary here", "stderr": ""}
        verified = verify("py-numeric", dict(result))
        self.assertEqual(verified["status"], "FAIL")

    def test_line_marker_count_must_match_fixture(self):
        prefix = "Binary32 JavaScript vectors passed: "
        count = binary32_count()
        good = {"name": "js-binary32", "status": "PASS", "exit_code": 0,
                "stdout": prefix + str(count) + "\n", "stderr": ""}
        bad = {"name": "js-binary32", "status": "PASS", "exit_code": 0,
               "stdout": prefix + "3\n", "stderr": ""}
        self.assertEqual(verify("js-binary32", dict(good))["status"], "PASS")
        self.assertEqual(verify("js-binary32", dict(bad))["status"], "FAIL")

    def test_failed_process_is_not_verified_as_pass(self):
        result = {"name": "js-observation", "status": "FAIL", "exit_code": 1,
                  "detail": "exit code 1", "stdout": "", "stderr": ""}
        verified = verify("js-observation", dict(result))
        self.assertEqual(verified["status"], "FAIL")


class AggregateStructureTests(unittest.TestCase):
    def test_empty_selection_is_pass_and_deterministic(self):
        first = aggregate([])
        second = aggregate([])
        self.assertEqual(first["status_summary"], "PASS")
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["normative_admission"], False)


if __name__ == "__main__":
    unittest.main()