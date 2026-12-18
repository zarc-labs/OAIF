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

from conformance.verification_bundle import (ARCHIVE, EXECUTIONS, INDEX, bundle_index,
                                    bundle_status, build_archive, check_records,
                                    execution_records, json_bytes, read_selected,
                                    require_execution_fields, selected_paths, verify_bundle,
                                    write_bundle)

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
            # No execution report was supplied, so the archive is intact but no
            # check run proves the members were exercised: PASS is unavailable.
            self.assertEqual(report["declared_status_summary"], "INCOMPLETE")
            self.assertEqual(report["status_summary"], "INCOMPLETE")
            self.assertEqual(report["members_executed"], 0)
            self.assertTrue(report["digest_integrity_only"])
            self.assertGreater(report["blocker_count"], 0)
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


def rebuild_bundle(members):
    """Re-serialize bundle members with the fixed deterministic entry shape."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, raw in sorted(members.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_STORED
            archive.writestr(entry, raw)
    return output.getvalue()


def executed_evidence(revision, files, consumes=None):
    """One synthetic executed-check row bound to ``revision`` (shape of a real report)."""
    targets = sorted(files) if consumes is None else consumes
    return {"source_commit": revision,
            "rows": [{"harness": "synthetic:test_check", "executed": True,
                     "exit_code": 0, "consumes": targets}]}


class BundleExecutionEvidenceTests(unittest.TestCase):
    """Bundles are only as strong as the run that produced them (OAIF-REQ-C030)."""

    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()
        cls.paths = selected_paths(ROOT, cls.revision)
        cls.files = read_selected(ROOT, cls.revision, cls.paths)

    def test_build_without_execution_reports_cannot_claim_pass(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C030 (see conformance/verification_disposition.py).
        index = bundle_index(self.files, self.revision, ROOT)
        self.assertEqual(index["status_summary"], "INCOMPLETE")
        self.assertEqual(index["execution_evidence"]["records_present"], False)
        self.assertEqual(index["execution_evidence"]["members_executed"], 0)
        self.assertEqual(index["execution_evidence"]["members_total"], len(self.files))
        self.assertEqual(index["execution_evidence"]["blockers"],
                        [f"no executed check consumed this member: {path}"
                         for path in sorted(self.files)])
        self.assertTrue(all(row["executed"] is False and row["exit_code"] is None
                            and row["source_commit"] is None
                            and row["fixture_sha256"] == {}
                            for row in index["files"].values()))
        with zipfile.ZipFile(io.BytesIO(build_archive(self.files, self.revision, ROOT))) as zip_:
            evidence = json.loads(zip_.read(EXECUTIONS).decode("utf-8"))
            self.assertEqual(evidence["records"], index["files"])
            self.assertEqual(evidence["status_summary"], "INCOMPLETE")
            self.assertEqual(evidence["source_commit"], self.revision)
        with tempfile.TemporaryDirectory() as directory:
            summary = write_bundle(ROOT, self.revision, Path(directory) / "bundle")
            self.assertEqual(summary["status_summary"], "INCOMPLETE")
            self.assertEqual(summary["members_executed"], 0)
            self.assertEqual(summary["execution_reports"], [])

    def test_every_member_must_be_consumed_for_pass(self):
        # The gate is not decorative in the other direction either: a fully
        # executed, digest-bound record set is the only way to reach PASS.
        complete = bundle_status(execution_records(self.files,
                                                   executed_evidence(self.revision, self.files)))
        self.assertEqual(complete, ("PASS", []))
        partial = dict(execution_records(self.files, executed_evidence(self.revision, self.files)))
        dropped = sorted(partial)[0]
        partial[dropped] = dict(partial[dropped], executed=False, exit_code=None,
                                source_commit=None, harnesses=[], fixture_sha256={})
        status, blockers = bundle_status(partial)
        self.assertEqual(status, "INCOMPLETE")
        self.assertIn(f"no executed check consumed this member: {dropped}", blockers)
        failing = execution_records(self.files, {"source_commit": self.revision, "rows": [
            {"harness": "synthetic:test_check", "executed": True, "exit_code": 1,
             "consumes": sorted(self.files)}]})
        self.assertEqual(bundle_status(failing)[0], "INCOMPLETE")

    def test_execution_report_shape_is_enforced(self):
        for name, report in (
            ("no commit", {"results": [{"name": "a", "exit_code": 0}]}),
            ("symbolic commit", {"source_commit": "HEAD",
                                 "results": [{"name": "a", "exit_code": 0}]}),
            ("no checks", {"source_commit": self.revision, "results": []}),
        ):
            with self.subTest(name), self.assertRaises(ValueError):
                check_records(name, json.dumps(report).encode())
        commit, rows = check_records("run_review", json.dumps(
            {"source_commit": self.revision,
             "fixture_and_specification_sha256": {"docs/x.md": "0" * 64},
             "results": [{"name": "spec", "exit_code": 0}]}).encode())
        self.assertEqual(commit, self.revision)
        self.assertEqual(rows, [{"harness": "run_review:spec", "executed": True,
                                 "exit_code": 0, "consumes": ["docs/x.md"]}])
        _, crosslang = check_records("crosslang", json.dumps(
            {"source_commit": self.revision,
             "checks": [{"name": "python", "exit_code": 0,
                         "vector_sources": ["test-vectors/d08-golden-numeric-v1.json"]}]}).encode())
        self.assertEqual(crosslang[0]["consumes"],
                         ["test-vectors/d08-golden-numeric-v1.json"])

    def test_reports_bound_to_other_commits_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            other = {"source_commit": "0" * 40,
                     "checks": [{"name": "python", "exit_code": 0, "vector_sources": []}]}
            first = base / "one.json"
            first.write_text(json.dumps(other), encoding="utf-8")
            with self.assertRaises(ValueError):
                write_bundle(ROOT, self.revision, base / "out", [first])
            second = base / "two.json"
            second.write_text(json.dumps({"source_commit": self.revision,
                                          "checks": [{"name": "js", "exit_code": 0,
                                                      "vector_sources": []}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                write_bundle(ROOT, self.revision, base / "out2", [first, second])
            third = base / "three.json"
            third.write_text(json.dumps({"source_commit": "1" * 40, "checks": []}),
                             encoding="utf-8")
            with self.assertRaises(ValueError):
                write_bundle(ROOT, self.revision, base / "out3", [third])

    def test_verify_revalidates_execution_fields_not_only_digests(self):
        raw = build_archive(self.files, self.revision, ROOT)
        with zipfile.ZipFile(io.BytesIO(raw)) as zip_:
            members = {name: zip_.read(name) for name in zip_.namelist()}
        index = json.loads(members[INDEX].decode("utf-8"))
        problems = require_execution_fields(index, dict(self.files))
        self.assertEqual(len(problems), len(self.files))
        self.assertTrue(all("not executed" in problem for problem in problems))
        # Forge a PASS claim: every member asserts a clean, commit-bound run whose
        # recorded fixture is absent from the archive. verify must refuse it.
        forged_commit = "0" * 40
        for row in index["files"].values():
            row.update({"executed": True, "exit_code": 0, "source_commit": index["source_commit"],
                        "harnesses": ["synthetic:test_check"],
                        "fixture_sha256": {"test-vectors/not-in-bundle.json": "0" * 64}})
        index["status_summary"] = "PASS"
        index["execution_evidence"] = dict(index["execution_evidence"],
                                          records_present=True, members_executed=len(index["files"]),
                                          blockers=[], bound_to_source_commit=False,
                                          report_source_commit=forged_commit)
        members[INDEX] = json_bytes(index)
        members[EXECUTIONS] = json_bytes({"schema": index["execution_evidence"]["schema"],
                                              "source_commit": index["source_commit"],
                                              "records": index["files"],
                                              "status_summary": "PASS"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ARCHIVE
            path.write_bytes(rebuild_bundle(members))
            with self.assertRaises(ValueError):
                verify_bundle(path, ROOT)

    def test_mismatched_record_sets_are_refused(self):
        raw = build_archive(self.files, self.revision, ROOT)
        with zipfile.ZipFile(io.BytesIO(raw)) as zip_:
            members = {name: zip_.read(name) for name in zip_.namelist()}
        index = json.loads(members[INDEX].decode("utf-8"))
        # Claim an executed record in the index while the evidence member keeps
        # the honest unexecuted record: the two must agree exactly.
        victim = sorted(index["files"])[0]
        index["files"][victim]["executed"] = True
        members[INDEX] = json_bytes(index)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ARCHIVE
            path.write_bytes(rebuild_bundle(members))
            with self.assertRaises(ValueError):
                verify_bundle(path, ROOT)
        del members[EXECUTIONS]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ARCHIVE
            path.write_bytes(rebuild_bundle(members))
            with self.assertRaises(ValueError):
                verify_bundle(path, ROOT)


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