# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle golden-vector regression tests: schema, coverage and execution."""
import json
from pathlib import Path
import unittest

from conformance.verification_golden_runner import KINDS, FORMAT, evaluate, load_vector_file, run_all

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_FILES = 4
EXPECTED_TOTAL = 59


class GoldenVectorSchemaTests(unittest.TestCase):
    def test_four_d08_files_present(self):
        paths = sorted((ROOT / "test-vectors").glob("d08-golden-*.json"))
        self.assertEqual(len(paths), EXPECTED_FILES)

    def test_every_file_covers_positive_negative_and_boundary(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C073 (see conformance/verification_disposition.py).
        for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
            with self.subTest(file=path.name):
                doc = load_vector_file(path)
                kinds = {vector["kind"] for vector in doc["vectors"]}
                self.assertEqual(kinds, set(KINDS))
                for requirement in doc["requirements"]:
                    self.assertRegex(requirement, r"^OAIF-REQ-C[0-9]{3}$")

    def test_reference_vectors_exist_and_are_review_only(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C082 (see conformance/verification_disposition.py).
        for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
            doc = load_vector_file(path)
            self.assertTrue(doc["reference_vectors"])
            for reference in doc["reference_vectors"]:
                target = ROOT / reference
                self.assertTrue(target.is_file(), reference)
                fixture = json.loads(target.read_text(encoding="utf-8"))
                self.assertEqual(fixture["status"], "REVIEW_ONLY")

    def test_no_mutation_of_vectors(self):
        for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
            doc = load_vector_file(path)
            before = json.dumps(doc, sort_keys=True)
            evaluate(doc)
            self.assertEqual(json.dumps(doc, sort_keys=True), before)


class GoldenRunnerExecutionTests(unittest.TestCase):
    def test_runner_passes_on_all_vectors(self):
        report = run_all(ROOT)
        self.assertEqual(report["vectors_total"], EXPECTED_TOTAL)
        self.assertEqual(report["vectors_failed"], 0)
        self.assertEqual(report["status_summary"], "PASS")
        self.assertEqual(report["normative_admission"], False)
        for row in report["files"]:
            self.assertGreater(row["vectors"], 0)
            self.assertEqual(row["failed"], 0, row["path"])

    def test_report_is_deterministic(self):
        first = run_all(ROOT)
        second = run_all(ROOT)
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))


if __name__ == "__main__":
    unittest.main()