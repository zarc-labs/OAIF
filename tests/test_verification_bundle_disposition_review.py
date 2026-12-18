# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle verification-disposition review document regression tests.

Recomputes the disposition of every one of the 90 candidate requirements
from the read-only candidates.json + review-evidence-index.json via
conformance/verification_disposition.py and checks the committed review document
against the computation, so the document can never silently drift.

The executable-test class is bound to evidence, not to a method string: every
``executable-test`` row must carry at least one ``file#Class.method`` citation
whose case body literally names the requirement ID. These tests also lock the
documented binding counts to the computation, so claiming more bindings than
exist fails here.
"""
import re
import unittest
from pathlib import Path

from conformance.verification_disposition import (BOUND, CANDIDATES, CASE_BINDINGS, DISPOSITIONS,
                                         INDEX, SUPPLEMENTS, UNBOUND, UNBOUND_NOTES,
                                         binding_summary, compute_all, load_inputs, summary,
                                         validate_binding)

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/verification-bundle-disposition-review.md"


def parse_table(text):
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| OAIF-REQ-"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 8, line
        requirement = cells[0]
        assert requirement not in rows, f"duplicate row: {requirement}"
        rows[requirement] = cells
    return rows


class DispositionDocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOCUMENT.read_text(encoding="utf-8")
        cls.results = compute_all(ROOT)
        cls.rows = parse_table(cls.text)

    def test_document_covers_every_candidate_exactly_once(self):
        self.assertEqual(len(self.results), 90)
        self.assertEqual(sorted(self.rows), sorted(self.results))

    def test_every_row_matches_the_computation(self):
        for requirement, computed in self.results.items():
            with self.subTest(requirement=requirement):
                cells = self.rows[requirement]
                self.assertEqual(cells[1], computed["domain"])
                self.assertEqual(cells[2], computed["method"])
                self.assertEqual(cells[3], computed["indexed_disposition"])
                self.assertEqual(cells[4], computed["disposition"])
                self.assertEqual(
                    cells[5], ", ".join(computed["references"]))
                supplements = ", ".join(computed["supplements"]) or "-"
                self.assertEqual(cells[6], supplements)

    def test_dispositions_are_from_the_declared_set(self):
        for requirement, cells in self.rows.items():
            self.assertIn(cells[4], DISPOSITIONS)

    def test_summary_counts_match(self):
        counts = summary(self.results)
        self.assertEqual(sum(counts.values()), 90)
        for name in DISPOSITIONS:
            pattern = re.compile(r"\| " + re.escape(name) + r" \| (\d+) \|")
            match = pattern.search(self.text)
            self.assertIsNotNone(match, name)
            self.assertEqual(int(match.group(1)), counts[name])

    def test_referenced_paths_exist_in_the_repository(self):
        for requirement, computed in self.results.items():
            for reference in computed["references"] + computed["supplements"]:
                if reference.startswith(CANDIDATES + "#"):
                    self.assertTrue(reference.endswith(requirement))
                    continue
                self.assertTrue((ROOT / reference).is_file(),
                                f"{requirement}: {reference}")

    def test_unlinked_requirements_get_deliberate_analysis_dispositions(self):
        import json
        index = json.loads((ROOT / INDEX).read_text(encoding="utf-8"))
        unlinked = sorted(row["requirement"] for row in index["rows"]
                          if not row.get("related_tests"))
        self.assertEqual(unlinked, ["OAIF-REQ-C051", "OAIF-REQ-C052",
                                    "OAIF-REQ-C053", "OAIF-REQ-C054",
                                    "OAIF-REQ-C069", "OAIF-REQ-C070",
                                    "OAIF-REQ-C071"])
        for requirement in unlinked:
            self.assertEqual(self.results[requirement]["disposition"], "analysis")
            self.assertEqual(self.results[requirement]["indexed_disposition"],
                             "RESEARCH_LEAD_ONLY")

    def test_external_gates_stay_owner_gated(self):
        gates = [requirement for requirement, row in self.results.items()
                 if row["disposition"] == "external-gate"]
        self.assertEqual(sorted(gates), ["OAIF-REQ-C029", "OAIF-REQ-C032",
                                         "OAIF-REQ-C033", "OAIF-REQ-C034",
                                         "OAIF-REQ-C035", "OAIF-REQ-C050",
                                         "OAIF-REQ-C056"])

    def test_inputs_are_read_only_and_present(self):
        self.assertTrue((ROOT / CANDIDATES).is_file())
        self.assertTrue((ROOT / INDEX).is_file())

    def test_supplement_map_only_cites_d08_or_existing_artifacts(self):
        for requirement, paths in SUPPLEMENTS.items():
            self.assertIn(requirement, self.results)
            for path in paths:
                self.assertTrue((ROOT / path).is_file(), path)


class ObligationBindingTests(unittest.TestCase):
    """executable-test is only reachable through a validated case citation."""

    @classmethod
    def setUpClass(cls):
        cls.results = compute_all(ROOT)
        cls.binding = binding_summary(cls.results)
        cls.text = DOCUMENT.read_text(encoding="utf-8")

    def test_executable_test_never_exceeds_validated_bindings(self):
        self.assertEqual(self.binding["executable_test_unbound"], 0)
        self.assertLessEqual(self.binding["executable_test"], self.binding["bound"])
        for requirement, row in self.results.items():
            if row["disposition"] == "executable-test":
                with self.subTest(requirement=requirement):
                    self.assertEqual(row["binding"], BOUND)
                    self.assertTrue(row["bindings"])
                    self.assertNotIn(requirement, UNBOUND_NOTES)

    def test_bound_rows_cite_a_case_identifier_not_just_a_file(self):
        for requirement, cites in CASE_BINDINGS.items():
            with self.subTest(requirement=requirement):
                self.assertTrue(cites, requirement)
                for cite in cites:
                    self.assertIn("#", cite, f"{requirement}: {cite} cites no case")
                    self.assertTrue(cite.split("#", 1)[1].split(".")[-1].startswith("test"),
                                    f"{requirement}: {cite} is not a test case")

    def test_every_declared_binding_revalidates_against_the_tree(self):
        failures = []
        for requirement, cites in CASE_BINDINGS.items():
            for cite in cites:
                ok, reason = validate_binding(ROOT, requirement, cite)
                if not ok:
                    failures.append(f"{requirement} {cite}: {reason}")
        self.assertEqual(failures, [])

    def test_documented_binding_counts_match_the_computation(self):
        expected = {
            "Candidate requirements": 90,
            "Requirements with a validated case binding (`BOUND`)": self.binding["bound"],
            "Requirements with no validated case binding (`UNBOUND`)": self.binding["unbound"],
            "`executable-test` dispositions": self.binding["executable_test"],
            "`executable-test` dispositions WITHOUT a validated binding": 0,
            "Test-case citations declared as bindings": self.binding["cases_cited"],
            "Distinct test cases cited as bindings": self.binding["cases_cited_distinct"],
        }
        for label, value in expected.items():
            pattern = re.compile(r"\| " + re.escape(label) + r" \| (\d+) \|")
            match = pattern.search(self.text)
            with self.subTest(label=label):
                self.assertIsNotNone(match, label)
                self.assertEqual(int(match.group(1)), value)

    def test_unbound_rows_state_a_blocking_scope(self):
        for requirement, row in self.results.items():
            if row["binding"] == UNBOUND and row["disposition"] not in ("external-gate",):
                with self.subTest(requirement=requirement):
                    self.assertTrue(row["note"], requirement)
                    self.assertRegex(row["note"],
                                     r"NO_EXECUTING_CASE|DESIGN_REVIEW_ONLY|BINDING_FAILED|"
                                     r"research-lead gated")

    def test_no_override_promotes_a_requirement_without_a_binding(self):
        # The hand-written OAIF-REQ-C030 promotion is gone; C030 is executable-test
        # only because a case in the tree now names it.
        self.assertEqual(self.results["OAIF-REQ-C030"]["disposition"], "executable-test")
        self.assertEqual(self.results["OAIF-REQ-C030"]["binding"], BOUND)
        self.assertTrue(all(row["disposition"] != "executable-test"
                            or row["binding"] == BOUND for row in self.results.values()))


class BindingRefusalTests(unittest.TestCase):
    """The binding gate must actually refuse, not merely accept the declared set."""

    @classmethod
    def setUpClass(cls):
        cls.results = compute_all(ROOT)
        cls.binding = binding_summary(cls.results)
        cls.records_in = load_inputs(ROOT)[1]

    def test_cited_case_that_does_not_exist_is_refused(self):
        ok, reason = validate_binding(ROOT, "OAIF-REQ-C002",
                                      "tests/test_review_metamodel.py#NoSuchCaseAtAll")
        self.assertFalse(ok)
        self.assertIn("case absent", reason)

    def test_cited_case_in_absent_file_is_refused(self):
        ok, reason = validate_binding(ROOT, "OAIF-REQ-C002",
                                      "tests/test_no_such_review_file.py#NoTests.test_gone")
        self.assertFalse(ok)
        self.assertIn("cited test file absent", reason)

    def test_citation_without_a_case_identifier_is_refused(self):
        # A bare filename is exactly the old self-confirming claim shape.
        ok, reason = validate_binding(ROOT, "OAIF-REQ-C002", "tests/test_review_metamodel.py")
        self.assertFalse(ok)
        self.assertIn("names no case identifier", reason)

    def test_existing_case_that_does_not_name_the_requirement_is_refused(self):
        # The case is real and is a test; it simply executes another obligation.
        ok, reason = validate_binding(ROOT, "OAIF-REQ-C999",
                                      "tests/test_review_metamodel.py#ReviewMetamodelTests.test_valid")
        self.assertFalse(ok)
        self.assertIn("does not state OAIF-REQ-C999", reason)

    def test_non_test_function_is_not_an_executing_case(self):
        ok, reason = validate_binding(ROOT, "OAIF-REQ-C030",
                                      "tests/test_verification_bundle.py#head_revision")
        self.assertFalse(ok)
        self.assertNotEqual(reason, "")

    def test_unbound_requirement_never_reaches_executable_test(self):
        # A requirement no case in the tree names cannot be promoted by any route.
        unclaimed = [r for r in self.results if r not in CASE_BINDINGS]
        self.assertTrue(unclaimed)
        for requirement in unclaimed:
            with self.subTest(requirement=requirement):
                self.assertEqual(self.results[requirement]["binding"], UNBOUND)
                self.assertNotEqual(self.results[requirement]["disposition"], "executable-test")
                self.assertRegex(self.results[requirement]["note"],
                                 r"NO_EXECUTING_CASE|DESIGN_REVIEW_ONLY")

    def test_method_string_contains_test_is_not_sufficient_evidence(self):
        # This is the retired heuristic: 63 rows once claimed executable-test because
        # the candidate's free-text method happened to contain "test". Rows that still
        # say "test" but name no executing case must be reported below that class.
        demoted = [r for r in sorted(self.records_in)
                   if "test" in self.records_in[r]["method"]
                   and self.results[r]["disposition"] != "executable-test"]
        self.assertTrue(demoted, "the substring heuristic would still promote every row")
        for requirement in demoted:
            with self.subTest(requirement=requirement):
                row = self.results[requirement]
                self.assertNotEqual(row["disposition"], "executable-test")
                self.assertIn(row["disposition"], ("review", "analysis", "external-gate"))

    def test_no_promotion_override_exists(self):
        import conformance.verification_disposition as module
        self.assertFalse(hasattr(module, "OVERRIDES"))
        self.assertNotIn("OAIF-REQ-C030", UNBOUND_NOTES)
        # C030 keeps its class only while its bindings keep validating against the tree.
        for cite in CASE_BINDINGS["OAIF-REQ-C030"]:
            self.assertTrue(validate_binding(ROOT, "OAIF-REQ-C030", cite)[0], cite)

    def test_binding_counts_are_reported_not_assumed(self):
        # The measured numbers must be internally consistent with the row set.
        self.assertEqual(self.binding["bound"] + self.binding["unbound"],
                         self.binding["requirements"])
        self.assertEqual(self.binding["executable_test_unbound"], 0)
        self.assertLess(self.binding["executable_test"], self.binding["requirements"])


if __name__ == "__main__":
    unittest.main()