# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check explicitly provisional prerequisite and new research source references."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CandidateDependencyTests(unittest.TestCase):
    def test_partial_dependency_graph(self):
        def read(path):
            return json.loads((ROOT / path).read_text(encoding="utf-8"))
        records = read("requirements/draft-increment-01/candidates.json")["records"]
        sources = read("research/increment-03/sources.json")["sources"]
        source_ids = {row["id"] for row in sources}
        graph = {r["id"]: r.get("proposed_prerequisites", []) for r in records}
        self.assertEqual(len(graph), len(records))

        def visit(node, active):
            self.assertIn(node, graph)
            self.assertNotIn(node, active, "cycle in provisional graph")
            for dependency in graph[node]:
                visit(dependency, active | {node})

        for row in records:
            visit(row["id"], set())
            if "proposed_prerequisites" in row:
                self.assertEqual(row["dependencies"], "PROVISIONAL_PARTIAL")
                self.assertLessEqual(set(row["research_sources"]), source_ids)
