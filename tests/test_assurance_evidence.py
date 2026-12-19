"""Honesty gates for the assurance evidence record (specification/assurance.md).

specification/assurance.md:17 lists what evidence must identify and states that "A
self-attestation or unchecked reference is not independently verified evidence" and
"No automatic PASS from skipped tests."; :41 requires evidence to "distinguish
planned, measured, failed, and not run". These tests pin that mandate to the record,
and prove a report can never read as a certification, approval or independent review
that nobody supplied.
"""
import hashlib
import pathlib
import tempfile
import unittest

from oaif.contract import InvalidContract, ROOT, read_local_schema
from oaif.qualification import (CAMPAIGNS, CAMPAIGN_STATES, IDENTITY_FIELDS, NOT_RECORDED,
                                RECORDED, assess, template)

FIXED_STAMP = "2000-01-01T00:00:00Z"  # fixture instant; these tests claim no real observation
CONTENT = b"synthetic test result; not real qualification"
APPROVAL_WORDS = frozenset({
    "PASS", "CERTIFIED", "CERTIFICATION", "ACCREDITED", "COMPLIANT", "COMPLIANCE",
    "APPROVED", "APPROVAL", "ACCEPTED", "ACCEPTANCE", "SUPPORTED", "REVIEWED", "AUDITED",
})
# specification/assurance.md:17, concept -> the field that carries it.
HOMES = {
    "producer": (("root", "producer"),),
    "consumer": (("root", "consumer"),),
    "platform": (("root", "platform"),),
    "compiler/build": (("root", "compiler_build"),),
    "transport": (("root", "transport"),),
    "configuration": (("root", "configuration"),),
    "contract and binding hashes": (("root", "contract"), ("root", "binding_hashes")),
    "test version": (("root", "test_version"),),
    "environment": (("root", "environment"),),
    "measured results": (("campaign", "results"),),
    "failures": (("root", "failures"),),
    "not-run checks": (("root", "not_run_checks"),),
    "timestamps": (("root", "timestamps"),),
    "approver": (("root", "approver"),),
}


def mandated_concepts():
    """Read the identification mandate straight from the specification text."""
    line = next((text for text in (ROOT / "specification" / "assurance.md").read_text(
        encoding="utf-8").splitlines() if text.startswith("Evidence must identify")), None)
    if line is None:
        raise AssertionError("specification/assurance.md lost its evidence identification mandate")
    parts = [p.strip() for p in line.split("Evidence must identify", 1)[1].split(".", 1)[0].split(",")]
    return [x.strip() for x in parts[:-1]] + [x.strip() for x in parts[-1].split(" and ")]


def full():
    """A synthetic record with every mandated slot explicitly filled."""
    report = template("CAN-FD")
    report.update(
        target_version="synthetic-edition",
        contract={"id": "org.example.fixture", "version": "1.0.0", "sha256": "1" * 64},
        implementation={"name": "fixture", "version": "1", "source_sha256": "2" * 64},
        environment="synthetic local test",
        producer={"state": RECORDED, "name": "synthetic fixture producer", "kind": "TOOL", "self_attested": True},
        consumer={"state": RECORDED, "name": "synthetic fixture consumer", "kind": "TOOL", "self_attested": True},
        platform={"state": RECORDED, "name": "synthetic local platform", "version": "0"},
        compiler_build={"state": RECORDED, "name": "synthetic build", "version": "0"},
        transport={"state": RECORDED, "name": "synthetic loopback", "version": "0"},
        configuration={"state": RECORDED, "name": "synthetic configuration", "version": "0"},
        test_version={"state": RECORDED, "name": "synthetic test vectors", "version": "0"},
        binding_hashes={"state": "NONE_DECLARED", "entries": []},
        timestamps={"evidence_collected": FIXED_STAMP, "record_asserted": FIXED_STAMP},
        failures=[], not_run_checks=[],
        # example.invalid is reserved by RFC 2606, so this cannot name a real person.
        approver={"identity": "synthetic fixture reviewer <reviewer@example.invalid>",
                  "role": "synthetic fixture role", "basis": "INDEPENDENT_HUMAN",
                  "authorization": "NOT_GRANTED", "timestamp": FIXED_STAMP, "statement_artifact": "fixture"},
    )
    for name in CAMPAIGNS:
        report["campaigns"][name] = {
            "state": "PASS", "description": "fixture only", "artifacts": ["fixture"],
            "results": [{"metric": "fixture", "value": "0", "unit": "count", "observed_at": FIXED_STAMP}],
        }
    report["artifacts"]["fixture"] = {"size": len(CONTENT), "sha256": hashlib.sha256(CONTENT).hexdigest()}
    return report


def measured(report):
    """Assess with the fixture artifact bytes actually supplied."""
    with tempfile.TemporaryDirectory() as directory:
        path = pathlib.Path(directory) / "artifact.txt"
        path.write_bytes(CONTENT)
        return assess(report, {"fixture": path})


class AssuranceEvidence(unittest.TestCase):
    def test_mandate_set_matches_the_specification_sentence(self):
        self.assertEqual(sorted(mandated_concepts()), sorted(HOMES))

    def test_every_mandated_identification_has_a_required_home(self):
        schema = read_local_schema("qualification.schema.json")
        campaign = schema["$defs"]["campaign"]
        sample = template("CAN-FD")
        self.assertEqual(sample["format"], schema["properties"]["format"]["const"])
        for concept, homes in HOMES.items():
            for place, name in homes:
                with self.subTest(concept=concept, field=name):
                    if place == "root":
                        self.assertIn(name, schema["properties"])
                        self.assertIn(name, schema["required"])
                        self.assertIn(name, sample)
                    else:
                        self.assertIn(name, campaign["properties"])
                        self.assertIn(name, campaign["required"])
                        for entry in sample["campaigns"].values():
                            self.assertIn(name, entry)

    def test_missing_mandated_field_fails(self):
        for homes in HOMES.values():
            for place, name in homes:
                report = full()
                with self.subTest(field=name):
                    if place == "root":
                        del report[name]
                    else:
                        del report["campaigns"][CAMPAIGNS[0]][name]
                    with self.assertRaises(InvalidContract):
                        assess(report)

    def test_unrecorded_slot_stays_a_declared_gap(self):
        for name in IDENTITY_FIELDS:
            report = full()
            with self.subTest(field=name):
                if name == "binding_hashes":
                    report["binding_hashes"] = {"state": NOT_RECORDED, "entries": []}
                else:
                    report[name] = ({"state": NOT_RECORDED, "kind": NOT_RECORDED}
                                    if name in ("producer", "consumer") else {"state": NOT_RECORDED})
                outcome = measured(report)
                self.assertEqual(outcome["status"], "BLOCKED")
                self.assertIn(name, outcome["missing_evidence_fields"])

    def test_recorded_identity_cannot_hide_behind_the_sentinel(self):
        report = full()
        report["platform"] = {"state": RECORDED, "name": NOT_RECORDED, "version": "0"}
        with self.assertRaises(InvalidContract):
            assess(report)
        report = full()
        report["producer"] = {"state": NOT_RECORDED, "kind": "AI_AGENT", "name": "an agent"}
        with self.assertRaises(InvalidContract):
            assess(report)

    def test_honest_record_passes_and_never_reads_as_approval(self):
        outcome = measured(full())
        self.assertEqual(outcome["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")
        self.assertEqual(outcome["missing_evidence_fields"], [])
        self.assertEqual(outcome["incomplete_campaigns"], [])
        for result in (outcome, assess(template("CAN-FD"))):
            for value in result.values():
                for item in (value if isinstance(value, list) else [value]):
                    with self.subTest(token=item):
                        self.assertNotIn(item, APPROVAL_WORDS)

    def test_release_authorization_claim_still_grants_nothing(self):
        report = full()
        report["approver"]["authorization"] = "RELEASE_AUTHORIZATION"
        outcome = measured(report)
        self.assertEqual(outcome["approval"], "NOT_ASSESSED")
        self.assertEqual(outcome["release_eligibility"], "BLOCKED")
        self.assertEqual(outcome["approver_basis"], "INDEPENDENT_HUMAN")

    def test_ai_or_self_recorded_approval_claim_is_refused(self):
        for basis, authorization in (("AI_AUTHORED", "RELEASE_AUTHORIZATION"),
                                     ("AI_AUTHORED", "INDEPENDENT_REVIEW"),
                                     ("SELF_ATTESTED", "RELEASE_AUTHORIZATION"),
                                     ("SELF_ATTESTED", "INDEPENDENT_REVIEW")):
            report = full()
            report["approver"].update(basis=basis, authorization=authorization)
            with self.subTest(basis=basis, authorization=authorization):
                with self.assertRaises(InvalidContract):
                    assess(report)

    def test_independent_human_basis_needs_a_named_human_and_cited_bytes(self):
        for field, value in (("identity", NOT_RECORDED), ("timestamp", NOT_RECORDED),
                             ("statement_artifact", None)):
            report = full()
            report["approver"][field] = value
            with self.subTest(field=field):
                with self.assertRaises(InvalidContract):
                    assess(report)
        report = full()
        report["approver"]["statement_artifact"] = "absent"
        with self.assertRaises(InvalidContract):
            assess(report)
        report = full()
        report["approver"]["identity"] = report["producer"]["name"]
        with self.assertRaisesRegex(InvalidContract, "approver cannot be the report's own producer"):
            assess(report)

    def test_agent_recorded_review_cannot_pass_the_independent_campaign(self):
        report = full()
        report["approver"].update(basis="AI_AUTHORED", authorization="NOT_GRANTED")
        with self.assertRaisesRegex(
                InvalidContract, "independent review cannot pass without a named independent human approver"):
            assess(report)
        # The same record is representable once the independent campaign is honestly pending.
        report["campaigns"]["independent_review"] = {
            "state": "NOT_RUN", "description": "fixture only", "artifacts": [], "results": []}
        report["not_run_checks"] = [{"campaign": "independent_review",
                                     "check": "independent_review", "reason": "No independent reviewer supplied"}]
        outcome = assess(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["approver_basis"], "AI_AUTHORED")
        self.assertEqual(outcome["approval"], "NOT_ASSESSED")
        self.assertIn("independent_review", outcome["incomplete_campaigns"])

    def test_absent_check_never_reads_as_success(self):
        report = full()
        report["campaigns"]["timing_and_resources"] = {
            "state": "NOT_RUN", "description": "fixture only", "artifacts": [], "results": []}
        report["not_run_checks"] = [{"campaign": "timing_and_resources", "check": "timing_and_resources",
                                     "reason": "No hardware target available"}]
        outcome = assess(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["not_run_campaigns"], ["timing_and_resources"])
        self.assertIn("timing_and_resources", outcome["incomplete_campaigns"])
        self.assertNotIn("timing_and_resources", outcome["verified_artifact_ids"])
        del report["not_run_checks"][0]
        with self.assertRaisesRegex(InvalidContract, "unenumerated not-run check"):
            assess(report)

    def test_planned_is_distinct_from_not_run_and_from_measured(self):
        report = full()
        report["campaigns"]["data_semantics"] = {
            "state": "PLANNED", "description": "fixture only", "artifacts": [], "results": []}
        with self.assertRaisesRegex(InvalidContract, "unenumerated planned check"):
            assess(report)
        report["not_run_checks"] = [{"campaign": "data_semantics", "check": "data_semantics",
                                     "reason": "Campaign scheduled, not executed"}]
        outcome = assess(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertIn("data_semantics", outcome["incomplete_campaigns"])
        for state in ("PLANNED", "NOT_RUN"):
            report = full()
            report["campaigns"]["data_semantics"]["state"] = state
            with self.subTest(state=state):
                with self.assertRaises(InvalidContract):
                    assess(report)

    def test_executed_and_pending_states_cannot_be_contradicted(self):
        report = full()
        report["not_run_checks"] = [{"campaign": "data_semantics", "check": "extra",
                                     "reason": "contradiction"}]
        with self.assertRaisesRegex(InvalidContract, "a not-run check cannot cite an executed campaign"):
            assess(report)
        report = full()
        report["campaigns"]["trust_and_safety"]["state"] = "FAIL"
        with self.assertRaisesRegex(InvalidContract, "a failed campaign needs an enumerated failure record"):
            assess(report)
        report["failures"] = [{"campaign": "trust_and_safety", "check": "trust_matrix",
                               "detail": "fixture observed failure", "observed_at": FIXED_STAMP,
                               "artifact": None}]
        outcome = assess(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertIn("trust_and_safety", outcome["incomplete_campaigns"])
        self.assertEqual(outcome["missing_evidence_fields"], [])
        report["failures"][0]["campaign"] = "data_semantics"
        with self.assertRaisesRegex(InvalidContract, "a recorded failure requires a failed campaign"):
            assess(report)
        report = full()
        report["failures"] = [{"campaign": "data_semantics", "check": "round_trip",
                               "detail": "fixture observed failure", "observed_at": NOT_RECORDED,
                               "artifact": None}]
        report["campaigns"]["data_semantics"]["state"] = "FAIL"
        self.assertIn("failures.data_semantics.observed_at",
                      measured(report)["missing_evidence_fields"])

    def test_measurement_value_cannot_be_a_placeholder(self):
        report = full()
        report["campaigns"]["data_semantics"]["results"] = [
            {"metric": "fixture", "value": NOT_RECORDED, "unit": "count", "observed_at": FIXED_STAMP}]
        with self.assertRaisesRegex(InvalidContract, "unrecorded placeholder"):
            assess(report)

    def test_malformed_timestamp_is_refused(self):
        for bad in ("2026-13-01T00:00:00Z", "2026-01-32T00:00:00Z", "2026-01-01 00:00:00Z",
                    "2026-01-01T00:00:00", "2026-01-01T24:00:00Z", "2026-01-01T00:00:00+25:00",
                    "yesterday", "", "2026-01-01T00:00:00.5", "2026-1-01T00:00:00Z"):
            report = full()
            report["timestamps"]["evidence_collected"] = bad
            with self.subTest(stamp=bad):
                with self.assertRaises(InvalidContract):
                    assess(report)
        for impossible in ("2026-02-30T00:00:00Z", "2025-02-29T00:00:00Z"):
            report = full()
            report["timestamps"]["evidence_collected"] = impossible
            with self.subTest(stamp=impossible):
                with self.assertRaisesRegex(InvalidContract, "calendar day is out of range"):
                    assess(report)
        report = full()
        report["timestamps"]["evidence_collected"] = "2024-02-29T00:00:00Z"
        self.assertEqual(measured(report)["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")

    def test_schema_and_module_dispositions_cannot_drift(self):
        schema = read_local_schema("qualification.schema.json")
        # specification/future-interoperability.md:58 fixes the campaign count at nine.
        self.assertEqual(len(CAMPAIGNS), 9)
        self.assertEqual(sorted(schema["properties"]["campaigns"]["required"]), sorted(CAMPAIGNS))
        self.assertEqual(sorted(schema["properties"]["campaigns"]["properties"]), sorted(CAMPAIGNS))
        self.assertEqual(sorted(schema["$defs"]["campaign_name"]["enum"]), sorted(CAMPAIGNS))
        self.assertEqual(sorted(schema["$defs"]["campaign"]["properties"]["state"]["enum"]),
                         sorted(CAMPAIGN_STATES))
        self.assertEqual(sorted(schema["required"]),
                         sorted(set(schema["properties"]) | set(schema["required"])))

    def test_schema_declares_no_approval_or_certification_state(self):
        """specification/assurance.md:3 - OAIF is not an assurance certificate."""
        claims = {"CERTIFIED", "CERTIFICATION", "ACCREDITED", "COMPLIANT", "COMPLIANCE",
                  "APPROVED", "APPROVAL", "ACCEPTED", "ACCEPTANCE", "SUPPORTED", "REVIEWED", "AUDITED"}
        found = []

        def walk(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    walk(key)
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)
            elif isinstance(node, str) and node in claims:
                found.append(node)

        walk(read_local_schema("qualification.schema.json"))
        self.assertEqual(found, [])
        self.assertEqual(assess(template("CAN-FD"))["release_eligibility"], "BLOCKED")
        self.assertNotIn("qualified", read_local_schema("qualification.schema.json")["properties"])


if __name__ == "__main__":
    unittest.main()
