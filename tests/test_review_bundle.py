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
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C089 (see conformance/verification_disposition.py).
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
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C089 (see conformance/verification_disposition.py).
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


    def test_review_metadata_reproducibility_and_exact_archive_inventory(self):
        raw = bundle.build_bundle(bundle.ROOT, self.revision)
        metadata = bundle.review_metadata(bundle.ROOT, self.revision, raw)
        self.assertEqual(metadata, bundle.review_metadata(bundle.ROOT, self.revision, raw))
        sbom = json.loads(metadata["review-sbom.spdx.json"])
        self.assertEqual(sbom["spdxVersion"], "SPDX-2.3")
        self.assertEqual(sbom["packages"][0]["licenseDeclared"], "NOASSERTION")
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = {f["fileName"][2:]: f for f in sbom["files"]}
            self.assertEqual(set(members), set(archive.namelist()))
            sha1s = []
            for name, row in members.items():
                member = archive.read(name)
                checks = {x["algorithm"]: x["checksumValue"] for x in row["checksums"]}
                self.assertEqual(checks["SHA256"], hashlib.sha256(member).hexdigest())
                self.assertEqual(checks["SHA1"], hashlib.sha1(member).hexdigest())
                sha1s.append(checks["SHA1"])
            self.assertEqual(sbom["packages"][0]["packageVerificationCode"]["packageVerificationCodeValue"],
                             hashlib.sha1("".join(sorted(sha1s)).encode()).hexdigest())
        provenance = json.loads(metadata["review-provenance.json"])
        self.assertEqual(provenance["source_commit"], self.revision)
        self.assertEqual(provenance["subject"]["sha256"], bundle.sha256(raw))
        self.assertEqual(provenance["source_authentication"], "NOT VERIFIED")
        self.assertIs(provenance["normative_admission"], False)
        self.assertEqual(provenance["production_qualification"], "NOT RUN")
        for name, digest in provenance["metadata"].items():
            self.assertEqual(digest, bundle.sha256(metadata[name]))
        deps = json.loads(metadata["review-verification-dependencies.json"])
        self.assertEqual(deps["lock_sha256"], bundle.sha256(bundle.git(
            bundle.ROOT, "show", f"{self.revision}:tests/requirements.txt")))
        self.assertTrue(deps["dependencies"])
        self.assertIn("VERIFICATION_ONLY", deps["scope"])

    def test_metadata_sidecars_and_archive_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bundle"
            bundle.write_bundle(bundle.ROOT, self.revision, output, include_metadata=True)
            sidecars = (output / "METADATA-SHA256SUMS").read_text().splitlines()
            self.assertEqual(len(sidecars), 3)
            for entry in sidecars:
                digest, name = entry.split("  ", 1)
                self.assertEqual(digest, bundle.sha256((output / name).read_bytes()))
            with self.assertRaisesRegex(ValueError, "archive does not match"):
                bundle.review_metadata(bundle.ROOT, self.revision, b"wrong archive")

    def test_verification_lock_requires_pinned_hashes(self):
        digest = "a" * 64
        valid = f"example==1.0 --hash=sha256:{digest}\n".encode()
        entries = bundle.parse_verification_lock(valid)
        self.assertEqual(entries[0]["version"], "1.0")
        self.assertEqual(entries[0]["allowed_wheel_sha256"], [digest])
        for raw in (b"example>=1\n", b"example==1\n", valid + valid,
                    b"example==1 --hash=sha256:wrong\n", b"example==1 \\\n"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    bundle.parse_verification_lock(raw)


if __name__ == "__main__":
    unittest.main()
