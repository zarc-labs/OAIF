# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural checks for non-normative review inputs, not conformance tests."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1] / "governance"


def load(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


def identity(row):
    return tuple(row[key] for key in ("repository", "revision", "path", "git_blob"))


class ReviewInventoryTests(unittest.TestCase):
    def test_inventory_and_surface_agree(self):
        inventory = load("interface-inventory")
        surface = load("initial-surface-review")
        self.assertEqual(inventory["source_revisions"], surface["source_revisions"])
        for document, rows, category in (
            (inventory, inventory["entries"], "category"),
            (surface, surface["rows"], "disposition"),
        ):
            self.assertTrue(rows)
            self.assertEqual(Counter(row[category] for row in rows), document["counts"])
            self.assertEqual(len({(row["repository"], row["path"]) for row in rows}), len(rows))
            for row in rows:
                self.assertIs(row["normative_admission"], False)
                for key in ("revision", "git_blob"):
                    self.assertRegex(row[key], r"^[0-9a-f]{40}$")
                self.assertEqual(row["revision"], document["source_revisions"][row["repository"].split("/")[-1]])
        self.assertEqual({identity(row) for row in inventory["entries"]},
                         {identity(row) for row in surface["rows"]})

    def test_shared_record_index(self):
        document = load("shared-record-review-index")
        rows = document["records"]
        counts = document["counts"]
        status = Counter(row["upstream_status"] for row in rows)
        self.assertTrue(rows)
        self.assertEqual(len({row["record_type"] for row in rows}), len(rows))
        self.assertEqual(counts["identified"], len(rows))
        self.assertEqual(counts["ad_hoc_pending"], status["ad-hoc-pending"])
        self.assertEqual(counts["upstream_authoritative_schema_consumed"],
                         status["authoritative-schema-consumed"])
        self.assertEqual(sum(status.values()), counts["ad_hoc_pending"] +
                         counts["upstream_authoritative_schema_consumed"])
        self.assertEqual(counts["normative_admitted"], 0)
        absent = 0
        for row in rows:
            self.assertIs(row["normative_admission"], False)
            anchors = list(row["producer_anchors"]) + list(row["consumer_anchors"])
            if row.get("published_definition"):
                anchors.append(row["published_definition"])
            for anchor in anchors:
                if anchor["state"] == "PRESENT_AT_PINNED_TREE":
                    self.assertRegex(anchor["git_blob"], r"^[0-9a-f]{40}$")
                else:
                    self.assertEqual(anchor["state"], "ABSENT_AT_PINNED_TREE")
                    self.assertIsNone(anchor["git_blob"])
                    absent += 1
        self.assertEqual(absent, counts["absent_anchor_references"])

    def test_consumer_review_remains_non_normative(self):
        document = load("consumer-review-increment")
        rows = document["records"]
        self.assertTrue(rows)
        self.assertEqual(len({row["source"] for row in rows}), len(rows))
        for row in rows:
            self.assertIs(row["normative_admission"], False)
            self.assertRegex(row["source_blob"], r"^[0-9a-f]{40}$")
            for consumer in row["consumers"]:
                self.assertRegex(consumer["blob"], r"^[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
