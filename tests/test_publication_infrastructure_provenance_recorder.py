# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""publication-infrastructure review tests for the deterministic unsigned provenance recorder."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from governance.build_review_bundle import ROOT, sha256
from governance.provenance_recorder import (
    RECORDER_PATH, record_provenance, verify_provenance,
)


def head_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   text=True).strip()


class ProvenanceRecorderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()

    def _subject(self, directory):
        path = Path(directory) / "subject.bin"
        path.write_bytes(b"oaif publication-infrastructure provenance test subject\n")
        return path

    def test_record_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            subject = self._subject(d)
            first = record_provenance(ROOT, self.revision, subject)
            second = record_provenance(ROOT, self.revision, subject)
        self.assertEqual(first, second)
        self.assertNotIn(b"\r", first)

    def test_round_trip_verify_passes(self):
        with tempfile.TemporaryDirectory() as d:
            subject = self._subject(d)
            raw = record_provenance(ROOT, self.revision, subject)
            path = Path(d) / "provenance.json"
            path.write_bytes(raw)
            report = verify_provenance(ROOT, self.revision, subject, path.read_bytes())
        self.assertTrue(report["verified"])
        self.assertEqual(report["subject_sha256"], sha256(b"oaif publication-infrastructure provenance test subject\n"))

    def test_wrong_subject_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            raw = record_provenance(ROOT, self.revision, self._subject(d))
            other = Path(d) / "other.bin"
            other.write_bytes(b"different bytes\n")
            with self.assertRaises(ValueError):
                verify_provenance(ROOT, self.revision, other, raw)

    def test_boundary_fields_stay_unsigned_and_non_normative(self):
        with tempfile.TemporaryDirectory() as d:
            parsed = json.loads(record_provenance(ROOT, self.revision,
                                                  self._subject(d)).decode("utf-8"))
        self.assertEqual(parsed["schema"], "oaif.d09-review-provenance/1")
        self.assertEqual(parsed["status"], "UNSIGNED_REVIEW_PROVENANCE")
        self.assertEqual(parsed["signature"], "NONE")
        self.assertEqual(parsed["source_authentication"], "NOT VERIFIED")
        self.assertEqual(parsed["rights_clearance"], "NOT_RECORDED")
        self.assertFalse(parsed["normative_admission"])
        self.assertFalse(parsed["production_publication_authorized"])
        self.assertEqual(parsed["source_commit"], self.revision)
        self.assertEqual(parsed["builder"]["path"], RECORDER_PATH)
        self.assertEqual(parsed["builder"]["executed_sha256"],
                         sha256(Path(ROOT / RECORDER_PATH).read_bytes()))

    def test_committed_tree_subject_is_matched(self):
        # governance/provenance_recorder.py is committed at the tested revision.
        tracked = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", self.revision, "--",
             RECORDER_PATH], cwd=ROOT, text=True).strip()
        self.assertEqual(tracked, RECORDER_PATH)
        subject = ROOT / RECORDER_PATH
        parsed = json.loads(record_provenance(ROOT, self.revision,
                                              subject).decode("utf-8"))
        self.assertTrue(parsed["subject"]["present_in_committed_tree"])
        self.assertTrue(parsed["subject"]["matches_committed_tree"])

    def test_missing_subject_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                record_provenance(ROOT, self.revision, Path(d) / "absent.bin")


if __name__ == "__main__":
    unittest.main()