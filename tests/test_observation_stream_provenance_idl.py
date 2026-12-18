# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Programme D track observation-stream draft IDL alignment and hygiene checks.

Review-only, draft, non-normative. The envelope IDL v1 itself is not owned or
modified by this track; the extension IDL only extends it.
"""
import json
from pathlib import Path
import unittest

from conformance import observation_extensions as extensions
from metamodel import epoch_model

ROOT = Path(__file__).resolve().parents[1]
IDL = ROOT / "idl" / "draft-observation-provenance-v1.json"
ENVELOPE_IDL = ROOT / "idl" / "draft-observation-envelope-v1.json"
STREAM_FIXTURE = ROOT / "test-vectors" / "d04-epoch-stream-v1.json"
EXTENSION_FIXTURE = ROOT / "test-vectors" / "d04-observation-provenance-v1.json"
OWNED_NEW_FILES = [
    "docs/track-reports/observation-stream-ownership.json",
    "docs/track-reports/observation-stream-track-report.md",
    "metamodel/epoch_model.mjs",
    "metamodel/epoch_model.py",
    "metamodel/check_epoch_model.mjs",
    "conformance/observation_extensions.mjs",
    "conformance/observation_extensions.py",
    "conformance/check_observation_stream.mjs",
    "conformance/check_observation_stream.py",
    "idl/draft-observation-provenance-v1.json",
    "test-vectors/d04-epoch-stream-v1.json",
    "test-vectors/d04-observation-provenance-v1.json",
    "tests/test_observation_stream_epoch_model.py",
    "tests/test_observation_stream_observation_extensions.py",
    "tests/test_observation_stream_provenance_idl.py",
]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ProvenanceIdlTests(unittest.TestCase):
    def test_idl_is_review_only_and_extends_envelope_v1(self):
        idl = load(IDL)
        self.assertEqual(idl["status"], "REVIEW_ONLY")
        self.assertEqual(idl["contract"], "draft.oaif.observation-envelope-extension/1")
        self.assertEqual(idl["extends"], "draft.oaif.observation-envelope/1")
        self.assertEqual(idl["format"], "oaif.envelope-idl/1")
        self.assertEqual(idl["revision"], "1.0.0")

    def test_idl_numeric_and_pattern_bounds_mirror_envelope_v1(self):
        idl = load(IDL)
        envelope = load(ENVELOPE_IDL)
        self.assertEqual(idl["identifier_pattern"], envelope["identifier_pattern"])
        self.assertEqual(idl["integer_max"], envelope["integer_max"])
        self.assertEqual(idl["value_max"], envelope["value_max"])
        self.assertEqual(idl["unit"], envelope["unit"])
        self.assertEqual(idl["status_values"], envelope["status_values"])
        self.assertEqual(idl["identity_fields"], envelope["identity_fields"])
        self.assertEqual(idl["clock_variants"], envelope["clock_variants"])

    def test_idl_declares_extension_specific_fields(self):
        idl = load(IDL)
        self.assertEqual(idl["provenance_fields"], ["producer", "configuration_sha256", "upstream"])
        self.assertEqual(idl["provenance_link_fields"], ["producer", "configuration_sha256"])
        self.assertEqual(idl["restart_fields"], ["previous_epoch", "restart_id"])
        self.assertEqual(idl["provenance_chain_max"], 16)
        self.assertIn("provenance", idl["required_fields"])
        self.assertIn("restart", idl["optional_fields"])
        for field in load(ENVELOPE_IDL)["required_fields"]:
            self.assertIn(field, idl["required_fields"])

    def test_module_constants_match_idl(self):
        idl = load(IDL)
        self.assertEqual(extensions.CONTRACT, idl["contract"])
        self.assertEqual(extensions.REVISION, idl["revision"])
        self.assertEqual(extensions.VALUE_MAX, idl["value_max"])
        self.assertEqual(extensions.CHAIN_MAX, idl["provenance_chain_max"])
        self.assertEqual(extensions.MAX, idl["integer_max"])

    def test_stream_fixture_matches_stream_model_contract(self):
        fixture = load(STREAM_FIXTURE)
        self.assertEqual(fixture["contract"], epoch_model.CONTRACT)
        self.assertEqual(fixture["revision"], epoch_model.REVISION)
        self.assertEqual(fixture["status"], "REVIEW_ONLY")

    def test_extension_fixture_records_use_idl_contract(self):
        fixture = load(EXTENSION_FIXTURE)
        idl = load(IDL)
        self.assertEqual(fixture["contract"], idl["contract"])
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        for row in fixture["vectors"]:
            with self.subTest(id=row["id"]):
                self.assertEqual(row["record"]["contract"], idl["contract"])

    def test_owned_new_files_use_lf_line_endings(self):
        for relative in OWNED_NEW_FILES:
            path = ROOT / relative
            self.assertTrue(path.exists(), relative)
            data = path.read_bytes()
            with self.subTest(path=relative):
                self.assertNotIn(b"\r", data)


if __name__ == "__main__":
    unittest.main()