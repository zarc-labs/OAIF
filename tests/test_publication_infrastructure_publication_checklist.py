# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""publication-infrastructure review tests for the draft publication checklist validator."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from governance.build_review_bundle import ROOT
from governance.publication_checklist import (
    OWNER_GATED_ITEMS, SCHEMA, validate_checklist,
)
from governance.release_manifest import build_manifest
from governance.sbom_generator import build_sbom
from governance.provenance_recorder import record_provenance


def head_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   text=True).strip()


def write_checklist(directory, revision, manifest=True, sbom=True, provenance=True):
    directory = Path(directory)
    entries = {}
    if manifest:
        name = "release-manifest.json"
        (directory / name).write_bytes(build_manifest(ROOT, revision))
        entries["release_manifest"] = name
    if sbom:
        name = "sbom.spdx.json"
        (directory / name).write_bytes(build_sbom(ROOT, revision))
        entries["sbom"] = name
    if provenance and manifest:
        subject = "release-manifest.json"
        name = "provenance.json"
        (directory / name).write_bytes(record_provenance(
            ROOT, revision, directory / subject))
        entries["provenance"] = name
        entries["subject_file"] = subject
    checklist = {"schema": SCHEMA, "source_commit": revision,
                 "normative_admission": False, **entries}
    (directory / "publication-checklist.json").write_text(
        json.dumps(checklist, indent=2, sort_keys=True) + "\n", encoding="utf-8",
        newline="\n")
    return directory


class PublicationChecklistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()

    def test_complete_draft_directory_reports_draft_complete(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision)
            report = validate_checklist(ROOT, self.revision, directory)
        self.assertEqual(report["status"], "DRAFT_CHECKLIST_COMPLETE")
        self.assertFalse(report["publication_authorized"])
        self.assertFalse(report["production_publication_authorized"])
        self.assertFalse(report["normative_admission"])
        self.assertEqual(report["rights_clearance"], "NOT_RECORDED")
        for name in ("release_manifest_verified", "sbom_verified",
                     "provenance_verified", "licensing_policy_reference_pins"):
            self.assertEqual(report["items"][name]["status"], "PASS", name)
        for name in OWNER_GATED_ITEMS:
            self.assertEqual(report["items"][name]["status"], "NOT_RECORDED", name)

    def test_missing_sbom_reports_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision, sbom=False)
            report = validate_checklist(ROOT, self.revision, directory)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["items"]["sbom_verified"]["status"], "FAIL")
        self.assertEqual(report["items"]["release_manifest_verified"]["status"], "PASS")

    def test_missing_manifest_and_provenance_report_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision, manifest=False)
            report = validate_checklist(ROOT, self.revision, directory)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["items"]["release_manifest_verified"]["status"], "FAIL")
        self.assertEqual(report["items"]["provenance_verified"]["status"], "FAIL")

    def test_tampered_manifest_fails_verification(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision)
            path = directory / "release-manifest.json"
            parsed = json.loads(path.read_text(encoding="utf-8"))
            parsed["content_digest"] = "0" * 64
            path.write_text(json.dumps(parsed, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8", newline="\n")
            report = validate_checklist(ROOT, self.revision, directory)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["items"]["release_manifest_verified"]["status"], "FAIL")
        self.assertEqual(report["items"]["provenance_verified"]["status"], "FAIL")

    def test_wrong_revision_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision)
            other = subprocess.check_output(["git", "rev-parse", "HEAD~1"], cwd=ROOT,
                                            text=True).strip()
            with self.assertRaises(ValueError):
                validate_checklist(ROOT, other, directory)

    def test_incomplete_checklist_cli_fails(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision, sbom=False)
            proc = subprocess.run(
                [sys.executable, "-m", "governance.publication_checklist",
                 "--commit", self.revision, "--directory", str(directory)],
                cwd=ROOT, capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)["status"], "INCOMPLETE")

    def test_provenance_must_identify_the_verified_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision)
            subject = directory / "other.json"
            subject.write_text("{}", encoding="utf-8")
            (directory / "provenance.json").write_bytes(record_provenance(
                ROOT, self.revision, subject))
            path = directory / "publication-checklist.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["subject_file"] = subject.name
            path.write_text(json.dumps(record), encoding="utf-8")
            report = validate_checklist(ROOT, self.revision, directory)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["items"]["provenance_verified"]["status"], "FAIL")

    def test_main_require_publication_exits_two(self):
        with tempfile.TemporaryDirectory() as d:
            directory = write_checklist(d, self.revision)
            proc = subprocess.run(
                [sys.executable, "-m", "governance.publication_checklist",
                 "--commit", self.revision, "--directory", str(directory),
                 "--require-publication"],
                cwd=ROOT, capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertFalse(report["publication_authorized"])


if __name__ == "__main__":
    unittest.main()