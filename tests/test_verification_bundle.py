# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle offline conformance bundle tests: determinism, verification, tampering.

Bundles are built from the exact HEAD commit (Git objects only), mirroring
the CI review-bundle determinism pattern; the working tree is never the
source of bundle bytes.
"""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from conformance.verification_bundle import (ARCHIVE, INDEX, build_archive, read_selected,
                                    selected_paths, verify_bundle, write_bundle)

ROOT = Path(__file__).resolve().parents[1]


def head_revision():
    return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                   text=True).strip()


class BatchReadTests(unittest.TestCase):
    def test_batch_preserves_order_and_matches_git_bytes(self):
        revision = head_revision()
        paths = list(reversed(selected_paths(ROOT, revision)))
        files = read_selected(ROOT, revision, iter(paths))
        self.assertEqual(list(files), paths)
        for path in (paths[0], paths[-1]):
            expected = subprocess.check_output(
                ["git", "--no-replace-objects", "-C", str(ROOT), "show", f"{revision}:{path}"])
            self.assertEqual(files[path], expected)

    def test_requires_exact_revision_and_literal_tracked_path(self):
        with self.assertRaises(ValueError):
            read_selected(ROOT, "HEAD", [])
        with self.assertRaises(ValueError):
            read_selected(ROOT, head_revision(), ["tests/test_d08_bundl?.py"])


class BundleDeterminismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()

    def test_two_independent_builds_are_byte_identical(self):
        paths = selected_paths(ROOT, self.revision)
        files = read_selected(ROOT, self.revision, paths)
        first = build_archive(files, self.revision, ROOT)
        second = build_archive(dict(read_selected(ROOT, self.revision, paths)),
                               self.revision, ROOT)
        self.assertEqual(first, second)
        self.assertGreater(len(first), 0)

    def test_write_bundle_twice_matches_and_verifies(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            first_dir, second_dir = base / "one", base / "two"
            write_bundle(ROOT, self.revision, first_dir)
            write_bundle(ROOT, self.revision, second_dir)
            first = (first_dir / ARCHIVE).read_bytes()
            second = (second_dir / ARCHIVE).read_bytes()
            self.assertEqual(first, second)
            sums = (first_dir / "SHA256SUMS").read_text(encoding="ascii")
            self.assertTrue(sums.startswith(hashlib.sha256(first).hexdigest()))
            report = verify_bundle(first_dir / ARCHIVE, ROOT)
            self.assertEqual(report["status_summary"], "PASS")
            self.assertEqual(report["archive_sha256"],
                             hashlib.sha256(first).hexdigest())

    def test_output_directory_must_be_new(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "bundle"
            write_bundle(ROOT, self.revision, target)
            with self.assertRaises(FileExistsError):
                write_bundle(ROOT, self.revision, target)

    def test_exact_commit_required(self):
        with self.assertRaises(ValueError):
            selected_paths(ROOT, "main")


class BundleContentTests(unittest.TestCase):
    def test_bundle_contains_required_review_inputs(self):
        revision = head_revision()
        paths = selected_paths(ROOT, revision)
        self.assertIn("requirements/draft-increment-01/candidates.json", paths)
        self.assertIn("requirements/draft-increment-01/review-evidence-index.json", paths)
        self.assertTrue(any(p.startswith("test-vectors/d08-golden-") for p in paths))
        self.assertTrue(any(p.startswith("conformance/verification_") for p in paths))

    def test_verify_rejects_tampered_member(self):
        revision = head_revision()
        paths = selected_paths(ROOT, revision)
        files = read_selected(ROOT, revision, paths)
        raw = build_archive(files, revision, ROOT)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
        target = next(name for name in sorted(members)
                      if name.startswith("test-vectors/d08-golden-"))
        mutated = dict(members)
        mutated[target] = members[target] + b" "
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for name in sorted(mutated):
                entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                entry.compress_type = zipfile.ZIP_STORED
                archive.writestr(entry, mutated[name])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ARCHIVE
            path.write_bytes(output.getvalue())
            with self.assertRaises(ValueError):
                verify_bundle(path, ROOT)

    def test_verify_rejects_missing_required_input(self):
        revision = head_revision()
        paths = [p for p in selected_paths(ROOT, revision)
                 if not p.startswith("requirements/")]
        files = read_selected(ROOT, revision, paths)
        raw = build_archive(files, revision, ROOT)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ARCHIVE
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                verify_bundle(path, ROOT)

    def test_index_is_review_only_and_sorted(self):
        revision = head_revision()
        paths = selected_paths(ROOT, revision)
        files = read_selected(ROOT, revision, paths)
        raw = build_archive(files, revision, ROOT)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            index = json.loads(archive.read(INDEX).decode("utf-8"))
        self.assertEqual(index["schema"], "oaif.d08-conformance-bundle/1")
        self.assertEqual(index["status"], "REVIEW_ONLY")
        self.assertIs(index["normative_admission"], False)
        self.assertEqual(index["production_qualification"], "NOT RUN")
        names = list(index["files"])
        self.assertEqual(names, sorted(names))


if __name__ == "__main__":
    unittest.main()