# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Recompute requirement -> conformance-case traceability and ratchet it (Wave 1 residue).

Candidate requirements exist in ``requirements/draft-increment-01/candidates.json`` and a
per-requirement trace inventory exists in ``review-trace-reconciliation-029.json``, but the
link from a requirement to an *executable conformance case* is thin: at the baseline most rows
carry no conformance case link at all and every row still records ``verification: NOT_VERIFIED``.
Wave 1 measured this as PARTIAL and left it open.

This module turns that into a number, then protects the number:

* the metric definitions live in ``governance/requirement-testcase-traceability.json`` and
  every value is recomputed here from the register's own measurement sources -- this file
  contains no requirement count of its own, so improving traceability needs no test edit;
* a coverage metric fails only when it drops below its recorded floor and the gap metric only
  when it grows past its recorded ceiling, so the gate cannot be satisfied by deleting
  requirements and cannot rot quietly as links are dropped;
* ``test_positive_control_a_regression_and_a_fabricated_floor_both_fail`` plants an
  unsupported floor, a grown gap and a decorative metric to prove the ratchet fires, and
  ``validate`` rejects a floor the tree cannot support, which is how a register would
  otherwise turn a measurement into an unverified claim.

A link count is not verification. Nothing here asserts normative admission, process capability,
or that any linked case actually discharges its requirement.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = "governance/requirement-testcase-traceability.json"
DIRECTIONS = {"must_not_regress", "must_not_grow", "informational"}
METRIC_IDS = {"conformance_case_linked", "repository_test_linked", "case_link_absent",
              "verification_open"}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def source_by_role(register, role):
    return next(s for s in register["measurement_sources"] if s["role"] == role)


def requirement_ids(register):
    source = source_by_role(register, "requirement_denominator")
    return [row[source["key"]] for row in load(source["path"])[source["collection"]]]


def trace_index(register):
    source = source_by_role(register, "per_requirement_links")
    rows = {row[source["key"]]: row for row in load(source["path"])[source["collection"]]}
    return rows, source["path"]


def roots_of(links):
    return {link["path"].split("/")[0] for link in links}


def measure(register):
    """Recompute every metric from the sources: (metric_id -> value, denominator, rows)."""
    ids = requirement_ids(register)
    rows, _ = trace_index(register)
    fields = register["link_fields"]
    case_fields = fields["conformance_case_fields"]
    test_fields = fields["executed_test_fields"]
    conformance_roots = set(fields["conformance_roots"])
    test_roots = set(fields["test_roots"])

    def linked(rid, link_fields, allowed_roots):
        row = rows.get(rid) or {}
        return any(roots_of(row.get(field, [])) & allowed_roots for field in link_fields)

    def case_links(rid):
        row = rows.get(rid) or {}
        return any(row.get(field, []) for field in case_fields)

    values = {}
    for metric in register["metrics"]:
        identifier = metric["id"]
        if identifier == "conformance_case_linked":
            values[identifier] = sum(1 for rid in ids if linked(rid, case_fields, conformance_roots))
        elif identifier == "repository_test_linked":
            values[identifier] = sum(1 for rid in ids if linked(rid, test_fields, test_roots))
        elif identifier == "case_link_absent":
            values[identifier] = sum(1 for rid in ids if rid in rows and not case_links(rid))
        elif identifier == "verification_open":
            values[identifier] = sum(1 for rid in ids
                                     if (rows.get(rid) or {}).get("verification") == "NOT_VERIFIED")
        else:
            values[identifier] = -1
    return values, len(ids), rows


def validate(register, values, denominator, rows):
    """Return every way the register's claims fail against the recomputed measurement."""
    errors = []
    if register["schema"] != "oaif.requirement-testcase-traceability/1":
        errors.append("unexpected register schema")
    if register.get("normative_admission") is not False:
        errors.append("the traceability register must not claim normative admission")
    if register.get("admission_claimed") is not False:
        errors.append("the register must not claim requirement admission")
    if denominator <= 0:
        errors.append("the requirement denominator recomputed to zero")
    if len(rows) < denominator:
        errors.append(f"the trace inventory resolves {len(rows)} of {denominator} requirements; "
                      "an untracked requirement would escape every metric")
    if len(rows) > denominator:
        errors.append("the trace inventory names requirements the candidate register does not "
                      "contain: " + ", ".join(sorted(set(rows) - set(requirement_ids(register)))[:5]))
    seen = set()
    for metric in register["metrics"]:
        identifier = metric["id"]
        if identifier in seen:
            errors.append("duplicate metric id " + identifier)
        seen.add(identifier)
        if not metric["definition"].strip():
            errors.append(f"{identifier}: metric without a definition is not measurable")
        if metric["direction"] not in DIRECTIONS:
            errors.append(f"{identifier}: direction outside the vocabulary")
        measured = values.get(identifier, -1)
        if measured < 0:
            errors.append(f"{identifier}: no recomputation rule exists, so the metric is decorative")
            continue
        recorded = metric["measured_at_authoring"]
        if metric["direction"] == "must_not_regress":
            if "floor" not in metric:
                errors.append(f"{identifier}: coverage metric without a floor")
                continue
            if metric["floor"] > measured:
                errors.append(f"{identifier}: recorded floor {metric['floor']} exceeds the "
                              f"recomputed {measured}; coverage regressed or the floor was "
                              "never measured")
            if metric["floor"] <= 0:
                errors.append(f"{identifier}: a zero floor makes the coverage gate vacuous")
            if recorded < metric["floor"]:
                errors.append(f"{identifier}: measured_at_authoring {recorded} is below its own "
                              "floor, which is an inconsistent record")
        if metric["direction"] == "must_not_grow":
            if "ceiling" not in metric:
                errors.append(f"{identifier}: gap metric without a ceiling")
                continue
            if metric["ceiling"] < measured:
                errors.append(f"{identifier}: gap grew from the recorded ceiling "
                              f"{metric['ceiling']} to {measured}; restore the lost links")
            if recorded > metric["ceiling"]:
                errors.append(f"{identifier}: measured_at_authoring exceeds its own ceiling")
    return errors


class RequirementTestcaseTraceabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = load(REGISTER)
        cls.values, cls.denominator, cls.rows = measure(cls.register)
        cls.errors = validate(cls.register, cls.values, cls.denominator, cls.rows)

    def test_measurement_sources_resolve_and_are_adequate(self):
        for source in self.register["measurement_sources"]:
            self.assertTrue((ROOT / source["path"]).is_file(), source["path"] + " is missing")
        self.assertGreaterEqual(self.denominator, 50,
                                "the requirement denominator collapsed; the metrics would be "
                                "meaningless")
        self.assertEqual(set(self.values), METRIC_IDS,
                         "the register carries a metric this gate cannot recompute")

    def test_metrics_recompute_and_hold_their_ratchets(self):
        self.assertEqual(self.errors, [], "traceability register defects:\n"
                         + "\n".join(self.errors))

    def test_the_conformance_gap_is_stated_as_a_number_not_as_a_claim(self):
        coverage = self.values["conformance_case_linked"]
        self.assertGreater(coverage, 0,
                           "no requirement links any conformance case, so the register's own "
                           "measured_reading is false")
        self.assertLess(coverage, self.denominator,
                        "every requirement now links a conformance case: the register's "
                        "remaining_gaps and measured_reading prose is stale and must be rewritten")
        self.assertEqual(self.values["case_link_absent"],
                         sum(1 for rid in self.rows
                             if not any(self.rows[rid].get(field, [])
                                        for field in self.register["link_fields"]
                                        ["conformance_case_fields"])),
                         "the gap metric disagrees with its own definition")

    def test_no_claim_of_verification_survives_the_ratchet(self):
        self.assertEqual(self.values["verification_open"], len(self.rows),
                         "rows left NOT_VERIFIED no longer equals the inventory; record what "
                         "was verified instead of leaving this reading in place")
        self.assertTrue(all((row or {}).get("independent_disposition") == "OPEN_REVIEW_REQUIRED"
                            for row in self.rows.values()),
                        "a trace row now carries a disposition this register does not describe")
        self.assertIs(self.register["metrics"][3]["direction"] == "informational", True)

    def test_the_gate_hardcodes_no_measured_count(self):
        """Every ratchet value the gate applies comes from the register, not from this file."""
        body = Path(__file__).read_text(encoding="utf-8").split("class Requirement", 1)[1]
        literal_ratchet = re.compile(
            r"assert\w*\([^,\n]*(?:self\.values\[|coverage)[^,\n]*,\s*[2-9]\d")
        self.assertIsNone(literal_ratchet.search(body),
                          "the gate compares a metric against a hardcoded two-digit count: "
                          + str(literal_ratchet.findall(body)))

    def test_positive_control_a_regression_and_a_fabricated_floor_both_fail(self):
        fabricated = json.loads(json.dumps(self.register))
        for metric in fabricated["metrics"]:
            if metric["id"] == "repository_test_linked":
                metric["floor"] = self.denominator + 5
        self.assertTrue(any("exceeds the recomputed" in e
                            for e in validate(fabricated, self.values, self.denominator, self.rows)),
                        "an unsupported floor passed the gate")
        grown = json.loads(json.dumps(self.register))
        for metric in grown["metrics"]:
            if metric["id"] == "case_link_absent":
                metric["ceiling"] = 0
        self.assertTrue(any("gap grew from the recorded ceiling" in e
                            for e in validate(grown, self.values, self.denominator, self.rows)),
                        "a coverage regression passed the gate")
        decorative = json.loads(json.dumps(self.register))
        decorative["metrics"].append({"id": "not_a_real_metric", "definition": "vibes",
                                      "direction": "must_not_regress", "floor": 1,
                                      "measured_at_authoring": 1})
        self.assertTrue(any("decorative" in e
                            for e in validate(decorative, self.values, self.denominator, self.rows)))
        vacuous = json.loads(json.dumps(self.register))
        for metric in vacuous["metrics"]:
            if metric["id"] == "conformance_case_linked":
                metric["floor"] = 0
        self.assertTrue(any("vacuous" in e
                            for e in validate(vacuous, self.values, self.denominator, self.rows)))


if __name__ == "__main__":
    unittest.main()
