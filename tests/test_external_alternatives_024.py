# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural checks for dated external alternative screening, not conformance."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ExternalAlternatives024Tests(unittest.TestCase):
    def test_scope_and_trace(self):
        m = json.loads((ROOT / "research/increment-024/alternatives.json").read_text())
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text())
        ids = {r["id"] for r in q["records"]}
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(len(m["sources"]), 14)
        self.assertEqual(len({r["id"] for r in m["sources"]}), 14)
        for row in m["sources"]:
            self.assertTrue(row["url"].startswith("https://"))
            self.assertIn(row["access"], ("DIRECT_OVERVIEW", "DIRECT_RELEASE_INDEX",
                "DIRECT_VERSION_INDEX", "DIRECT_VERSION_OVERVIEW",
                "DIRECT_SPEC_EXCERPT", "SEARCH_EXTRACT_ONLY"))
            self.assertLessEqual(set(row["requirements"]), ids)
            self.assertTrue(row["observed"] and row["proposed_direction"])
            self.assertEqual(row["rights"], "NOT_CLEARED")
            self.assertEqual(row["equivalence"], "NOT_ESTABLISHED")
            self.assertEqual(row["disposition"], "REUSE_OR_MAPPING_REVIEW_REQUIRED")
