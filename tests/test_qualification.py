import copy
import hashlib
import pathlib
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.catalog import entries
from oaif.contract import InvalidContract, read_local_schema
from oaif.qualification import CAMPAIGNS, assess, template


class QualificationChecks(unittest.TestCase):
    def test_all_targets_get_blocked_template(self):
        Draft202012Validator.check_schema(read_local_schema("qualification.schema.json"))
        for entry in entries():
            with self.subTest(target=entry["id"]):
                result = assess(template(entry["id"]))
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(set(result["incomplete_campaigns"]), set(CAMPAIGNS))
                self.assertEqual(result["approval"], "NOT_ASSESSED")
        with self.assertRaises(InvalidContract):
            template("UNKNOWN")

    def test_artifacts_verified_but_approval_never_inferred(self):
        report = template("CAN-FD")
        report.update(target_version="synthetic-edition", contract={"id":"org.example.fixture","version":"1.0.0","sha256":"1"*64},
                      implementation={"name":"fixture","version":"1","source_sha256":"2"*64}, environment="synthetic local test")
        content = b"synthetic test result; not real qualification"
        report["artifacts"]["fixture"] = {"size":len(content),"sha256":hashlib.sha256(content).hexdigest()}
        for name in CAMPAIGNS:
            report["campaigns"][name] = {"state":"PASS","description":"fixture only","artifacts":["fixture"]}
        self.assertEqual(assess(report)["missing_artifact_ids"], ["fixture"])
        with tempfile.TemporaryDirectory() as directory:
            p = pathlib.Path(directory)/"artifact.txt"
            p.write_bytes(content)
            outcome = assess(report, {"fixture":p})
            self.assertEqual(outcome["status"],"EVIDENCE_PRESENT_REVIEW_REQUIRED")
            self.assertEqual(outcome["release_eligibility"],"BLOCKED")
            self.assertEqual(outcome["approval"],"NOT_ASSESSED")
            with self.assertRaises(InvalidContract):
                assess(report, {"unexpected":p})
            symlink = p.with_name("link")
            symlink.symlink_to(p)
            with self.assertRaises(InvalidContract):
                assess(report, {"fixture":symlink})
            p.write_bytes(b"tampered test")
            with self.assertRaises(InvalidContract):
                assess(report, {"fixture":p})

    def test_exact_contract_pin_and_hash(self):
        base = template("CAN-FD")
        base["contract"] = {"id":"org.example.fixture","version":"1.0.0","sha256":"1"*64}
        self.assertEqual(assess(base)["status"], "BLOCKED")
        for field, invalid in (("id","example"),("version","1"),("sha256","1"*64+"\n")):
            changed = copy.deepcopy(base)
            changed["contract"][field] = invalid
            with self.assertRaises(InvalidContract):
                assess(changed)

    def test_reject_stale_catalog_and_unsubstantiated_assertions(self):
        base = template("CAN-FD")
        changed = copy.deepcopy(base)
        changed["catalog_sha256"] = "0"*64
        with self.assertRaises(InvalidContract):
            assess(changed)
        changed = copy.deepcopy(base)
        changed["campaigns"][CAMPAIGNS[0]]["state"] = "PASS"
        with self.assertRaises(InvalidContract):
            assess(changed)
        changed = copy.deepcopy(base)
        changed["artifacts"]["unused"] = {"sha256":"0"*64,"size":0}
        with self.assertRaises(InvalidContract):
            assess(changed)
