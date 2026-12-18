# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle golden-vector regression tests: schema, coverage and execution."""
import json
from pathlib import Path
import tempfile
import unittest

from conformance.verification_golden_runner import (DERIVATIONS, FORMAT, KINDS, ORACLE_CLASS,
                                                   evaluate, load_vector_file, run_all)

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


class GoldenVectorProvenanceGateTests(unittest.TestCase):
    """The runner must refuse a vector file whose oracle is undeclared or dishonest."""

    @classmethod
    def setUpClass(cls):
        cls.paths = sorted((ROOT / "test-vectors").glob("d08-golden-*.json"))
        cls.docs = {path: json.loads(path.read_text(encoding="utf-8")) for path in cls.paths}

    def rewritten(self, mutate, index=0):
        """Write one mutated copy to a temp file and run the real loader gate on it."""
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "d08-golden-mutated-v1.json"
            doc = json.loads(self.paths[index].read_text(encoding="utf-8"))
            mutate(doc)
            target.write_text(json.dumps(doc), encoding="utf-8")
            return load_vector_file(target)

    def test_every_d08_file_declares_provenance(self):
        for path, doc in self.docs.items():
            with self.subTest(file=path.name):
                block = doc["oracle_provenance"]
                self.assertEqual(block["schema"], "oaif.vector-provenance/1")
                self.assertIn(block["derivation"], DERIVATIONS)
                self.assertTrue(block["clause"])
                self.assertEqual(set(block["per_case"]),
                                 {vector["id"] for vector in doc["vectors"]})

    def test_self_confirming_corpus_is_stated_not_hidden(self):
        # Truthfulness lock: every case in this corpus is implementation-captured, so
        # the runner must keep reporting the oracle class instead of a spec verdict.
        report = run_all(ROOT)
        self.assertEqual(report["oracle_class"], ORACLE_CLASS)
        self.assertEqual(report["cases_independent"], 0)
        self.assertEqual(report["cases_self_confirming"], report["vectors_total"])
        self.assertEqual(report["derivation_counts"].get("IMPLEMENTATION_CAPTURED"),
                         report["vectors_total"])
        self.assertEqual(report["independence_gate"], "NOT_REQUIRED")
        self.assertEqual(report["mutation_or_fuzz_cases"], 0)

    def test_missing_provenance_block_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.rewritten(lambda doc: doc.pop("oracle_provenance"))
        self.assertIn("no oracle_provenance", str(caught.exception))

    def test_unknown_derivation_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.rewritten(lambda doc: doc["oracle_provenance"].__setitem__(
                "derivation", "THE_AUTHOR_THINKS_SO"))
        self.assertIn("derivation must be one of", str(caught.exception))

    def test_per_case_map_must_cover_exactly_its_own_cases(self):
        with self.assertRaises(ValueError) as caught:
            self.rewritten(lambda doc: doc["oracle_provenance"]["per_case"].pop(
                sorted(doc["oracle_provenance"]["per_case"])[0]))
        self.assertIn("must cover exactly the vector ids", str(caught.exception))

    def test_blank_signoff_field_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.rewritten(lambda doc: doc["oracle_provenance"].__setitem__(
                "independent_signoff", ""))
        self.assertIn("independent_signoff must be explicit", str(caught.exception))

    def test_missing_provenance_field_is_refused(self):
        for field in ("clause", "reference", "author", "date"):
            with self.subTest(field=field), self.assertRaises(ValueError) as caught:
                self.rewritten(lambda doc, f=field: doc["oracle_provenance"].pop(f))
            self.assertIn(f"oracle_provenance.{field} is required", str(caught.exception))

    def test_declared_category_counts_must_match_the_cases(self):
        for index, path in enumerate(self.paths):
            with self.subTest(file=path.name), self.assertRaises(ValueError) as caught:
                self.rewritten(lambda doc: doc["coverage_categories"]["counts"].update(
                    positive=doc["coverage_categories"]["counts"]["positive"] + 5), index)
            self.assertIn("but", str(caught.exception))

    def test_every_category_count_is_honest_in_the_committed_files(self):
        for index in range(len(self.paths)):
            with self.subTest(index=index):
                doc = self.rewritten(lambda d: d["coverage_categories"]["counts"].update(
                    boundary=d["coverage_categories"]["counts"]["boundary"]), index)
                self.assertTrue(doc["coverage_categories"]["counts"]["positive"] > 0)

    def test_missing_coverage_categories_block_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.rewritten(lambda doc: doc.pop("coverage_categories"))
        self.assertIn("no coverage_categories", str(caught.exception))

    def test_independence_gate_refuses_the_captured_corpus(self):
        # The opt-in gate is live: while the corpus is implementation-captured it must
        # refuse every case rather than report a pass.
        for path in self.paths:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = evaluate(doc, require_independent=True)
            with self.subTest(file=path.name):
                self.assertTrue(rows)
                self.assertEqual([row for row in rows if row["pass"]], [])
                for row in rows:
                    self.assertIn("oracle not independent", row["refused"])
                    self.assertEqual(row["oracle_class"], ORACLE_CLASS)

    def test_unbound_root_reports_incomplete_not_pass(self):
        # A vector file that omits provenance makes the whole run fail, not silently pass.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "test-vectors").mkdir()
            doc = json.loads(self.paths[0].read_text(encoding="utf-8"))
            del doc["oracle_provenance"]
            (root / "test-vectors" / "d08-golden-clip-v1.json").write_text(
                json.dumps(doc), encoding="utf-8")
            with self.assertRaises(ValueError):
                run_all(root)


class CapabilityVectorProvenanceTests(unittest.TestCase):
    """The capability corpus declares provenance too, even though no runner enforces it."""

    PATH = ROOT / "metamodel/capability-review-01/vectors.json"

    def test_declared_provenance_covers_every_case(self):
        doc = json.loads(self.PATH.read_text(encoding="utf-8"))
        block = doc["oracle_provenance"]
        self.assertEqual(block["schema"], "oaif.vector-provenance/1")
        self.assertEqual(set(block["per_case"]), {row["id"] for row in doc["vectors"]})
        self.assertEqual(block["independent_signoff"], "NOT_RECORDED")
        self.assertEqual(block["derivation"], "IMPLEMENTATION_CAPTURED")
        for row in block["per_case"].values():
            self.assertTrue(row["method"].strip())

    def test_absence_of_a_category_field_is_stated(self):
        # Honest disclosure: this file has no per-case kind field, so the taxonomy is
        # advisory only. It must not be quietly upgraded to an enforced claim.
        doc = json.loads(self.PATH.read_text(encoding="utf-8"))
        block = doc["coverage_categories"]
        self.assertTrue(str(block["case_field"]).startswith("NOT_DECLARED"))
        self.assertNotIn("kind", doc["vectors"][0])
        self.assertIn("version_compat", block["classification"])


if __name__ == "__main__":
    unittest.main()