"""Freeze integrity and full tracked inventory; no approval is inferred."""
import copy
import subprocess
import unittest
from jsonschema import Draft202012Validator
from oaif.baseline import MANIFEST, verify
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
