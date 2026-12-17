# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Independent structural validation of the synthetic review candidate."""
from copy import deepcopy
from hashlib import sha256, sha1
from pathlib import Path
import json
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1] / "candidates" / "0.1.0-candidate.1"


def envelope(record):
    raw = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return {"record": record, "record_sha256": sha256(raw).hexdigest()}


def delivery():
    digest = sha256(b"synthetic fixture only").hexdigest()
    checks = []
    for check_id, dependency, unit, value, limit, comparison in (
        ("CHECK-CHARGE", "ITM-BAT-001.max_charge_current", "A", 2, 3, "max"),
        ("CHECK-EFFICIENCY", "ITM-INV-001.peak_efficiency", "ratio", 0.9, 0.8, "min"),
    ):
        observation = envelope({
            "check_id": check_id, "configuration_id": "LAB", "configuration_sha256": digest,
            "dependency": dependency, "dependency_sha256": digest, "fact_id": "SYNTHETIC",
            "revision": "r1", "observed": value, "unit": unit, "limit": limit,
            "comparison": comparison, "result": "PASS", "evidence_class": "SYNTHETIC_HOST",
        })
        checks.append({
            "check_id": check_id, "action": "REEXECUTE", "baseline": deepcopy(observation),
            "observation": deepcopy(observation), "active_fact_id": "SYNTHETIC",
            "active_revision": "r1", "matches_full_reference": True,
        })
    return {
        "schema": "synthetic.one-to-many-delivery/1",
        "required_capabilities": ["declared-limit-check", "sha256-pin", "scoped-synthetic-observation"],
        "record_envelope": envelope({
            "recipient_id": "LAB", "configuration_id": "LAB", "profile_sha256": digest,
            "source_manifest_sha256": digest, "profiles_file_sha256": digest, "change_case_sha256": digest,
            "engine_version": "1.0.0", "baseline_revision": "r1", "active_revision": "r1",
            "checks": checks, "recipient_decision": "NOT_RECORDED", "acceptance": "NOT RUN",
            "conformance": "C0",
            "limitation": "Synthetic declaration checks only; no physical, SIL, HIL or independent acceptance evidence.",
        }),
    }


class SyntheticExchangeCandidateTests(unittest.TestCase):
    def setUp(self):
        raw = (ROOT / "delivery.json").read_bytes()
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertIs(manifest["normative_admission"], False)
        self.assertEqual(manifest["status"], "REVIEW_CANDIDATE")
        pin = manifest["contracts"][0]
        self.assertEqual(pin["bytes"], len(raw))
        self.assertEqual(pin["sha256"], sha256(raw).hexdigest())
        self.assertEqual(pin["git_blob"], sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest())
        self.assertTrue((ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))
        schema = json.loads(raw)
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema)

    def test_synthetic_delivery_shape(self):
        self.validator.validate(delivery())

    def test_refuse_unknown_field_and_wrong_capabilities(self):
        for mutation in (lambda x: x.update(extra=True), lambda x: x.update(required_capabilities=[])):
            value = delivery()
            mutation(value)
            self.assertFalse(self.validator.is_valid(value))

    def test_refuse_zero_negative_and_wrong_type_limit(self):
        for bad in (0, -1, True, "3"):
            value = delivery()
            value["record_envelope"]["record"]["checks"][0]["observation"]["record"]["limit"] = bad
            self.assertFalse(self.validator.is_valid(value))

    def test_refuse_false_acceptance_and_malformed_digest(self):
        for field, value in (("acceptance", "PASS"), ("profile_sha256", "invalid")):
            item = delivery()
            item["record_envelope"]["record"][field] = value
            self.assertFalse(self.validator.is_valid(item))


if __name__ == "__main__":
    unittest.main()
