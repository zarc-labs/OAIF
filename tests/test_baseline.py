"""Freeze integrity and full tracked inventory; no approval is inferred."""
import copy
import subprocess
import unittest
from jsonschema import Draft202012Validator
from oaif.baseline import MANIFEST, build, verify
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
