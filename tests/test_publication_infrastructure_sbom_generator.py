# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""publication-infrastructure review tests for the deterministic SPDX-style review SBOM generator."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from governance.build_review_bundle import ROOT
from governance.sbom_generator import build_sbom, commit_timestamp, verify_sbom


def head_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   text=True).strip()


class SbomGeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()
        cls.raw = build_sbom(ROOT, cls.revision)
        cls.doc = json.loads(cls.raw.decode("utf-8"))

    def test_build_is_deterministic(self):
        self.assertEqual(self.raw, build_sbom(ROOT, self.revision))
        self.assertNotIn(b"\r", self.raw)

    def test_round_trip_verify_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sbom.spdx.json"
            path.write_bytes(self.raw)
            report = verify_sbom(ROOT, self.revision, path.read_bytes())
        self.assertTrue(report["verified"])
        self.assertEqual(report["spdxVersion"], "SPDX-2.3")

    def test_tampered_sbom_is_rejected(self):
        self.doc["files"][0]["checksums"][0]["checksumValue"] = "0" * 64
        tampered = (json.dumps(self.doc, indent=2, sort_keys=True) + "\n").encode("utf-8")
        with self.assertRaises(ValueError):
            verify_sbom(ROOT, self.revision, tampered)

    def test_spdx_shape_and_licensing_boundaries(self):
        self.assertEqual(self.doc["spdxVersion"], "SPDX-2.3")
        self.assertEqual(self.doc["dataLicense"], "CC0-1.0")
        self.assertEqual(self.doc["SPDXID"], "SPDXRef-DOCUMENT")
        self.assertIn(self.revision, self.doc["documentNamespace"])
        self.assertEqual(self.doc["creationInfo"]["created"],
                         commit_timestamp(ROOT, self.revision))
        for entry in self.doc["files"]:
            self.assertEqual(entry["licenseConcluded"], "NOASSERTION")
            self.assertEqual(entry["copyrightText"], "NOASSERTION")
            self.assertEqual(entry["licenseInfoInFiles"], ["NOASSERTION"])
        package = self.doc["packages"][0]
        self.assertEqual(package["licenseConcluded"], "NOASSERTION")
        self.assertEqual(package["licenseDeclared"], "NOASSERTION")
        self.assertEqual(package["downloadLocation"], "NOASSERTION")
        kinds = {row["relationshipType"] for row in self.doc["relationships"]}
        self.assertIn("DESCRIBES", kinds)
        self.assertIn("CONTAINS", kinds)
        self.assertEqual(len(self.doc["files"]),
                         sum(1 for row in self.doc["relationships"]
                             if row["relationshipType"] == "CONTAINS"))

    def test_no_approval_or_rights_language_is_claimed(self):
        text = self.raw.decode("utf-8").lower()
        for claim in ("rights_clearance\": \"cleared", "license_grant", "approved_release",
                      "production_qualified\": true", "normative_admission\": true"):
            self.assertNotIn(claim, text)
        self.assertIn("no license conclusion", self.doc["comment"].lower())

    def test_invalid_commit_is_rejected(self):
        with self.assertRaises(ValueError):
            build_sbom(ROOT, "not-a-commit")


if __name__ == "__main__":
    unittest.main()