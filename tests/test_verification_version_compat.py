# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle version-compatibility harness tests.

The harness's expectations live in ``test-vectors/d08-version-compat-v1.json``,
not in Python. This module checks that they still do, that the exported matrices
are the ones the harness runs, and that the clause-derived boundary cases hold.
Review-only: no expectation here is a normative statement.
"""
import json
from pathlib import Path
import unittest

from conformance.verification_version_compat import (
    COMPATIBILITY_CASES, FIXTURE_INVENTORY, ENVELOPE_PROBES,
    NEGOTIATION_PROBES, OBSERVATION_PROBES, ORACLE_PROVENANCE,
    VECTORS_RELATIVE, VERSION_DOMAIN_CASES, run_all)

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "test-vectors/d08-version-compat-v1.json"


class VersionCompatMatrixTests(unittest.TestCase):
    def test_all_probes_match_declared_matrix(self):
        report = run_all()
        self.assertEqual(report["findings"], 0)
        self.assertEqual(report["status_summary"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["probes_total"],
                         len(OBSERVATION_PROBES) + len(ENVELOPE_PROBES)
                         + len(NEGOTIATION_PROBES) + len(COMPATIBILITY_CASES)
                         + len(VERSION_DOMAIN_CASES) + len(FIXTURE_INVENTORY))

    def test_report_is_deterministic(self):
        first = run_all()
        second = run_all()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))

    def test_declared_expectations_are_explicit(self):
        # Every probe carries an explicit expected outcome (no implicit truth).
        for probe, _major, _minor, expected in OBSERVATION_PROBES:
            self.assertIsInstance(expected, bool)
        for probe, _revision, expected in ENVELOPE_PROBES:
            self.assertIsInstance(expected, bool)
        for probe, _left, _right, expected in NEGOTIATION_PROBES:
            self.assertIsInstance(expected, list)
            self.assertEqual(len(expected), 2)

    def test_expectations_are_externalized_to_a_registered_vector_file(self):
        # OAIF-C13: an external implementer must be able to execute this
        # category without reading Python. Nothing the harness asserts may be
        # hardcoded in the module.
        self.assertTrue(VECTORS.is_file(), f"{VECTORS_RELATIVE} is missing")
        document = json.loads(VECTORS.read_text(encoding="utf-8"))
        self.assertEqual(document["format"], "oaif.d08-version-compat-vectors/1")
        self.assertEqual(document["status"], "REVIEW_ONLY")
        self.assertIs(document["normative_admission"], False)
        self.assertEqual(run_all()["expectation_source"], VECTORS_RELATIVE)
        self.assertEqual(len(document["observation_probes"]), len(OBSERVATION_PROBES))
        self.assertEqual(len(document["envelope_probes"]), len(ENVELOPE_PROBES))
        self.assertEqual(len(document["negotiation_probes"]), len(NEGOTIATION_PROBES))
        self.assertEqual({k: v for k, v in document["fixture_inventory"].items()},
                         {k: [a, b] for k, (a, b) in FIXTURE_INVENTORY.items()})
        # No Python literal may restate a probe id: if one reappears in the
        # module, the matrix is being hardcoded again instead of read from the
        # registered vector file, and an external implementer cannot run it.
        source = (ROOT / "conformance/verification_version_compat.py").read_text(encoding="utf-8")
        for row in document["observation_probes"] + document["envelope_probes"] \
                + document["negotiation_probes"]:
            self.assertNotIn(row["id"], source,
                             f"probe {row['id']} is hardcoded in the harness again")

    def test_matrix_is_declared_a_review_expectation_not_a_standard(self):
        report = run_all()
        self.assertEqual(report["expectation_kind"], "REVIEW_EXPECTATION_NOT_A_STANDARD")
        provenance = report["oracle_provenance"]
        self.assertEqual(provenance["schema"], "oaif.vector-provenance/1")
        self.assertEqual(provenance["derivation"], "SPECIFICATION_CLAUSE")
        self.assertEqual(provenance["author"], "DELEGATED_AGENT")
        self.assertEqual(provenance["independent_signoff"], "NOT_RECORDED")
        self.assertTrue(provenance["clause"])
        self.assertTrue(provenance["reference"])
        for family in ("observation", "envelope", "negotiation", "compatibility-boundary",
                       "version-domain", "fixture-inventory"):
            self.assertIn(family, provenance["per_family"],
                          f"{family} carries no recorded derivation")
            entry = provenance["per_family"][family]
            self.assertIn(entry["derivation"],
                          {"SPECIFICATION_CLAUSE", "AUTHORITATIVE_REFERENCE",
                           "HAND_COMPUTED", "IMPLEMENTATION_CAPTURED"})
            self.assertTrue(entry["method"].strip())

    def test_observation_pins_major_one_minor_zero(self):
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "observation"}
        self.assertTrue(rows["supported-major-1-minor-0"]["match"])
        self.assertTrue(rows["unsupported-minor-7-draft-pins-minor-0"]["match"])
        self.assertTrue(rows["unsupported-major-0"]["match"])

    def test_envelope_pins_exact_revision(self):
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "envelope"}
        self.assertTrue(rows["pinned-revision-1.0.0"]["match"])
        for probe in ("patch-drift-1.0.1", "minor-drift-1.1.0", "future-major-2.0.0"):
            self.assertTrue(rows[probe]["match"])
            self.assertFalse(rows[probe]["actual"])

    def test_fixture_inventory_covers_pinned_vectors(self):
        from pathlib import Path
        directory = Path(__file__).resolve().parents[1] / "test-vectors"
        found = sorted(p.name for p in directory.glob("draft-*.json"))
        self.assertEqual(found, sorted(FIXTURE_INVENTORY))

    # --- OAIF-M05: the compatibility contract is now stated, not implied ------
    def test_compatibility_boundary_cases_cover_every_enforced_rule(self):
        clauses = {case["clause"] for case in COMPATIBILITY_CASES}
        for clause in ("OAIF-CL-VDM-001", "OAIF-CL-VDM-003", "OAIF-CL-VDM-005",
                       "OAIF-CL-VDM-006", "OAIF-CL-VDM-007", "OAIF-CL-VDM-008",
                       "OAIF-CL-VDM-009", "OAIF-CL-VDM-010"):
            self.assertIn(clause, clauses,
                          f"no boundary case exercises {clause} any more")
        ids = {case["id"] for case in COMPATIBILITY_CASES}
        for required in ("pair-bound-accepted", "pair-major-over-bound",
                         "duplicate-revision-pair", "missing-endpoint-key",
                         "extra-endpoint-key", "required-not-subset-of-offered",
                         "pair-vs-triple-arity"):
            self.assertIn(required, ids, f"{required} boundary case was dropped")

    def test_numeric_tiebreak_is_not_lexicographic(self):
        # The profile used to say "lexicographically greatest". Both evaluators
        # take the numeric maximum, so the vector must pin the numeric answer.
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "compatibility-boundary"}
        for probe in ("numeric-tiebreak-not-lexical", "numeric-tiebreak-major-dominates"):
            self.assertTrue(rows[probe]["match"], f"{probe} regressed")
        self.assertEqual(rows["numeric-tiebreak-not-lexical"]["expected"][1]["revision"],
                         [1, 10])
        self.assertEqual(rows["numeric-tiebreak-major-dominates"]["expected"][1]["revision"],
                         [10, 0])

    def test_single_version_domain_holds_across_both_evaluators(self):
        # OAIF-M04: the contradiction was that two evaluators disagreed on
        # 1.0.70000, 1.0.65536 and 9999999999.0.0. Both must now reject them.
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "version-domain"}
        self.assertEqual(len(rows), len(VERSION_DOMAIN_CASES))
        for probe in ("triple-patch-over", "triple-six-digit", "triple-ten-digit"):
            self.assertIn(probe, rows)
            self.assertTrue(rows[probe]["match"], f"{probe} no longer agrees")
            self.assertEqual(rows[probe]["actual"], [None, None],
                             f"{probe} is accepted by at least one evaluator again")
        for probe in ("triple-at-ceiling", "triple-zero"):
            self.assertTrue(rows[probe]["match"], f"{probe} in-domain value rejected")
            self.assertNotEqual(rows[probe]["actual"], [None, None])

    def test_boundary_cases_are_clause_derived_not_captured(self):
        for case in COMPATIBILITY_CASES + VERSION_DOMAIN_CASES:
            with self.subTest(case=case["id"]):
                self.assertEqual(case["derivation"], "SPECIFICATION_CLAUSE")
                self.assertTrue(case["method"].strip())
                self.assertRegex(case["clause"], r"^OAIF-CL-VDM-\d{3}$")

    def test_provenance_records_the_two_language_pair_as_one_campaign(self):
        independence = json.loads((ROOT / "idl/version-domain-v1.json")
                                  .read_text(encoding="utf-8"))["implementation_independence"]
        self.assertEqual(independence["status"], "NOT_INDEPENDENT")
        self.assertEqual(independence["finding"], "OAIF-C08")
        pairs = {tuple(sorted(p["paths"])) for p in independence["pairs"]}
        self.assertIn(("conformance/stateful.mjs", "conformance/stateful.py"), pairs)


if __name__ == "__main__":
    unittest.main()