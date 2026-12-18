# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle verification-disposition review document regression tests.

Recomputes the disposition of every one of the 90 candidate requirements
from the read-only candidates.json + review-evidence-index.json via
conformance/verification_disposition.py and checks the committed review document
against the computation, so the document can never silently drift.
"""
import re
import unittest
from pathlib import Path

from conformance.verification_disposition import (CANDIDATES, DISPOSITIONS, INDEX,
                                         SUPPLEMENTS, compute_all, summary)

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


if __name__ == "__main__":
    unittest.main()