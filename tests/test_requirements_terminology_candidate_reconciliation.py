# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Draft requirements-terminology consistency validator.

Cross-references every candidate id in the controlled register
(requirements/draft-increment-01/candidates.json, READ-ONLY) exactly once
against the new Programme D requirements-terminology review files. Recomputes all counts and
classification rules and compares them; never modifies any source.
All review artifacts are DRAFT and non-normative.
"""
import collections
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQ = ROOT / "requirements" / "draft-increment-01"
DATE = "2026-12-16"
RECON_PATH = REQ / f"candidate-reconciliation-{DATE}.json"
TERMS_PATH = REQ / f"normative-terminology-review-{DATE}.json"
BOUNDARY_PATH = REQ / f"profile-boundary-map-{DATE}.json"
RECON_MD = REQ / f"candidate-reconciliation-{DATE}.md"
TERMS_MD = REQ / f"normative-terminology-review-{DATE}.md"
BOUNDARY_MD = REQ / f"profile-boundary-map-{DATE}.md"
DOC_RECORD = ROOT / "docs" / f"requirements-terminology-specification-review-{DATE}.md"

CORE_DOMAINS = {"foundation", "composition"}
PROCESS_EXTRA = {"demonstrations"}
CROSS_PROFILE = {"applicable profiles", "selected bindings"}


def classify(rec):
    """Mirror of the generator's ordered classification rules."""
    ap, dom, tgt = rec["applicability"], rec["domain"], rec["target"]
    if ap.endswith(" mapping"):
        return "external_mapping_obligation"
    if dom == "migration":
        return "external_migration_obligation"
    if ap == "external recognition":
        return "external_recognition_obligation"
    if ap.endswith(" process") or ap in PROCESS_EXTRA:
        return "process_obligation"
    if ap in CROSS_PROFILE:
        return "cross_profile_obligation"
    if dom in CORE_DOMAINS:
        return "core_semantic_capability"
    if tgt == "1.0.0":
        return "optional_capability_1.0.0"
    if tgt == "future":
        return "future_capability"
    return "UNCLASSIFIED"


def text_of(rec):
    return rec["title"] + " " + rec["statement"] + " " + rec["acceptance"]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class D01ReviewLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cand = load_json(REQ / "candidates.json")
        cls.index = load_json(REQ / "review-evidence-index.json")
        cls.families = load_json(REQ / "profile-families.json")
        cls.recon = load_json(RECON_PATH)
        cls.terms = load_json(TERMS_PATH)
        cls.boundary = load_json(BOUNDARY_PATH)
        cls.recs = cls.cand["records"]
        cls.rows_by_id = {r["requirement"]: r for r in cls.index["rows"]}

    def test_sources_are_controlled_and_unmodified_in_status(self):
        self.assertEqual(self.cand["status"], "DRAFT_NOT_APPROVED")
        self.assertEqual(len(self.recs), 90)
        self.assertEqual(self.index["status"], "REVIEW_ONLY")
        self.assertIs(self.index["normative_admission"], False)
        self.assertEqual(self.families["status"], "DRAFT_NOT_APPROVED")

    def test_review_files_are_draft_non_normative_and_lf(self):
        for obj, path in ((self.recon, RECON_PATH), (self.terms, TERMS_PATH),
                          (self.boundary, BOUNDARY_PATH)):
            self.assertEqual(obj["status"], "DRAFT_NON_NORMATIVE_REVIEW", path.name)
            self.assertIs(obj["normative_admission"], False, path.name)
            raw = path.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF found in {path.name}")
        for path in (RECON_MD, TERMS_MD, BOUNDARY_MD, DOC_RECORD):
            self.assertTrue(path.exists(), path)
            self.assertNotIn(b"\r", path.read_bytes(), f"CRLF found in {path.name}")

    def test_reconciliation_covers_every_candidate_exactly_once(self):
        ids = [r["id"] for r in self.recon["records"]]
        source_ids = [r["id"] for r in self.recs]
        self.assertEqual(len(ids), 90)
        self.assertEqual(len(set(ids)), 90)
        self.assertEqual(sorted(ids), sorted(source_ids))

    def test_reconciliation_fields_match_sources(self):
        by_id = {r["id"]: r for r in self.recs}
        for row in self.recon["records"]:
            src = by_id[row["id"]]
            self.assertEqual(row["domain"], src["domain"])
            self.assertEqual(row["applicability"], src["applicability"])
            self.assertEqual(row["target"], src["target"])
            self.assertEqual(row["boundary_class"], classify(src))
            self.assertEqual(row["index_disposition"], self.rows_by_id[row["id"]]["disposition"])
            self.assertEqual(row["has_related_tests"],
                             bool(self.rows_by_id[row["id"]].get("related_tests")))
            self.assertEqual(row["decision_link_count"], len(src["decisions"]))

    def test_reconciliation_summary_counts_recomputed(self):
        s = self.recon["summary"]
        self.assertEqual(s["total_candidates"], 90)
        self.assertEqual(s["target_counts"],
                         dict(collections.Counter(r["target"] for r in self.recs)))
        self.assertEqual(s["boundary_class_counts"],
                         dict(collections.Counter(classify(r) for r in self.recs)))
        self.assertEqual(s["domain_counts"],
                         dict(collections.Counter(r["domain"] for r in self.recs)))
        self.assertEqual(s["method_counts"],
                         dict(collections.Counter(r["method"] for r in self.recs)))
        self.assertEqual(s["dependency_counts"],
                         dict(collections.Counter(r["dependencies"] for r in self.recs)))
        self.assertEqual(s["index_disposition_counts"],
                         dict(collections.Counter(r["disposition"] for r in self.index["rows"])))
        no_tests = sorted(r["requirement"] for r in self.index["rows"]
                          if not r.get("related_tests"))
        self.assertEqual(s["rows_without_related_tests_ids"], no_tests)
        self.assertEqual(s["rows_without_related_tests"], len(no_tests))
        trace = load_json(REQ / "review-trace-reconciliation-029.json")["records"]
        self.assertEqual(len(trace), 90)
        self.assertEqual({r["requirement"] for r in trace},
                         {r["requirement"] for r in self.index["rows"]})
        no_cases = sorted(r["requirement"] for r in trace
                          if not r["original_case_links"] and not r["additional_partial_case_links"])
        self.assertEqual(len(no_cases), 64)
        self.assertEqual(s["rows_without_explicit_case_links_ids"], no_cases)
        self.assertEqual(s["rows_without_explicit_case_links"], len(no_cases))
        self.assertTrue(s["all_requirements_not_verified"])
        self.assertTrue(s["register_status_uniform"])
        self.assertTrue(s["evidence_uniform_not_verified"])
        self.assertTrue(s["priority_uniform_provisional"])

    def test_target_separation_55_future_pre_freeze_external(self):
        t = self.recon["targeted_1_0_0"]
        expected = sorted(r["id"] for r in self.recs if r["target"] == "1.0.0")
        self.assertEqual(t["count"], 55)
        self.assertEqual(t["ids"], expected)
        self.assertEqual(self.recon["future_profile_obligations"]["count"], 21)
        self.assertEqual(self.recon["future_profile_obligations"]["ids"],
                         sorted(r["id"] for r in self.recs if r["target"] == "future"))
        self.assertEqual(self.recon["pre_freeze_process_obligations"]["count"], 13)
        ext = self.recon["external_migration_and_mapping_obligations"]
        self.assertEqual(ext["count"], 7)
        self.assertEqual(ext["ids"],
                         sorted(r["id"] for r in self.recs
                                if classify(r) in ("external_mapping_obligation",
                                                   "external_migration_obligation")))

    def test_discrepancy_note_is_honest(self):
        notes = " ".join(self.recon["discrepancy_notes"])
        self.assertIn("64", notes)
        self.assertIn("7", notes)
        self.assertIn("NOT_VERIFIED", notes)
        self.assertIn("GENERATED", notes)

    def test_terminology_occurrences_recomputed(self):
        for term in self.terms["terms"]:
            pattern = r"\b" + re.escape(term["term"]) + r"\b"
            expected_ids = sorted(r["id"] for r in self.recs
                                  if re.search(pattern, text_of(r), re.IGNORECASE))
            expected_occ = sum(len(re.findall(pattern, text_of(r), re.IGNORECASE))
                               for r in self.recs)
            self.assertEqual(sorted(term["record_ids"]), expected_ids, term["term"])
            self.assertEqual(term["occurrence_count"], expected_occ, term["term"])

    def test_modal_vocabulary_recomputed(self):
        for modal in ("shall", "should", "must", "may", "will"):
            pattern = r"\b" + modal + r"\b"
            occ = sum(len(re.findall(pattern, text_of(r), re.IGNORECASE)) for r in self.recs)
            recs_with = sorted(r["id"] for r in self.recs
                               if re.search(pattern, text_of(r), re.IGNORECASE))
            entry = self.terms["modals"][modal]
            self.assertEqual(entry["occurrence_count"], occ, modal)
            self.assertEqual(entry["record_count"], len(recs_with), modal)
            self.assertEqual(entry["record_ids"], recs_with, modal)
        self.assertEqual(self.terms["modals"]["should"]["occurrence_count"], 0)
        self.assertEqual(self.terms["modals"]["must"]["occurrence_count"], 0)
        self.assertEqual(self.terms["modals"]["may"]["occurrence_count"], 0)
        self.assertEqual(self.terms["modals"]["will"]["occurrence_count"], 0)

    def test_status_vocabulary_recomputed(self):
        v = self.terms["status_vocabulary"]
        self.assertEqual(v["register_status"], "DRAFT_NOT_APPROVED")
        self.assertEqual(v["candidate_status_counts"],
                         dict(collections.Counter(r["status"] for r in self.recs)))
        self.assertEqual(v["evidence_counts"],
                         dict(collections.Counter(r["evidence"] for r in self.recs)))
        self.assertEqual(v["priority_counts"],
                         dict(collections.Counter(r["priority"] for r in self.recs)))
        self.assertEqual(v["dependency_counts"],
                         dict(collections.Counter(r["dependencies"] for r in self.recs)))
        self.assertEqual(v["target_counts"],
                         dict(collections.Counter(r["target"] for r in self.recs)))

    def test_boundary_map_family_alignment(self):
        fam_by_domain = {}
        for p in self.families["profiles"]:
            for d in p["domains"]:
                self.assertNotIn(d, fam_by_domain)
                fam_by_domain[d] = p["id"]
        by_id = {f["id"]: f for f in self.boundary["families"]}
        self.assertEqual(len(self.boundary["families"]), len(self.families["profiles"]))
        for p in self.families["profiles"]:
            entry = by_id[p["id"]]
            self.assertEqual(entry["target"], p["target"])
            self.assertEqual(entry["kind"], p["kind"])
            self.assertEqual(entry["domains"], p["domains"])
            expected = sorted(r["id"] for r in self.recs if r["domain"] in p["domains"])
            self.assertEqual(entry["candidate_ids"], expected, p["id"])
            self.assertEqual(entry["candidate_count"], len(expected))

    def test_boundary_map_covers_every_candidate_exactly_once(self):
        seen = []
        for cls in self.boundary["boundary_classes"].values():
            seen.extend(cls["ids"])
        self.assertEqual(len(seen), 90)
        self.assertEqual(len(set(seen)), 90)
        self.assertEqual(sorted(seen), sorted(r["id"] for r in self.recs))
        for name, cls in self.boundary["boundary_classes"].items():
            self.assertEqual(cls["count"], len(cls["ids"]))
            recomputed = sorted(r["id"] for r in self.recs if classify(r) == name)
            self.assertEqual(sorted(cls["ids"]), recomputed, name)
        self.assertEqual(self.boundary["boundary_classes"],
                         {k: {"count": self.recon["summary"]["boundary_class_counts"][k],
                              "ids": self.recon["summary"]["boundary_class_counts"] and
                              sorted(r["id"] for r in self.recs if classify(r) == k)}
                          for k in self.recon["summary"]["boundary_class_counts"]})

    def test_domain_coverage_and_tension(self):
        cand_domains = set(r["domain"] for r in self.recs)
        fam_domains = set()
        for p in self.families["profiles"]:
            fam_domains |= set(p["domains"])
        dc = self.boundary["domain_coverage"]
        self.assertEqual(dc["candidate_domain_count"], len(cand_domains))
        self.assertEqual(dc["domains_in_families"], sorted(cand_domains & fam_domains))
        self.assertEqual(dc["domains_without_family"], sorted(cand_domains - fam_domains))
        covered = sum(1 for r in self.recs if r["domain"] in fam_domains)
        self.assertEqual(dc["candidates_in_family_domains"], covered)
        self.assertEqual(dc["candidates_without_family_domain"], 90 - covered)
        tensions = self.boundary["family_target_tensions"]
        self.assertEqual([t["id"] for t in tensions], ["OAIF-REQ-C026"])
        self.assertEqual(tensions[0]["family"], "candidate.resources")


if __name__ == "__main__":
    unittest.main()