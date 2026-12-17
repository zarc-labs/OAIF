# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only discovery regression checks."""
import json
from pathlib import Path
import unittest

from governance.discover_interfaces import summarize

ROOT = Path(__file__).resolve().parents[1]


class InterfaceDiscoveryTests(unittest.TestCase):
    def test_snapshot_consistency(self):
        baseline = json.loads((ROOT / "governance/current-source-census.json").read_text())
        snapshot = json.loads((ROOT / "governance/interface-discovery-2026-12-15.json").read_text())
        self.assertIs(snapshot["normative_admission"], False)
        self.assertEqual(snapshot["status"], "REVIEW_INPUT_ONLY")
        self.assertEqual(set(snapshot["sources"]), set(baseline["sources"]))
        for name, row in snapshot["sources"].items():
            old = {r["path"]: r["current_git_blob"] for r in baseline["entries"]
                   if r["repository"] == name}
            self.assertEqual(row["baseline_commit"], baseline["sources"][name]["commit"])
            self.assertEqual(row["tracked_count"], len(old))
            changes = row["changed"]
            self.assertEqual(len({r["path"] for r in changes}), len(changes))
            self.assertEqual(row["unchanged_count"] + len(changes), len(old))
            for change in changes:
                self.assertEqual(change["previous_blob"], old[change["path"]])
                self.assertNotEqual(change["previous_blob"], change["current_blob"])
            candidates = row["candidates"]
            self.assertEqual(len({r["path"] for r in candidates}), len(candidates))
            for candidate in candidates:
                self.assertNotIn(candidate["path"], old)
                self.assertRegex(candidate["blob"], r"^[0-9a-f]{40}$")

    def test_discovery_changed_absent_and_unlisted(self):
        baseline = {"entries": [
            {"repository": "r", "path": "keep", "current_git_blob": "a"},
            {"repository": "r", "path": "change", "current_git_blob": "b"},
            {"repository": "r", "path": "gone", "current_git_blob": "c"},
        ], "sources": {"r": {"commit": "old"}}}
        result = summarize("r", baseline, "new", "tree", {
            "keep": "a", "change": "d", "include/zarc/new.h": "e",
            "x/contract.json": "f", "internal/ordinary.c": "g",
        })
        self.assertEqual(result["unchanged_count"], 1)
        self.assertEqual(result["changed"], [
            {"path": "change", "previous_blob": "b", "current_blob": "d"},
            {"path": "gone", "previous_blob": "c", "current_blob": None},
        ])
        self.assertEqual(result["candidates"], [
            {"path": "include/zarc/new.h", "blob": "e"},
            {"path": "x/contract.json", "blob": "f"},
        ])
