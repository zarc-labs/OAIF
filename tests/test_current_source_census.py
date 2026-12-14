"""Structural checks for the non-normative current-source census."""
import json
from hashlib import sha256
import unittest
from pathlib import Path
from unittest.mock import patch

from governance.validate_census import validate_census, verify_git_sources

ROOT = Path(__file__).resolve().parents[1]
class CurrentSourceCensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.census = json.loads((ROOT / "governance/current-source-census.json").read_text(encoding="utf-8"))
        cls.inventory = json.loads((ROOT / "governance/interface-inventory.json").read_text(encoding="utf-8"))

    def test_published_census_is_consistent_with_historical_inventory(self):
        self.assertEqual(validate_census(self.census, self.inventory), [])

    def test_git_check_refuses_an_internally_valid_but_incorrect_tree(self):
        repositories = {name: name for name in self.census["sources"]}
        trees = {}
        for name, metadata in self.census["sources"].items():
            revision = self.inventory["source_revisions"][name.rsplit("/", 1)[-1]]
            trees[name, revision] = ("a" * 40, {})
            trees[name, metadata["commit"]] = ("f" * 40, {})
        for row in self.inventory["entries"]:
            trees[row["repository"], row["revision"]][1][row["path"]] = row["git_blob"]
        row = self.census["entries"][0]
        with patch("governance.validate_census.read_tree",
                   side_effect=lambda name, commit: trees[name, commit]), \
                patch("governance.validate_census.git", return_value=b""):
            errors = verify_git_sources(self.census, self.inventory, repositories)
        self.assertIn(f"{row['repository']}: census tree differs from the pinned commit tree", errors)
        self.assertIn(f"{row['repository']}:{row['path']}: census blob differs from the pinned Git tree",
                      errors)

    def test_git_check_rejects_a_declared_hash_that_differs_from_blob_bytes(self):
        inventory = json.loads(json.dumps(self.inventory))
        repositories = {name: name for name in self.census["sources"]}
        blob = b"contract fixture"
        candidates = [row for row in inventory["entries"]
                      if row["category"] == "PUBLIC_CONTRACT_CANDIDATE"]
        for row in candidates:
            row["declared_sha256"] = sha256(blob).hexdigest()
        forged = candidates[0]
        forged["declared_sha256"] = "0" * 64
        trees = {}
        for name, metadata in self.census["sources"].items():
            revision = inventory["source_revisions"][name.rsplit("/", 1)[-1]]
            trees[name, revision] = ("a" * 40, {})
            trees[name, metadata["commit"]] = (metadata["tree"], {})
        for row in inventory["entries"]:
            trees[row["repository"], row["revision"]][1][row["path"]] = row["git_blob"]
        with patch("governance.validate_census.read_tree",
                   side_effect=lambda name, commit: trees[name, commit]), \
                patch("governance.validate_census.git", return_value=blob) as read_blob:
            errors = verify_git_sources(self.census, inventory, repositories)
        digest_errors = [error for error in errors if "SHA-256 differs" in error]
        self.assertEqual(digest_errors, [
            f"{forged['repository']}:{forged['path']}: SHA-256 differs from the pinned contract bytes",
        ])
        read_blob.assert_any_call(forged["repository"], "cat-file", "blob", forged["git_blob"])

    def test_absence_requires_an_explicit_null_current_blob(self):
        data = json.loads(json.dumps(self.census))
        row = data["entries"][0]
        row["status"] = "ABSENT"
        del row["current_git_blob"]
        self.assertIn("entry 0: current Git blob identity must be explicit",
                      validate_census(data, self.inventory))

    def test_changed_status_must_match_blob_identity(self):
        data = json.loads(json.dumps(self.census))
        row = next(item for item in data["entries"] if item["status"] == "CHANGED")
        row["status"] = "UNCHANGED"
        self.assertTrue(any("contradicts" in error for error in validate_census(data, self.inventory)))

    def test_census_cannot_claim_rights_or_normative_approval(self):
        data = json.loads(json.dumps(self.census))
        data["entries"][0]["rights_clearance"] = "CLEARED"
        data["entries"][0]["normative_admission"] = True
        errors = validate_census(data, self.inventory)
        self.assertTrue(any("rights status" in error for error in errors))
        self.assertTrue(any("must not admit" in error for error in errors))

    def test_malformed_census_fields_are_reported(self):
        for key, value in (("repository", []), ("path", {}), ("status", [])):
            with self.subTest(key=key):
                data = json.loads(json.dumps(self.census))
                data["entries"][0][key] = value
                self.assertTrue(validate_census(data, self.inventory))
        for inventory in (None, {}, {"entries": [None]}):
            with self.subTest(inventory=inventory):
                self.assertIn("invalid historical inventory", validate_census(self.census, inventory))

    def test_baseline_metadata_and_exact_integer_counts(self):
        for mutation in (
            lambda d: d["baseline_inventory"].update(entry_count=158.0),
            lambda d: d["baseline_inventory"].update(path="other.json"),
            lambda d: d["summary"].update(total=158.0),
            lambda d: d["summary"]["overall"].update(unchanged=155.0),
            lambda d: d["summary"]["overall"].update(absent=False),
            lambda d: d["summary"]["by_repository"]["zarc-labs/ZARC"].update(absent=False),
            lambda d: d["sources"]["zarc-labs/ZARC"].update(commit=int("1" * 40)),
        ):
            data = json.loads(json.dumps(self.census))
            mutation(data)
            self.assertTrue(validate_census(data, self.inventory))

    def test_census_must_cover_exactly_the_historical_path_set(self):
        data = json.loads(json.dumps(self.census))
        data["entries"].pop()
        self.assertTrue(any("path set" in error for error in validate_census(data, self.inventory)))


if __name__ == "__main__":
    unittest.main()
