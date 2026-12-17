# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
import unittest
from pathlib import Path

from governance.validate_inventory import validate_inventory

ROOT = Path(__file__).resolve().parents[1]


class TransitionInventoryGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "governance/interface-inventory.json").read_text(encoding="utf-8"))

    def test_published_inventory_is_internally_consistent(self):
        self.assertEqual(validate_inventory(self.data), [])

    def test_normative_admission_cannot_be_inferred(self):
        data = json.loads(json.dumps(self.data))
        data["entries"][0]["normative_admission"] = True
        self.assertTrue(any("must not admit" in error for error in validate_inventory(data)))

    def test_stale_counts_are_rejected(self):
        data = json.loads(json.dumps(self.data))
        data["counts"]["PUBLIC_CONTRACT_CANDIDATE"] += 1
        self.assertIn("declared category counts do not match entries", validate_inventory(data))

    def test_duplicate_source_paths_are_rejected(self):
        data = json.loads(json.dumps(self.data))
        data["entries"].append(dict(data["entries"][0]))
        data["counts"][data["entries"][0]["category"]] += 1
        self.assertTrue(any("duplicate repository path" in error for error in validate_inventory(data)))

    def test_invalid_source_identity_is_rejected(self):
        data = json.loads(json.dumps(self.data))
        data["entries"][0]["git_blob"] = "not-a-git-blob"
        self.assertTrue(any("invalid Git blob identity" in error for error in validate_inventory(data)))


    def test_malformed_input_is_reported_without_exceptions(self):
        for invalid in (None, [], "inventory", 1):
            with self.subTest(invalid=invalid):
                self.assertTrue(validate_inventory(invalid))
        for key, invalid in (("category", []), ("repository", {}), ("git_blob", 42),
                             ("path", "a//b"), ("path", "a/./b"), ("path", "a\\b"),
                             ("path", "a\x00b"), ("studio_copy", {"git_blob": 7})):
            with self.subTest(key=key, invalid=invalid):
                data = json.loads(json.dumps(self.data))
                data["entries"][0][key] = invalid
                self.assertTrue(validate_inventory(data))
        data = json.loads(json.dumps(self.data))
        data["source_revisions"] = ["not a mapping"]
        data["entries"][0] = None
        self.assertTrue(validate_inventory(data))

    def test_repository_identity_is_not_a_suffix_match(self):
        data = json.loads(json.dumps(self.data))
        data["entries"][0]["repository"] = "other-owner/ZARC"
        self.assertTrue(validate_inventory(data))

    def test_consumer_copy_flag_matches_blob_ids(self):
        data = json.loads(json.dumps(self.data))
        row = next(row for row in data["entries"] if row.get("studio_copy"))
        row["studio_copy"]["identical"] = not row["studio_copy"]["identical"]
        self.assertTrue(any("contradicts blob identities" in error for error in validate_inventory(data)))

    def test_counts_are_exact_integers(self):
        data = json.loads(json.dumps(self.data))
        key = next(iter(data["counts"]))
        data["counts"][key] = float(data["counts"][key])
        self.assertTrue(validate_inventory(data))


if __name__ == "__main__":
    unittest.main()
