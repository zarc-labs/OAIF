# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import hashlib
import json
from pathlib import Path
import unittest
from conformance.negotiated import negotiate, admit_record

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "test-vectors/draft-negotiated-admission-v1.json").read_text())


class NegotiatedAdmissionTests(unittest.TestCase):
    def test_vectors(self):
        for vector in FIXTURE["vectors"]:
            registry = {(vector["left"]["contract"], "1.0.0"): FIXTURE["digest"]}
            outcome, context = negotiate(vector["left"], vector["right"], registry)
            self.assertEqual(outcome, vector["expected"], vector["id"])
            if context is not None:
                self.assertEqual(context.revision, "1.0.0")
                self.assertEqual(context.representation, "parsed-json")

    def test_registry_bound_admission(self):
        contract = "draft.oaif.observation-envelope/1"
        digest = hashlib.sha256((ROOT / "specifications/draft-observation-envelope-profile.md").read_bytes()).hexdigest()
        row = dict(revision="1.0.0", digest=digest, representations=["parsed-json"], offered=[], required=[])
        ep = dict(contract=contract,revisions=[row])
        registry = {(contract,"1.0.0"):digest}
        outcome, context = negotiate(ep,ep,registry)
        self.assertEqual(outcome,"OK")
        record = json.loads((ROOT / "test-vectors/draft-observation-envelope-v1.json").read_text())["vectors"][0]["record"]
        self.assertEqual(admit_record(context,record,registry),"OK")
        self.assertEqual(admit_record(context,dict(record,revision="2.0.0"),registry),"INVALID")
        self.assertEqual(admit_record(context,record,{}),"INCOMPATIBLE")
