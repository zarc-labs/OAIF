# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only impact set, planned cases and fixture reference integrity."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ImpactVerification027Tests(unittest.TestCase):
    def test_exact_impact_set_and_plans(self):
        m = read(P + "impact-verification-review-027.json")
        prev = read(P + "srs-candidate-preview-026.json")
        changed = {r["id"] for r in prev["records"] if r["change"]}
        expected = changed | set(prev["summary"]["other_transitively_affected"])
        originals = {r["id"]: r for r in prev["records"]}
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(len(m["records"]), 42)
        self.assertEqual({r["requirement"] for r in m["records"]}, expected)
        plans = set()
        for row in m["records"]:
            original = originals[row["requirement"]]
            self.assertEqual(row["target"], original["target"])
            self.assertEqual(row["revision"], original["record_revision"])
            self.assertEqual(row["verification_id"], original["verification_id"])
            self.assertEqual(row["impact"], "WORDING_CHANGED" if original["change"] else "DEPENDENCY_REVIEW_REQUIRED")
            self.assertEqual(row["disposition"], "OPEN_REVIEW_REQUIRED")
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            self.assertTrue(row["concern"].strip())
            plan = row["planned_case"]
            self.assertNotIn(plan["id"], plans)
            plans.add(plan["id"])
            self.assertEqual(plan["state"], "PLANNED_NOT_EXECUTED")
            self.assertTrue(plan["scenario"].strip() and plan["expected"].strip())
            self.assertEqual(
                [{k: v for k, v in link.items() if k != "disposition"}
                 for link in row["original_case_links"]],
                original["original_case_links"])

    def test_source_and_fixture_pins(self):
        m = read(P + "impact-verification-review-027.json")
        raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-s", "-z"])
        tracked = {}
        for record in raw.split(b"\0"):
            if record:
                meta, path = record.split(b"\t", 1)
                mode, blob, stage = meta.split()
                self.assertEqual(stage, b"0")
                tracked[path.decode()] = blob.decode()
        self.assertEqual(tracked[m["source"]["path"]], m["source"]["git_blob"])
        fixtures = {}
        for row in m["records"]:
            seen = set()
            for link in row["original_case_links"] + row["new_case_links"]:
                key = (link["path"], link["group"], link["case_id"])
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertEqual(tracked[link["path"]], link["git_blob"])
                if link["path"] not in fixtures:
                    fixtures[link["path"]] = read(link["path"])
                self.assertEqual(sum(f["id"] == link["case_id"]
                    for f in fixtures[link["path"]][link["group"]]), 1)
