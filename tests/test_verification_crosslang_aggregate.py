# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle cross-language aggregator logic tests (no toolchain execution here;
the aggregator CLI is a separate gate run)."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import conformance.verification_crosslang_aggregate as AGG
from conformance.verification_crosslang_aggregate import (CHECKS, DEPENDENCIES, TOOLS,
                                                 aggregate, binary32_count,
                                                 golden_total, verify)

ROOT = Path(__file__).resolve().parents[1]


class CheckDeclarationTests(unittest.TestCase):
    def test_languages_are_covered(self):
        languages = {language for language, _cmd, _src, _mk in CHECKS.values()}
        self.assertEqual(languages, {"python", "javascript", "c11"})

    def test_every_referenced_vector_source_exists(self):
        for name, (_language, _command, sources, _markers) in CHECKS.items():
            with self.subTest(check=name):
                self.assertTrue(sources)
                for source in sources:
                    self.assertTrue((ROOT / source).is_file(), source)

    def test_no_duplicate_vector_ownership(self):
        # The aggregator must reference shared vectors, never re-declare them.
        for name, (_language, _command, sources, _markers) in CHECKS.items():
            with self.subTest(check=name):
                for source in sources:
                    self.assertTrue(source.startswith("test-vectors/"))

    def test_golden_total_matches_files(self):
        total = 0
        for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
            total += len(json.loads(path.read_text(encoding="utf-8"))["vectors"])
        self.assertEqual(golden_total(), total)
        self.assertGreater(total, 0)

    def test_tool_and_dependency_declarations_reference_known_checks(self):
        for name in TOOLS:
            self.assertIn(name, CHECKS)
        for name, modules in DEPENDENCIES.items():
            self.assertIn(name, CHECKS)
            self.assertTrue(modules)


class VerifyEvidenceTests(unittest.TestCase):
    def test_unittest_evidence_accepted(self):
        result = {"name": "py-numeric", "status": "PASS", "exit_code": 0,
                  "stdout": ".....\nRan 12 tests in 0.500s\n\nOK\n", "stderr": ""}
        verified = verify("py-numeric", dict(result))
        self.assertEqual(verified["status"], "PASS")
        self.assertEqual(verified["evidence"]["tests_executed"], 12)

    def test_unittest_evidence_rejected_when_missing(self):
        result = {"name": "py-numeric", "status": "PASS", "exit_code": 0,
                  "stdout": "no summary here", "stderr": ""}
        verified = verify("py-numeric", dict(result))
        self.assertEqual(verified["status"], "FAIL")

    def test_line_marker_count_must_match_fixture(self):
        prefix = "Binary32 JavaScript vectors passed: "
        count = binary32_count()
        good = {"name": "js-binary32", "status": "PASS", "exit_code": 0,
                "stdout": prefix + str(count) + "\n", "stderr": ""}
        bad = {"name": "js-binary32", "status": "PASS", "exit_code": 0,
               "stdout": prefix + "3\n", "stderr": ""}
        self.assertEqual(verify("js-binary32", dict(good))["status"], "PASS")
        self.assertEqual(verify("js-binary32", dict(bad))["status"], "FAIL")

    def test_failed_process_is_not_verified_as_pass(self):
        result = {"name": "js-observation", "status": "FAIL", "exit_code": 1,
                  "detail": "exit code 1", "stdout": "", "stderr": ""}
        verified = verify("js-observation", dict(result))
        self.assertEqual(verified["status"], "FAIL")


class AggregateStructureTests(unittest.TestCase):
    def test_empty_selection_claims_nothing(self):
        # Hardened gate: an aggregate that executed no check used to report PASS.
        # Zero results is the weakest possible evidence, so it now claims nothing.
        first = aggregate([])
        second = aggregate([])
        self.assertNotEqual(first["status_summary"], "PASS")
        self.assertEqual(first["status_summary"], "NOT_CLAIMED")
        self.assertEqual(first["checks_selected"], 0)
        self.assertEqual(first["checks_executed"], 0)
        self.assertEqual(first["checks"], [])
        self.assertIn("no checks selected", " ".join(first["blockers"]))
        self.assertTrue(first["cross_language_claim"].startswith("REFUSED:"))
        self.assertEqual(first["normative_admission"], False)
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))

    def test_no_git_revision_refuses_a_cross_language_claim(self):
        # Unattributable results may never become a cross-language claim, and no
        # check may be reported as executed when nothing can be hashed.
        original = AGG.revision_binding
        try:
            AGG.revision_binding = lambda root=None: (None, None, None)
            report = AGG.aggregate(sorted(CHECKS), root=ROOT)
        finally:
            AGG.revision_binding = original
        self.assertEqual(report["status_summary"], "INCOMPLETE")
        self.assertNotEqual(report["status_summary"], "PASS")
        self.assertIsNone(report["source_commit"])
        self.assertEqual(report["attribution"], "UNATTRIBUTED_NO_GIT_REVISION")
        self.assertTrue(report["cross_language_claim"].startswith("REFUSED:"))
        self.assertEqual(report["fixture_sha256"], {})
        for row in report["checks"]:
            with self.subTest(check=row["name"]):
                self.assertEqual(row["status"], "NOT_RUN")
                self.assertFalse(row["executed"])
                self.assertIsNone(row["exit_code"])
                self.assertIn("unattributable", row["detail"])

    def test_dirty_tracked_tree_is_refused_without_executing_anything(self):
        # A dirty tree means the bytes a reviewer hashes are not the bytes that ran.
        original_binding = AGG.revision_binding
        original_extract = AGG.extract
        calls = []
        try:
            AGG.revision_binding = lambda root=None: ("a" * 40, "b" * 40, True)
            def refuse_extract(commit, root=None):
                calls.append(commit)
                raise AssertionError("extract must not run on a dirty tracked tree")
            AGG.extract = refuse_extract
            report = AGG.aggregate(sorted(CHECKS), root=ROOT)
        finally:
            AGG.revision_binding = original_binding
            AGG.extract = original_extract
        self.assertEqual(report["status_summary"], "INCOMPLETE")
        self.assertTrue(report["tracked_worktree_dirty"])
        self.assertEqual(report["attribution"], "REFUSED_DIRTY_TRACKED_WORKTREE")
        self.assertEqual(report["checks_executed"], 0)
        self.assertEqual(calls, [])
        for row in report["checks"]:
            with self.subTest(check=row["name"]):
                self.assertEqual(row["status"], "NOT_RUN")
                self.assertIn("dirty", row["detail"])
        self.assertTrue(report["cross_language_claim"].startswith("REFUSED:"))

    def test_pass_shape_without_fixture_digests_claims_nothing(self):
        # Every selected check "passes" but the extracted tree exposes no fixture to
        # hash: the claim must still be withheld, because nothing ties the run to bytes.
        original_binding = AGG.revision_binding
        original_extract = AGG.extract
        original_run = AGG.run_check
        empty = Path(tempfile.mkdtemp(prefix="oaif-crosslang-negative-"))
        try:
            AGG.revision_binding = lambda root=None: ("e" * 40, "f" * 40, False)
            AGG.extract = lambda commit, root=None: empty
            AGG.run_check = lambda name, root, binding: {
                "name": name, "language": "python", "status": "PASS", "exit_code": 0,
                "executed": True, "vector_sources": CHECKS[name][2], "evidence": {}, **binding}
            report = AGG.aggregate(sorted(CHECKS), root=ROOT)
        finally:
            AGG.revision_binding = original_binding
            AGG.extract = original_extract
            AGG.run_check = original_run
            shutil.rmtree(empty, ignore_errors=True)
        self.assertNotEqual(report["status_summary"], "PASS")
        self.assertEqual(report["status_summary"], "NOT_CLAIMED")
        self.assertEqual(report["fixture_sha256"], {})
        self.assertIn("no fixture digests recorded", report["blockers"])
        self.assertTrue(any("no digest" in blocker for blocker in report["blockers"]))
        self.assertTrue(report["cross_language_claim"].startswith("REFUSED:"))

    def test_a_clean_exact_commit_tree_does_claim(self):
        # Positive control, so the refusals above prove a gate and not a dead branch.
        original_binding = AGG.revision_binding
        original_extract = AGG.extract
        original_run = AGG.run_check
        empty = Path(tempfile.mkdtemp(prefix="oaif-crosslang-positive-"))
        try:
            AGG.revision_binding = lambda root=None: ("e" * 40, "f" * 40, False)
            # The aggregator digests the extracted tree itself, so the fixtures have
            # to exist there; a check cannot self-attest its own digests.
            for name in sorted(CHECKS):
                for source in CHECKS[name][2]:
                    target = empty / source
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((ROOT / source).read_bytes())
            AGG.extract = lambda commit, root=None: empty
            AGG.run_check = lambda name, root, binding: {
                "name": name, "language": "python", "status": "PASS", "exit_code": 0,
                "executed": True, "vector_sources": CHECKS[name][2], "evidence": {}, **binding}
            report = AGG.aggregate(sorted(CHECKS), root=ROOT)
        finally:
            AGG.revision_binding = original_binding
            AGG.extract = original_extract
            AGG.run_check = original_run
            shutil.rmtree(empty, ignore_errors=True)
        self.assertEqual(report["status_summary"], "PASS")
        self.assertEqual(report["attribution"], "EXACT_COMMIT_AND_FIXTURE_DIGESTS")
        self.assertEqual(report["checks_executed"], len(CHECKS))
        self.assertEqual(report["cross_language_claim"], "CLAIMED_AGAINST_" + "e" * 12)
        self.assertFalse(report["blockers"])

    def test_not_run_records_are_never_marked_executed(self):
        row = AGG.not_run("probe", "python", ["test-vectors/x.json"], "probe detail",
                          {"source_commit": "c" * 40, "source_tree": "d" * 40,
                           "tracked_worktree_dirty": False,
                           "execution_source": "EXACT_COMMIT_ARCHIVE",
                           "fixture_sha256": {}})
        self.assertEqual(row["status"], "NOT_RUN")
        self.assertFalse(row["executed"])
        self.assertIsNone(row["exit_code"])
        self.assertEqual(row["source_commit"], "c" * 40)
        self.assertEqual(row["evidence"], {})


if __name__ == "__main__":
    unittest.main()