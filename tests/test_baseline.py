"""Freeze integrity and full tracked inventory; no approval is inferred."""
import copy
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock
from jsonschema import Draft202012Validator
from oaif.baseline import MANIFEST, build, verify, write
from oaif.contract import ROOT, InvalidContract, load, read_local_schema


class BaselineChecks(unittest.TestCase):
    def test_exact_frozen_inventory(self):
        Draft202012Validator.check_schema(read_local_schema("baseline.schema.json"))
        report = load(ROOT / MANIFEST)
        outcome = verify(report)
        self.assertEqual(outcome["status"], "FROZEN_REVIEW_CANDIDATE")
        self.assertEqual(outcome["release_eligibility"], "BLOCKED")
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        self.assertEqual(set(tracked) - {"", MANIFEST}, {e["path"] for e in report["files"]})

    def test_reject_modified_baseline_record(self):
        report = load(ROOT / MANIFEST)
        for field, value in (("sha256", "0"*64), ("path", "../outside"), ("size", 0)):
            changed = copy.deepcopy(report)
            changed["files"][0][field] = value
            with self.assertRaises(InvalidContract):
                verify(changed)

    def test_builder_reproduces_the_recorded_inventory(self):
        report = load(ROOT / MANIFEST)
        built = build(report["prior_ci_run"], report["prior_ci_tests"])
        self.assertEqual(built["files"], report["files"])
        self.assertEqual(built["counts"], report["counts"])
        self.assertEqual(built["format"], report["format"])
        self.assertEqual(built["status"], report["status"])

    def test_builder_is_deterministic(self):
        report = load(ROOT / MANIFEST)
        first = build(report["prior_ci_run"], report["prior_ci_tests"])
        second = build(report["prior_ci_run"], report["prior_ci_tests"])
        self.assertEqual(first, second)
        paths = [entry["path"] for entry in first["files"]]
        self.assertEqual(paths, sorted(set(paths)))

    def test_manifest_bytes_are_lf_only(self):
        raw = (ROOT / MANIFEST).read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))

    def test_builder_refuses_unmeasured_ci_facts(self):
        for prior_run, prior_tests in ((0, 83), (None, 83), (50424937942, 0),
                                       (50424937942, None), (True, 83), (50424937942, True)):
            with self.assertRaises(InvalidContract):
                build(prior_run, prior_tests)

    def test_fbw_ci_facts_are_refused_before_any_git_call(self):
        # The measured facts are checked first, so a refusal cannot touch the tree.
        with mock.patch("oaif.baseline._git", return_value=b"") as probe:
            for pair in ((0, 220), (-1, 220), (None, 220), ("50462631142", 220),
                         (1.5, 220), (True, 220), (50462631142, 0), (50462631142, -3),
                         (50462631142, None), (50462631142, "220"), (50462631142, 22.0),
                         (50462631142, True)):
                with self.subTest(prior_ci_run=pair[0], prior_ci_tests=pair[1]):
                    with self.assertRaises(InvalidContract):
                        build(pair[0], pair[1])
            probe.assert_not_called()

    def test_fbw_dirty_tracked_tree_is_refused_before_the_walk(self):
        calls = []

        def spy(*args):
            calls.append(args)
            return b" M oaif/baseline.py\n"

        with mock.patch("oaif.baseline._git", side_effect=spy):
            with self.assertRaises(InvalidContract):
                build(50462631142, 220)
        self.assertEqual(calls, [("status", "--porcelain", "--untracked-files=no")],
                         "a dirty tree must be refused before the inventory is walked")

    def test_fbw_short_revision_survives_the_builder_and_fails_the_record(self):
        # Measured: build() performs no revision-shape validation; the 40-hex rule is
        # enforced by the schema that verify() applies inside write().
        report = load(ROOT / MANIFEST)
        settled = build(report["prior_ci_run"], report["prior_ci_tests"])
        for label, revision in (("short", report["source_revision"][:8]),
                                ("uppercase", report["source_revision"].upper()),
                                ("empty", ""), ("padded", report["source_revision"] + "0")):
            candidate = copy.deepcopy(settled)
            candidate["source_revision"] = revision
            self.assertEqual(build(report["prior_ci_run"], report["prior_ci_tests"],
                                   revision)["source_revision"], revision, label)
            with self.subTest(revision=label):
                with self.assertRaises(InvalidContract):
                    verify(candidate)

    def test_fbw_verify_runs_before_any_bytes_are_written(self):
        # write() echoes the revision it pinned, so the stub must look like a real build().
        manifest = {"format": "oaif.baseline/2.0.0",
                    "source_revision": "a" * 40,
                    "files": [{"path": "a", "sha256": "0" * 64, "size": 1}]}
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            target = root / "candidate.json"
            seen = []

            def record(report):
                seen.append((report, target.exists()))
                return {"status": "FROZEN_REVIEW_CANDIDATE"}

            with mock.patch("oaif.baseline.ROOT", root), \
                 mock.patch("oaif.baseline.build", return_value=manifest) as built, \
                 mock.patch("oaif.baseline.verify", side_effect=record):
                outcome = write(1, 1, "a" * 40, "candidate.json")
            self.assertEqual(built.call_args.args, (1, 1, "a" * 40))
            self.assertEqual([existed for _, existed in seen], [False],
                             "the record was not verified before the bytes landed")
            self.assertEqual(seen[0][0], manifest)
            self.assertTrue(target.is_file())
            self.assertEqual(target.read_bytes(),
                             (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
            self.assertEqual(outcome["files_pinned"], len(manifest["files"]))

    def test_fbw_refusal_leaves_an_existing_record_untouched(self):
        original = (ROOT / MANIFEST).read_bytes()[:256]
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            target = root / "candidate.json"
            target.write_bytes(original)
            with mock.patch("oaif.baseline.ROOT", root), \
                 mock.patch("oaif.baseline.build", return_value={"files": []}), \
                 mock.patch("oaif.baseline.verify", side_effect=InvalidContract("refused")):
                with self.assertRaises(InvalidContract):
                    write(1, 1, "a" * 40, "candidate.json")
            self.assertEqual(target.read_bytes(), original,
                             "a refused write truncated the record it replaces")

    def test_fbw_out_target_outside_the_repository_is_refused(self):
        # The freeze record is a repository artifact; a caller-supplied target must not
        # be able to land it elsewhere, and no platform path syntax may bypass that.
        manifest = {"format": "oaif.baseline/2.0.0", "source_revision": "a" * 40, "files": []}
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for declared in ("../outside.json", "/tmp/outside.json", "sub/../../escape.json",
                             "sub\\..\\escape.json"):
                with self.subTest(target=declared), \
                     mock.patch("oaif.baseline.ROOT", root), \
                     mock.patch("oaif.baseline.build", return_value=manifest), \
                     mock.patch("oaif.baseline.verify", return_value={}):
                    with self.assertRaises(InvalidContract):
                        write(1, 1, "a" * 40, declared)
            self.assertEqual(list(root.iterdir()), [],
                             "a refused target still received manifest bytes")
