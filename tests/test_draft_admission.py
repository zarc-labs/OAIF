from pathlib import Path
import subprocess
import unittest
from governance.draft_admission import build_report

ROOT = Path(__file__).resolve().parents[1]


class DraftAdmissionTests(unittest.TestCase):
    def test_exact_revision_and_blocked_status(self):
        revision = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        report = build_report(ROOT,revision)
        self.assertEqual(report["status"],"BLOCKED")
        self.assertEqual(report["source_commit"],revision)
        self.assertFalse(report["production_publication_authorized"])
        self.assertEqual(report["summary"]["draft_contracts"],len(report["contracts"]))
        self.assertEqual(report["summary"]["review_execution_pass"],0)
        self.assertTrue(all(not r["normative_admission"] and r["rights_clearance"]=="NOT_RECORDED"
                            for r in report["contracts"]))
        with self.assertRaises(ValueError):
            build_report(ROOT,revision,{"source_commit":"0"*40})
