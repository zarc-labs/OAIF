# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only checks for the #60 consumption pin manifest.

Verifies internal consistency of governance/consumption-pin-manifest.json and
that the immutable candidate digests match the working tree. The manifest is
preparation input only; this test never infers release authorization, consumer
acceptance or cutover.
"""
import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "governance/consumption-pin-manifest.json"
HEX40 = re.compile(r"^[a-f0-9]{40}$")
HEX64 = re.compile(r"^[a-f0-9]{64}$")


class ConsumptionPinManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_review_scope_and_revision(self):
        self.assertEqual(self.manifest["schema"], "oaif.consumption-pin-manifest/1")
        self.assertEqual(self.manifest["status"], "REVIEW_ONLY")
        self.assertIs(self.manifest["normative_admission"], False)
        self.assertEqual(self.manifest["authority"], "zarc-labs/ZARC")
        self.assertTrue(HEX40.match(self.manifest["oaif_revision"]))
        self.assertTrue(HEX40.match(self.manifest["oaif_tree"]))
        self.assertEqual(self.manifest["candidate_version"], "0.1.0-candidate.1")

    def test_immutable_candidate_digests_match_working_tree(self):
        rows = self.manifest["candidate_files"]
        self.assertEqual([row["path"] for row in rows],
                         sorted(f"candidates/0.1.0-candidate.1/{name}"
                                for name in ("LICENSE", "README.md", "delivery.json", "manifest.json")))
        for row in rows:
            data = (ROOT / row["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"], row["path"])
            self.assertEqual(len(data), row["bytes"], row["path"])
            self.assertTrue(HEX40.match(row["git_blob"]))
            self.assertTrue(HEX64.match(row["sha256"]))

    def test_registry_pin_shape(self):
        registry = self.manifest["registry"]
        self.assertEqual(registry["path"], "registry/draft-interfaces.json")
        self.assertTrue(HEX40.match(registry["git_blob"]))
        self.assertTrue(HEX64.match(registry["sha256"]))

    def test_consumer_observations_are_honest(self):
        observations = self.manifest["consumer_observations"]
        self.assertEqual(set(observations), {"zarc-labs/ZARC", "zarc-labs/ZARC-Studio"})
        for name, observation in observations.items():
            if observation == "NOT_VERIFIED_SIBLING_ABSENT":
                continue
            self.assertIsInstance(observation, dict)
            self.assertTrue(HEX40.match(observation["commit"]))
            pin = observation["review_pin"]
            if isinstance(pin, dict):
                self.assertEqual(pin["status"], "REVIEW_ONLY")
                self.assertIs(pin["normative_admission"], False)
                self.assertTrue(HEX40.match(pin["candidate_commit"]))
        state = observations["zarc-labs/ZARC-Studio"].get("xrepo_binding_state")
        if isinstance(state, dict):
            self.assertEqual(state["scope"], "READ_ONLY_DRAFT_CONTRACT_VERIFICATION")
            self.assertEqual(state["contract_approval"], "PENDING")
            self.assertEqual(state["acceptance"], "NOT RUN")

    def test_no_authorization_inferred(self):
        text = json.dumps(self.manifest)
        self.assertIn("NOT RUN", text)
        self.assertIn("No release authorization", text)
        self.assertTrue(self.manifest["required_consumer_steps"])
        self.assertEqual(self.manifest["adoption_document"], "docs/draft-consumer-adoption.md")
        self.assertTrue((ROOT / "docs/draft-consumer-adoption.md").is_file())

    def test_recorded_revision_exists_when_available(self):
        result = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-t",
                                 self.manifest["oaif_revision"]],
                                check=False, capture_output=True)
        if result.returncode != 0:
            self.skipTest("recorded revision not present in this clone")
        self.assertEqual(result.stdout.strip(), b"commit")


if __name__ == "__main__":
    unittest.main()