# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural checks for supplemental controlled SRS review metadata."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ControlledSRSReviewTests(unittest.TestCase):
    def test_records_and_trace(self):
        m = read(P + "controlled-srs-review-018.json")
        q = read(P + "candidates.json")
        a = read(P + "alignment.json")
        s = read(P + "srs-quality-review-017.json")
        e = read(P + "review-evidence-index.json")
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["status"], "REVIEW_ONLY")
        rows = {r["id"]: r for r in m["records"]}
        self.assertEqual(len(rows), len(m["records"]))
        self.assertEqual(set(rows), {r["id"] for r in q["records"]})
        aligned = {r["requirement"]: r for r in a["rows"]}
        needs = {n["id"]: n for n in a["needs"]}
        quality = {r["requirement"]: r for r in s["rows"]}
        evidence = {r["requirement"]: r for r in e["rows"]}
        verification_ids = set()
        for original in q["records"]:
            row = rows[original["id"]]
            for field in ("title", "domain", "applicability", "target", "decisions"):
                self.assertEqual(row[field], original[field])
            al = aligned[row["id"]]
            for field in ("needs", "clause", "proposed_design_prerequisites"):
                self.assertEqual(row[field], al[field])
            for n in row["rationale"]["need_statements"]:
                self.assertEqual(n["statement"], needs[n["id"]]["need"])
                self.assertEqual(n["validation"], needs[n["id"]]["validation"])
            self.assertEqual(row["rationale"]["necessity"], "REVIEW_REQUIRED")
            self.assertEqual(row["prerequisite_disposition"], "PROVISIONAL_NOT_CONFIRMED")
            v = row["verification"]
            self.assertNotIn(v["id"], verification_ids)
            verification_ids.add(v["id"])
            self.assertEqual(v["method"], original["method"])
            self.assertEqual(v["acceptance"], original["acceptance"])
            self.assertEqual(v["status"], "PLANNED_NOT_VERIFIED")
            self.assertEqual(row["quality"]["finding"], quality[row["id"]]["finding"])
            self.assertEqual(row["evidence_disposition"], evidence[row["id"]]["disposition"])
            self.assertEqual(row["approval"], "NOT_APPROVED")
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            self.assertTrue(row["priority_basis"].strip())

    def test_open_conflicts_and_completeness(self):
        m = read(P + "controlled-srs-review-018.json")
        g = read("metamodel/review-01/cross-contract-gaps.json")
        s = read(P + "srs-quality-review-017.json")
        expected = {r["id"] for r in g["gaps"] + s["overlap_groups"]}
        self.assertEqual({r["source_id"] for r in m["conflicts"]}, expected)
        self.assertEqual(len(m["conflicts"]), len(expected))
        known = {r["id"] for r in m["records"]}
        for row in m["conflicts"]:
            self.assertLessEqual(set(row["requirements"]), known)
            self.assertEqual(row["status"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(row["alternatives"])
        self.assertEqual(len({r["id"] for r in m["completeness"]}), len(m["completeness"]))
        for row in m["completeness"]:
            self.assertIn(row["status"], ("STRUCTURAL_PARTIAL", "OPEN", "BLOCKED"))

    def test_exact_source_pins(self):
        m = read(P + "controlled-srs-review-018.json")
        raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-s", "-z"])
        tracked = {}
        for record in raw.split(b"\0"):
            if record:
                meta, path = record.split(b"\t", 1)
                mode, blob, stage = meta.split()
                self.assertEqual(stage, b"0")
                tracked[path.decode()] = blob.decode()
        for pin in m["sources"]:
            self.assertEqual(tracked[pin["path"]], pin["git_blob"])
        for row in m["records"]:
            pin = row["requirement_source"]
            self.assertEqual(tracked[pin["path"]], pin["git_blob"])
            for link in row["verification"]["case_links"]:
                self.assertEqual(tracked[link["path"]], link["git_blob"])
                fixture = read(link["path"])
                self.assertEqual(sum(r["id"] == link["case_id"] for r in fixture[link["group"]]), 1)
