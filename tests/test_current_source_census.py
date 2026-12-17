# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural checks for the non-normative current-source census."""
import json
from hashlib import sha256
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from governance.build_review_bundle import FILES, PREFIX, git_blob
from governance.validate_census import git, validate_census, verify_git_sources, verify_candidate_parity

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


class CandidateParityTests(unittest.TestCase):
    source_path = "interfaces/schemas/engineering-exchange/delivery.json"
    consumer_path = "contracts/zarc-interfaces/engineering-exchange/delivery.json"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.oaif, self.zarc, self.studio = (base / name for name in
                                             ("oaif", "zarc", "studio"))
        for repo in (self.oaif, self.zarc, self.studio):
            repo.mkdir()
            git(repo, "init", "-q")
        for name in FILES:
            self.write(self.oaif, f"{PREFIX}/{name}",
                       (ROOT / PREFIX / name).read_bytes())
        self.raw = (ROOT / PREFIX / "delivery.json").read_bytes()
        self.oaif_commit = self.commit(self.oaif)
        self.write(self.zarc, self.source_path, self.raw)
        self.zarc_commit = self.commit(self.zarc)
        self.write(self.studio, self.consumer_path, self.raw)
        self.integrity = {
            "schema": "zarc.studio-contract-integrity/1.0.0",
            "source_repository": "zarc-labs/ZARC",
            "source_commit": self.zarc_commit,
            "files": {self.source_path: {
                "vendored_path": self.consumer_path,
                "bytes": len(self.raw),
                "git_blob": git_blob(self.raw),
                "sha256": sha256(self.raw).hexdigest(),
            }},
        }
        self.studio_commit = self.commit_integrity()

    @staticmethod
    def write(repo, name, raw):
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    @staticmethod
    def commit(repo):
        git(repo, "add", ".")
        git(repo, "-c", "user.name=Parity Test", "-c",
            "user.email=parity@example.invalid", "commit", "-qm", "fixture")
        return git(repo, "rev-parse", "HEAD").decode().strip()

    def commit_integrity(self):
        self.write(self.studio, "contracts/integrity.json",
                   json.dumps(self.integrity).encode())
        return self.commit(self.studio)

    def verify(self, oaif_commit=None, zarc_commit=None, studio_commit=None):
        return verify_candidate_parity(
            self.oaif, self.oaif_commit if oaif_commit is None else oaif_commit,
            self.zarc, self.zarc_commit if zarc_commit is None else zarc_commit,
            self.studio, self.studio_commit if studio_commit is None else studio_commit)

    def test_exact_parity_is_not_migration_or_conformance(self):
        result = self.verify()
        self.assertEqual(result["status"], "REVIEW_BYTE_PARITY_PASS")
        self.assertEqual(result["sha256"], sha256(self.raw).hexdigest())
        self.assertEqual(result["studio_source_pin"], self.zarc_commit)
        self.assertEqual(result["revisions"]["zarc-labs/OAIF"], self.oaif_commit)
        self.assertIs(result["normative_admission"], False)
        for key in ("consumer_migration", "runtime_conformance", "production_qualification"):
            self.assertEqual(result[key], "NOT RUN")

    def test_worktree_changes_do_not_change_pinned_evidence(self):
        before = self.verify()
        self.write(self.studio, self.consumer_path, b"uncommitted change")
        self.assertEqual(self.verify(), before)

    def test_committed_consumer_drift_is_refused(self):
        self.write(self.studio, self.consumer_path, self.raw + b" ")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            self.verify(studio_commit=self.commit(self.studio))

    def test_incorrect_studio_pin_is_refused(self):
        self.integrity["files"][self.source_path]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "integrity pin mismatch"):
            self.verify(studio_commit=self.commit_integrity())

    def test_studio_historical_source_pin_must_match(self):
        self.write(self.zarc, self.source_path, self.raw + b" ")
        self.integrity["source_commit"] = self.commit(self.zarc)
        with self.assertRaisesRegex(ValueError, "pinned source revision differs"):
            self.verify(studio_commit=self.commit_integrity())

    def test_symbolic_revisions_are_refused(self):
        with self.assertRaisesRegex(ValueError, "exact commit ID"):
            self.verify(zarc_commit="HEAD")


if __name__ == "__main__":
    unittest.main()
