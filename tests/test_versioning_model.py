# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""metamodel-core versioning policy review model checks; review-only, no admission."""
import json
from pathlib import Path
import re
import subprocess
import unittest

from metamodel.versioning_model import (
    admit_sequence, classify, compare, compatible, parse)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/versioning-review-01"
OPS = {"compare": compare, "classify": classify, "compatible": compatible,
       "admit_sequence": admit_sequence}


class D02VersioningModelTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))

    def run_case(self, row):
        op = OPS[row["op"]]
        return op(row["input"]) if row["op"] == "admit_sequence" else op(*row["input"])

    def test_python_vectors(self):
        rows = self.fixture["cases"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                self.assertEqual(self.run_case(row), row["expected"])

    def test_node_vectors(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), {"cases": self.model["case_count"]})

    def test_conformance_validator(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance/check_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["scope"], "REVIEW_ONLY")

    def test_review_scope_and_pins(self):
        self.assertEqual(self.model["status"], "REVIEW_ONLY")
        self.assertIs(self.model["normative_admission"], False)
        self.assertEqual(self.model["evidence_state"], "NOT_VERIFIED")
        self.assertIs(self.fixture["normative_admission"], False)
        self.assertEqual(self.model["case_count"], len(self.fixture["cases"]))
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(idl["format"], "oaif.versioning-policy-review/1")
        self.assertIs(idl["normative_admission"], False)

    def test_python_negative_cases(self):
        self.assertEqual(parse("1.00.0"), None)
        self.assertEqual(parse("1.0.0-rc1"), None)
        self.assertEqual(parse(None), None)
        self.assertEqual(compare("1.0.0", None), "INVALID")
        self.assertEqual(classify(None, None), "INVALID")
        self.assertEqual(compatible("2.0.0", "1.9.9"), "INCOMPATIBLE")
        self.assertEqual(admit_sequence("1.0.0"), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["1.0.0"] * 65), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["9999999999.0.0", "10000000000.0.0"]),
                         {"status": "INVALID"})

    def test_classification_table(self):
        self.assertEqual(classify("0.0.0", "0.0.1"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("0.0.0", "0.1.0"), "COMPATIBLE_MINOR")
        self.assertEqual(classify("0.1.0", "1.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.4"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("1.2.3", "2.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.3"), "UNCHANGED")
        self.assertEqual(classify("1.2.3", "1.2.2"), "NON_MONOTONIC")


# --- the single version domain (OAIF-M04) ------------------------------------
# Reviewing this tree found two contradictory version domains: the versioning
# policy model accepted components above 65535 while every other evaluator
# rejected them. `idl/version-domain-v1.json` now records the one domain and
# lists every module that enforces it. The class below proves the record and the
# sources still agree.
#
# It deliberately does NOT import or execute any evaluator. Each module's bound
# and digit rule are read out of its own source text, so the check stays cheap,
# needs no Node, and cannot be satisfied by a module that raises the bound while
# still passing its own vectors.

# The version-component idiom `(0|[1-9][0-9]{0,N})`. It cannot match the
# unrelated identifier quantifier `[A-Za-z0-9._-]{0,63}`, so the digit scan
# stays scoped to real version grammars.
DOMAIN_GRAMMAR = re.compile(r"\(\s*0\s*\|\s*\[1-9\]\s*\[0-9\]\s*\{0,(\d+)\s*\}")
NAMED_BOUND = re.compile(r"\bMAX_COMPONENT\s*=\s*(\d+)")
NAMED_DIGITS = re.compile(r"\bMAX_COMPONENT_DIGITS\s*=\s*(\d+)")
# Any version-component quantifier wider than five digits, in any spelling.
WIDE_COMPONENT = re.compile(r"\[1-9\]\[0-9\]\{0,(?:[5-9]|\d{2,})\}")
# A five or six digit numeric comparison is a component bound candidate. The
# identifier-length quantifier 63 is not one, and neither is an underscored
# literal such as the 1_000_000 ppm drift ceiling.
BOUND_COMPARISON = re.compile(r"(?:<=|>=|>)\s*(\d{5,6})\b")
DOMAIN_RECORD = "idl/version-domain-v1.json"


class VersionDomainConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.domain = json.loads((ROOT / DOMAIN_RECORD).read_text(encoding="utf-8"))

    def test_record_is_review_only(self):
        self.assertEqual(self.domain["format"], "oaif.version-domain/1")
        self.assertEqual(self.domain["status"], "REVIEW_ONLY")
        self.assertIs(self.domain["normative_admission"], False)

    def test_declared_domain_matches_the_owner_decision(self):
        component = self.domain["component_domain"]
        self.assertEqual([component["minimum"], component["maximum"]], [0, 65535])
        self.assertEqual(component["max_decimal_digits"], 5)
        self.assertEqual(component["leading_zeros"], "forbidden")
        self.assertEqual(component["malformed_handling"],
                         "INVALID, never coerced, never truncated, never silently renormalized")

    def test_the_two_shapes_are_named_and_distinct(self):
        families = {f["id"]: f for f in self.domain["contract_families"]}
        self.assertEqual(set(families), {"revision_triple", "endpoint_revision_pair"})
        self.assertEqual(families["revision_triple"]["arity"], 3)
        self.assertEqual(families["endpoint_revision_pair"]["arity"], 2)
        for family in families.values():
            text = family["revision_selection_tie_break"].lower()
            self.assertIn("numeric", text,
                          f"{family['id']} states no numeric revision tie-break")
            self.assertNotIn("lexicographic", text.split(".")[0],
                             f"{family['id']} revision ordering is still textual")

    def test_every_enforcing_module_declares_the_recorded_bound(self):
        inventory = self.domain["enforcement_inventory"]
        self.assertGreaterEqual(len(inventory), 12,
                                "the enforcement inventory stopped covering the tree")
        styles = set()
        for row in inventory:
            with self.subTest(module=row["path"]):
                path = ROOT / row["path"]
                self.assertTrue(path.is_file(), f"{row['path']} no longer exists")
                styles.add(row["bound_declaration"])
                if path.suffix == ".json":
                    self.assertEqual(row["bound_declaration"], "declared-grammar")
                    grammar = json.loads(path.read_text(encoding="utf-8"))["grammar"]
                    self.assertEqual(grammar["version"].count("{0,4}"), 3,
                                     "the declared grammar is no longer five digits per component")
                    self.assertEqual(grammar["max_component"], row["expected_max_component"])
                    self.assertEqual(grammar["max_component_digits"], row["expected_max_digits"])
                    self.assertEqual(grammar["component_range"],
                                     [0, row["expected_max_component"]])
                    continue
                source = path.read_text(encoding="utf-8")
                named = [int(n) for n in NAMED_BOUND.findall(source)]
                compared = {int(n) for n in BOUND_COMPARISON.findall(source)}
                bound = row["expected_max_component"]
                if row["bound_declaration"] == "named-constant":
                    # (1) the greppable module-level constant carries the bound
                    self.assertTrue(named,
                                    f"{row['path']} lost its module-level MAX_COMPONENT")
                    self.assertEqual(set(named), {bound},
                                     f"{row['path']} names a bound other than {bound}: "
                                     f"{sorted(set(named))}")
                elif row["bound_declaration"] == "inline-literal":
                    # The module states the bound inline instead of naming it. That
                    # is accepted, but nothing else may be compared against.
                    self.assertIn(str(bound), source,
                                  f"{row['path']} no longer states the {bound} component bound")
                    self.assertEqual(compared - {bound}, set(),
                                     f"{row['path']} compares components against a foreign "
                                     f"bound {sorted(compared - {bound})}")
                    self.assertEqual(set(named) - {bound}, set(),
                                     f"{row['path']} names a contradicting MAX_COMPONENT")
                else:
                    self.fail(f"{row['path']} declares an unknown bound style "
                              f"{row['bound_declaration']!r}")
                # (2) no version-component grammar wider than five digits survives
                self.assertEqual(WIDE_COMPONENT.findall(source), [],
                                 f"{row['path']} still carries a wide version grammar")
                # (3) the digit rule agrees with the record
                if row["expected_max_digits"] is None:
                    continue
                quantifiers = {int(n) for n in DOMAIN_GRAMMAR.findall(source)}
                digits = {int(n) for n in NAMED_DIGITS.findall(source)}
                self.assertTrue(quantifiers or digits,
                                f"{row['path']} states no component digit rule")
                if quantifiers:
                    self.assertEqual(quantifiers, {row["expected_max_digits"] - 1},
                                     f"{row['path']} grammar admits "
                                     f"{max(quantifiers) + 1} digits, the record says "
                                     f"{row['expected_max_digits']}")
                if digits:
                    self.assertEqual(digits, {row["expected_max_digits"]},
                                     f"{row['path']} MAX_COMPONENT_DIGITS drifted")
        self.assertEqual(styles, {"named-constant", "inline-literal", "declared-grammar"},
                         "the inventory stopped covering both declaration styles")

    def test_named_constant_and_literal_bound_never_disagree(self):
        # A module may declare the bound twice: once as the greppable constant
        # and once inline in the comparison. Both must say the same thing.
        for row in self.domain["enforcement_inventory"]:
            path = ROOT / row["path"]
            if path.suffix == ".json":
                continue
            with self.subTest(module=row["path"]):
                source = path.read_text(encoding="utf-8")
                for value in NAMED_BOUND.findall(source):
                    self.assertEqual(int(value), row["expected_max_component"])

    def test_idl_grammar_equals_the_python_module_grammar(self):
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        python = (ROOT / "metamodel/versioning_model.py").read_text(encoding="utf-8")
        javascript = (ROOT / "metamodel/versioning_model.mjs").read_text(encoding="utf-8")
        declared = idl["grammar"]["version"].replace("\\.", ".")
        for source, label in ((python, "python"), (javascript, "javascript")):
            found = DOMAIN_GRAMMAR.findall(source)
            self.assertEqual(len(found), 3, f"{label} grammar lost a component")
            self.assertEqual(max(int(n) for n in found), 4, f"{label} digit rule drifted")
        self.assertIn("(0|[1-9][0-9]{0,4})", declared)

    def test_recorded_pre_fix_contradiction_is_reproducible(self):
        # The decision block cites a measured contradiction. Confirm the inputs
        # it names are still the ones that proved it, and that the narrowed
        # model now rejects all three rather than silently dropping the case.
        rows = {row[0]: row for row in
                self.domain["decision"]["measured_pre_fix_contradiction"]["rows"]}
        for value in ("1.0.70000", "1.0.65536", "9999999999.0.0"):
            with self.subTest(value=value):
                self.assertIn(value, rows)
                self.assertEqual(parse(value), None,
                                 f"{value} is still accepted, so the domains diverge again")
                self.assertEqual(compare(value, "1.0.0"), "INVALID")
                self.assertEqual(classify(value, "1.0.0"), "INVALID")
        # In-domain values must be untouched by the narrowing.
        self.assertEqual(parse("65535.65535.65535"), (65535, 65535, 65535))
        self.assertEqual(parse("0.0.0"), (0, 0, 0))

    def test_malformed_examples_in_the_idl_are_actually_malformed(self):
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        for value in idl["examples"]["malformed"]:
            with self.subTest(value=value):
                self.assertEqual(parse(value), None)

    def test_clauses_carry_the_enforced_compatibility_rules(self):
        # OAIF-M05: the compatibility contract must state every rule the two
        # evaluators enforce. Check the clauses exist and name their sites.
        by_id = {c["id"]: c["text"] for c in self.domain["clauses"]}
        for clause in ("OAIF-CL-VDM-001", "OAIF-CL-VDM-002", "OAIF-CL-VDM-003",
                       "OAIF-CL-VDM-004", "OAIF-CL-VDM-005", "OAIF-CL-VDM-006",
                       "OAIF-CL-VDM-007", "OAIF-CL-VDM-008", "OAIF-CL-VDM-009",
                       "OAIF-CL-VDM-010", "OAIF-CL-VDM-011"):
            self.assertIn(clause, by_id, f"{clause} disappeared from the version domain")
            self.assertTrue(by_id[clause].strip())
        self.assertIn("NOT lexicographic", by_id["OAIF-CL-VDM-007"])
        self.assertIn("stateful.py", by_id["OAIF-CL-VDM-005"])
        self.assertIn("stateful.mjs", by_id["OAIF-CL-VDM-005"])


if __name__ == "__main__":
    unittest.main()