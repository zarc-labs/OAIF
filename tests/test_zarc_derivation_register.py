# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2026 ZARC Labs
"""Make the ZARC derivation claims checkable, and keep the gap honest (OAIF-S08).

Three profile drafts say they were informed by inspection of ZARC sources at one
revision. This module runs `governance/validate_zarc_derivation.py` over the
committed tree, so the claim cannot silently drift: the pinned revision, the
per-file blob identities, the digest pin of each deriving document and each
document's own "review proposal / not normative" caveat are all recomputed.

It also gates the opposite failure. Independent ZARC-side verification is an
external act this repository cannot perform, so the register must keep stating
NOT_RECORDED, and no test may pass if it is ever rewritten to claim otherwise.
"""
import json
import pathlib
import subprocess
import unittest

from governance.validate_zarc_derivation import (
    REGISTER, blob_id, json_head, load_head, report, validate,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = json_head(REGISTER)


class ZarcDerivationRegisterTests(unittest.TestCase):
    def test_published_register_is_consistent(self):
        self.assertEqual(validate(DATA), [])

    def test_validator_reports_pass(self):
        result = report()
        self.assertEqual(result["status"], "PASS", result["errors"])
        self.assertEqual(result["documents"], 3)
        self.assertEqual(result["sources_pinned"], 11)
        self.assertEqual(result["independent_zarc_verification"], "NOT_RECORDED")
        self.assertIs(result["normative_admission"], False)

    def test_every_deriving_document_is_still_pinned_and_caveated(self):
        pins = {row["path"]: row["git_blob"]
                for row in json_head("governance/semantic-release-scope-review.json")["artifacts"]}
        for claim in DATA["derivation_claims"]:
            with self.subTest(document=claim["document"]):
                self.assertIn(claim["document"], pins)
                self.assertEqual(blob_id(load_head(claim["document"])), pins[claim["document"]])
                body = load_head(claim["document"]).decode("utf-8")
                self.assertIn(DATA["source_revision"]["commit"], body)
                for caveat in claim["caveats_required"]:
                    self.assertIn(caveat, body)

    def test_source_blobs_are_cross_recorded_in_two_independent_registers(self):
        # numeric.h carries the same blob in the inventory at 334a7aef and in the
        # source audit at e4ffab66; agreement across two separately authored
        # registers is the strongest evidence available inside this repository.
        inventory = json_head("governance/interface-inventory.json")
        rows = {(e["path"], e["git_blob"]) for e in inventory["entries"]
                if e["repository"] == "zarc-labs/ZARC"}
        agreed = 0
        for claim in DATA["derivation_claims"]:
            for source in claim["sources"]:
                if (source["path"], source["git_blob"]) in rows:
                    agreed += 1
        self.assertGreaterEqual(agreed, 3, "header blob agreement across registers disappeared")

    def test_register_claims_no_independent_verification(self):
        self.assertEqual(DATA["verification_state"], "RECORDED_NOT_INDEPENDENTLY_VERIFIED")
        self.assertEqual(DATA["external_dependency"]["state"], "NOT_RECORDED")
        self.assertIs(DATA["normative_admission"], False)
        self.assertIs(DATA["external_dependency"]["normative_admission"], False)
        self.assertIn("NOT_RESOLVED", DATA["source_revision"]["resolution_state"])
        text = (ROOT / REGISTER).read_text(encoding="utf-8").lower()
        for forbidden in ("approved by", "signed off", "verified by zarc", "rights cleared",
                          "trademark"):
            self.assertNotIn(forbidden, text, forbidden + " must not be claimed")

    # --- the gate can fail ---------------------------------------------------
    def mutated(self, mutate):
        clone = json.loads(json.dumps(DATA))
        mutate(clone)
        return clone

    def test_planted_blob_drift_is_caught(self):
        for mutate, fragment in (
            (lambda d: d["derivation_claims"][1]["sources"][0].__setitem__(
                "git_blob", "0" * 40), "records"),
            (lambda d: d["derivation_claims"][0]["sources"][0].__setitem__(
                "recorded_in", "governance/nope.json"), "undeclared register"),
            (lambda d: d["source_revision"].__setitem__("commit", "f" * 40), "no longer cites"),
            (lambda d: d["derivation_claims"][2].__setitem__("claim_lines", [1]), "line 1"),
            (lambda d: d["derivation_claims"][0]["caveats_required"].append("fabricated caveat"),
             "dropped the caveat"),
            (lambda d: d["derivation_claims"][0].__setitem__("document_pin", "9" * 40),
             "drifted from its recorded pin"),
            (lambda d: d.__setitem__("verification_state", "VERIFIED"), "not independent"),
            (lambda d: d["external_dependency"].__setitem__("state", "RECORDED"), "NOT_RECORDED"),
            (lambda d: d.__setitem__("normative_admission", True), "admit"),
        ):
            with self.subTest(fragment=fragment):
                self.assertTrue(any(fragment in error for error in validate(self.mutated(mutate))),
                                "the validator let a planted " + fragment + " through")

    def test_missing_recording_register_is_caught(self):
        clone = self.mutated(lambda d: d["source_revision"].__setitem__(
            "recorded_in", ["governance/does-not-exist.json"]))
        clone["derivation_claims"] = []
        self.assertTrue(any("missing at HEAD" in e for e in validate(clone)))

    def test_cli_exit_code_tracks_the_verdict(self):
        run = subprocess.run(["python", "-m", "governance.validate_zarc_derivation"],
                             cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(json.loads(run.stdout)["status"], "PASS")
        self.assertEqual(json.loads(run.stdout)["independent_zarc_verification"], "NOT_RECORDED")


if __name__ == "__main__":
    unittest.main()
