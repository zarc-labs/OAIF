# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural checks for the later discovery snapshot; local Git reproduction remains separate."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class InterfaceDiscoveryRefreshTests(unittest.TestCase):
    def test_pinned_refresh_preserves_historical_scope(self):
        snapshot = read("governance/interface-discovery-refresh-2026-12-15.json")
        baseline = read(snapshot["baseline"])
        previous = read(snapshot["previous_discovery"])
        self.assertEqual(snapshot["schema"], "oaif.interface-discovery-increment/1")
        self.assertEqual(snapshot["status"], "REVIEW_INPUT_ONLY")
        self.assertIs(snapshot["normative_admission"], False)
        self.assertEqual(set(snapshot["sources"]), set(previous["sources"]))
        self.assertEqual(set(snapshot["sources"]), set(baseline["sources"]))
        self.assertRegex(snapshot["baseline_oaif_commit"], r"^[0-9a-f]{40}$")
        for name, row in snapshot["sources"].items():
            old = {r["path"]: r["current_git_blob"] for r in baseline["entries"]
                   if r["repository"] == name}
            self.assertRegex(row["commit"], r"^[0-9a-f]{40}$")
            self.assertRegex(row["tree"], r"^[0-9a-f]{40}$")
            self.assertEqual(row["baseline_commit"], baseline["sources"][name]["commit"])
            self.assertEqual(row["tracked_count"], len(old))
            changes = row["changed"]
            self.assertEqual(row["unchanged_count"] + len(changes), len(old))
            self.assertEqual([x["path"] for x in changes], sorted({x["path"] for x in changes}))
            for change in changes:
                self.assertEqual(change["previous_blob"], old[change["path"]])
                self.assertNotEqual(change["previous_blob"], change["current_blob"])
                if change["current_blob"] is not None:
                    self.assertRegex(change["current_blob"], r"^[0-9a-f]{40}$")
            candidates = row["candidates"]
            self.assertEqual([x["path"] for x in candidates], sorted({x["path"] for x in candidates}))
            for candidate in candidates:
                self.assertNotIn(candidate["path"], old)
                self.assertRegex(candidate["blob"], r"^[0-9a-f]{40}$")
            self.assertGreaterEqual(row["blob_count"], row["unchanged_count"] +
                                    sum(x["current_blob"] is not None for x in changes) + len(candidates))
