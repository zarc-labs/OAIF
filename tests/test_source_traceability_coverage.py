# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2026 ZARC Labs
"""Coverage gate for requirement-to-research-source traceability.

Recomputes ``requirements/draft-increment-01/source-traceability.json`` from the live
candidates and alignment registers and requires the recorded measurement to match, with
recorded floors acting as a one-way ratchet. No trace count is hardcoded here: the
numbers live in the register, so raising coverage means editing the register (after
actually sourcing more requirements), never editing this file.

What this does not prove: that any traced requirement is verified, approved, admitted as
normative, rights-cleared or stakeholder-validated. A need-mediated link records an
inference; all needs in ``alignment.json`` remain PENDING_DIRECT_STAKEHOLDER_VALIDATION.
"""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = "requirements/draft-increment-01/"
REGISTER = BASE + "source-traceability.json"
STATES = ("DIRECT_AND_NEED_MEDIATED", "DIRECT_ONLY", "NEED_MEDIATED_ONLY", "UNTRACED")
PLAN_STATES = ("PLANNED_NOT_EXECUTED", "BLOCKED_ON_RESEARCH_CAPACITY",
               "BLOCKED_ON_EXTERNAL_STAKEHOLDER_ACCESS")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class RequirementSourceTraceabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = read(REGISTER)
        cls.measurement = cls.register["measurement"]
        cls.records = {r["requirement"]: r for r in cls.register["records"]}

    def measure(self):
        """Independent recomputation of every recorded traceability metric."""
        candidates = read(BASE + "candidates.json")
        alignment = read(BASE + "alignment.json")
        provenance = read("research/source-provenance.json")
        needs = {n["id"]: n for n in alignment["needs"]}
        rows = {r["requirement"]: r for r in alignment["rows"]}
        screened = [s["source_id"] for s in provenance["sources"]]
        direct = {r["id"]: sorted(r.get("research_sources", [])) for r in candidates["records"]}
        mediated = {
            r["id"]: sorted({s for nid in rows[r["id"]]["needs"]
                             for s in needs[nid].get("research_sources", [])})
            for r in candidates["records"]}
        union = {k: set(direct[k]) | set(mediated[k]) for k in direct}
        referenced = sorted({s for ids in union.values() for s in ids})
        total = len(candidates["records"])
        pct = lambda n: round(100.0 * n / total, 1)  # noqa: E731
        return {
            "requirement_count": total,
            "decision_traced_count": sum(1 for r in candidates["records"] if r["decisions"]),
            "decision_traced_percent": pct(sum(1 for r in candidates["records"] if r["decisions"])),
            "direct_source_field_present_count": sum(1 for r in candidates["records"]
                                                     if "research_sources" in r),
            "direct_source_traced_count": sum(1 for v in direct.values() if v),
            "direct_source_traced_percent": pct(sum(1 for v in direct.values() if v)),
            "need_mediated_source_traced_count": sum(1 for v in mediated.values() if v),
            "need_mediated_source_traced_percent": pct(sum(1 for v in mediated.values() if v)),
            "any_source_traced_count": sum(1 for v in union.values() if v),
            "any_source_traced_percent": pct(sum(1 for v in union.values() if v)),
            "untraced_requirement_count": sum(1 for v in union.values() if not v),
            "multi_source_requirement_count": sum(1 for v in union.values() if len(v) > 1),
            "distinct_sources_referenced": len(referenced),
            "source_families_referenced": sorted({s[:3] for s in referenced}),
            "screened_source_count": len(screened),
            "orphan_source_count": len([s for s in screened if s not in set(referenced)]),
            "needs_total": len(needs),
            "needs_with_research_sources": sum(1 for n in needs.values()
                                               if n.get("research_sources")),
            "needs_validated_by_stakeholder_input": sum(
                1 for n in needs.values()
                if n["validation"] != "PENDING_DIRECT_STAKEHOLDER_VALIDATION"),
            "source_backed_refinement": "INFERRED_NOT_STAKEHOLDER_VALIDATED",
        }

    def test_recorded_measurement_matches_the_live_registers(self):
        recomputed = self.measure()
        for key in sorted(recomputed):
            with self.subTest(metric=key):
                self.assertIn(key, self.measurement, "recorded measurement lacks " + key)
                self.assertEqual(self.measurement[key], recomputed[key],
                                 "%s drifted: register says %r, the registers now measure %r"
                                 % (key, self.measurement[key], recomputed[key]))

    def test_coverage_floors_are_a_one_way_ratchet(self):
        floors = self.register["measurement_floors"]
        self.assertTrue(floors, "no coverage floor recorded")
        for key, floor in sorted(floors.items()):
            name = key[:-4]
            with self.subTest(metric=key):
                self.assertIn(name, self.measurement, "floor names an unmeasured metric: " + key)
                observed = self.measurement[name]
                if isinstance(observed, list):
                    observed = len(observed)
                self.assertGreaterEqual(observed, floor,
                                        "%s fell below its recorded floor (%s < %s); traceability "
                                        "may not regress silently"
                                        % (name, observed, floor))

    def test_percentages_agree_with_the_counts(self):
        total = self.measurement["requirement_count"]
        for suffix in ("decision_traced", "direct_source_traced", "need_mediated_source_traced",
                       "any_source_traced"):
            with self.subTest(metric=suffix):
                self.assertEqual(self.measurement[suffix + "_percent"],
                                 round(100.0 * self.measurement[suffix + "_count"] / total, 1))
        self.assertEqual(self.measurement["any_source_traced_count"]
                         + self.measurement["untraced_requirement_count"], total)

    def test_every_requirement_and_source_appears_exactly_once(self):
        candidates = read(BASE + "candidates.json")
        ids = [r["id"] for r in candidates["records"]]
        self.assertEqual(len(self.records), len(ids))
        self.assertEqual(set(self.records), set(ids))
        self.assertEqual(len(self.register["records"]), len(ids))
        provenance = read("research/source-provenance.json")
        screened = [s["source_id"] for s in provenance["sources"]]
        side = [r["source_id"] for r in self.register["source_side"]]
        self.assertEqual(len(side), len(set(side)), "duplicate source-side row")
        self.assertEqual(set(side), set(screened),
                         "the traceability register and the provenance inventory disagree")

    def test_rows_are_internally_consistent_and_bidirectional(self):
        candidates = {r["id"]: r for r in read(BASE + "candidates.json")["records"]}
        side = {r["source_id"]: r for r in self.register["source_side"]}
        increments = {s["source_id"]: s["increment"]
                      for s in read("research/source-provenance.json")["sources"]}
        for rid, row in sorted(self.records.items()):
            with self.subTest(requirement=rid):
                self.assertIn(row["trace_state"], STATES)
                self.assertEqual(row["direct_research_sources"],
                                 sorted(candidates[rid].get("research_sources", [])))
                self.assertEqual(row["traced_source_ids"],
                                 sorted(set(row["direct_research_sources"])
                                        | set(row["need_mediated_research_sources"])))
                self.assertEqual(row["source_increments"],
                                 sorted({s[:3] for s in row["traced_source_ids"]}))
                expected = ("UNTRACED" if not row["traced_source_ids"] else
                            "DIRECT_AND_NEED_MEDIATED" if row["direct_research_sources"]
                            and row["need_mediated_research_sources"] else
                            "DIRECT_ONLY" if row["direct_research_sources"]
                            else "NEED_MEDIATED_ONLY")
                self.assertEqual(row["trace_state"], expected)
                self.assertEqual(row["sourcing_action"],
                                 "SOURCE_WIDENING_REQUIRED" if expected == "UNTRACED"
                                 else "NONE_LINKED_RECORDED")
                for source in row["traced_source_ids"]:
                    self.assertIn(rid, side[source]["referenced_by_requirements"])
        for source, row in sorted(side.items()):
            with self.subTest(source=source):
                self.assertEqual(row["reference_count"], len(row["referenced_by_requirements"]))
                self.assertEqual(row["link_state"],
                                 "REFERENCED" if row["referenced_by_requirements"]
                                 else "ORPHANED_NO_REQUIREMENT_LINK")
                self.assertTrue((ROOT / row["register_path"]).is_file())
                self.assertEqual(row["increment"], increments[source])

    def test_untraced_requirements_are_planned_not_assumed_complete(self):
        untraced = sorted(r["requirement"] for r in self.register["records"]
                          if r["trace_state"] == "UNTRACED")
        self.assertEqual(len(untraced), self.measurement["untraced_requirement_count"])
        self.assertTrue(untraced, "the register claims full traceability; it must not")
        plan = self.register["widening_plan"]
        self.assertTrue(plan, "untraced requirements need a recorded widening plan")
        for entry in plan:
            self.assertIn(entry["status"], PLAN_STATES)
            self.assertTrue(entry["action"].strip())
            self.assertTrue(entry["detail"].strip())
        self.assertEqual(self.measurement["needs_validated_by_stakeholder_input"], 0,
                         "no need is stakeholder-validated, so a mediated link stays inferential")

    def test_decision_trace_ids_all_resolve_in_the_candidate_register(self):
        candidates = read(BASE + "candidates.json")
        traced = {x["decision"] for x in candidates["decision_trace"]}
        self.assertTrue(traced, "no decision trace recorded")
        referenced = {d for row in self.records.values() for d in row["decision_ids"]}
        self.assertLessEqual(referenced, traced,
                             "requirements cite decisions outside the decision trace: "
                             + ", ".join(sorted(referenced - traced)[:5]))
        self.assertEqual(self.measurement["decision_traced_count"],
                         len(self.records),
                         "decision coverage is recorded as complete and must stay so")

    def test_register_declares_itself_review_evidence_only(self):
        self.assertEqual(self.register["status"], "REVIEW_ONLY")
        self.assertIs(self.register["normative_admission"], False)
        self.assertEqual(self.measurement["source_backed_refinement"],
                         "INFERRED_NOT_STAKEHOLDER_VALIDATED")
        self.assertTrue(self.register["acknowledged_limits"])
        self.assertIn("trace_dimensions", self.register)
        for dimension in self.register["trace_dimensions"]:
            self.assertTrue(dimension["note"].strip())


if __name__ == "__main__":
    unittest.main()
