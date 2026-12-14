"""Verify the standalone review archive without a product checkout."""

import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from governance import build_review_bundle as bundle


class ReviewBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = bundle.git(bundle.ROOT, "rev-parse", "HEAD").decode().strip()
        cls.files = bundle.candidate_files(bundle.ROOT, cls.revision)

    def test_exact_revision_and_reproducibility(self):
        first = bundle.build_bundle(bundle.ROOT, self.revision)
        self.assertEqual(first, bundle.build_bundle(bundle.ROOT, self.revision))
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            self.assertEqual(archive.namelist(), sorted((*bundle.FILES, "bundle-index.json")))
            self.assertIsNone(archive.testzip())
            index = json.loads(archive.read("bundle-index.json"))
            self.assertEqual(index["source_commit"], self.revision)
            self.assertIs(index["normative_admission"], False)
            self.assertEqual(index["production_qualification"], "NOT RUN")
            self.assertEqual(set(index["files"]), set(bundle.FILES))
            for name in bundle.FILES:
                raw = archive.read(name)
                self.assertEqual(raw, self.files[name])
                self.assertEqual(index["files"][name]["bytes"], len(raw))
                self.assertEqual(index["files"][name]["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(index["files"][name]["git_blob"],
                                 bundle.git(bundle.ROOT, "rev-parse",
                                            f"{self.revision}:{bundle.PREFIX}/{name}").decode().strip())
                self.assertEqual(archive.getinfo(name).date_time, (1980, 1, 1, 0, 0, 0))

    def test_refuse_mutated_contract_and_admission_claim(self):
        for mutation in ("contract", "admission", "license"):
            files = self.files.copy()
            if mutation == "contract":
                files["delivery.json"] += b" "
            elif mutation == "admission":
                manifest = json.loads(files["manifest.json"])
                manifest["normative_admission"] = True
                files["manifest.json"] = json.dumps(manifest).encode()
            else:
                del files["LICENSE"]
            with patch.object(bundle, "candidate_files", return_value=files):
                with self.assertRaises(ValueError):
                    bundle.build_bundle(bundle.ROOT, self.revision)

    def test_refuse_unlisted_files_in_committed_candidate_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            bundle.git(repo, "init", "-q")
            candidate = repo / bundle.PREFIX
            candidate.mkdir(parents=True)
            for name, raw in self.files.items():
                (candidate / name).write_bytes(raw)

            def commit():
                bundle.git(repo, "add", ".")
                bundle.git(repo, "-c", "user.name=Review Test", "-c",
                           "user.email=review@example.invalid", "commit", "-qm", "fixture")
                return bundle.git(repo, "rev-parse", "HEAD").decode().strip()

            baseline = commit()
            self.assertEqual(bundle.candidate_files(repo, baseline), self.files)
            extra = candidate / "extra"
            extra.mkdir()
            (extra / "unlisted.json").write_text("{}\n", encoding="utf-8")
            changed = commit()
            with self.assertRaisesRegex(ValueError, "committed candidate file set mismatch"):
                bundle.build_bundle(repo, changed)
            # A different worktree must not change the historical committed inventory.
            self.assertEqual(bundle.candidate_files(repo, baseline), self.files)

    def test_refuse_symbolic_revision_and_existing_output(self):
        with self.assertRaises(ValueError):
            bundle.build_bundle(bundle.ROOT, "HEAD")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bundle"
            bundle.write_bundle(bundle.ROOT, self.revision, output)
            raw = (output / bundle.ARCHIVE).read_bytes()
            self.assertEqual((output / "SHA256SUMS").read_text(),
                             f"{hashlib.sha256(raw).hexdigest()}  {bundle.ARCHIVE}\n")
            with self.assertRaises(FileExistsError):
                bundle.write_bundle(bundle.ROOT, self.revision, output)


if __name__ == "__main__":
    unittest.main()
