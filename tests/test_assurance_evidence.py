"""Honesty gates for the assurance evidence record (specification/assurance.md).

specification/assurance.md:17 lists what evidence must identify and states that "A
self-attestation or unchecked reference is not independently verified evidence" and
"No automatic PASS from skipped tests."; :41 requires evidence to "distinguish
planned, measured, failed, and not run". These tests pin that mandate to the record,
and prove a report can never read as a certification, approval or independent review
that nobody supplied. The companion suite tests/test_assurance_retention.py pins the
retention and trace dispositions and what the reference tool declines to enforce.
"""
import hashlib
import json
import pathlib
import tempfile
import unittest

from oaif.contract import InvalidContract, ROOT, load, read_local_schema
from oaif.qualification import (CAMPAIGNS, CAMPAIGN_STATES, IDENTITY_FIELDS, NOT_APPLICABLE,
                                NOT_RECORDED, RECORDED, RESOLVED, UNCORROBORATED, assess, stamp,
                                template)
from oaif.payload import pack, pin, resolve

FIXED_STAMP = "2000-01-01T00:00:00Z"  # fixture instant; these tests claim no real observation
CONTENT = b"synthetic test result; not real qualification"
# A real contract, so the fixture's contract pin can be corroborated the way the intake
# requires: by the bytes it names, re-derived in the same assessment.
CONTRACT_BYTES = (ROOT / "examples" / "temperature.json").read_bytes()
WAIVER_BYTES = b"synthetic fixture authorisation that one identity does not apply\n"
RETENTION_STAMP = "2030-01-01T00:00:00Z"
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
    "trace": (("root", "trace"),),
    "retention disposition": (("root", "retention"),),
}


def mandated_concepts():
    """Read the identification mandate straight from the specification text."""
    line = next((text for text in (ROOT / "specification" / "assurance.md").read_text(
        encoding="utf-8").splitlines() if text.startswith("Evidence must identify")), None)
    if line is None:
        raise AssertionError("specification/assurance.md lost its evidence identification mandate")
    parts = [p.strip() for p in line.split("Evidence must identify", 1)[1].split(".", 1)[0].split(",")]
    return [x.strip() for x in parts[:-1]] + [x.strip() for x in parts[-1].split(" and ")]


def declared(report, key, blob):
    """Declare artifact bytes and cite them from every executed campaign."""
    report["artifacts"][key] = {"size": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}
    for campaign in report["campaigns"].values():
        if key not in campaign["artifacts"]:
            campaign["artifacts"].append(key)
    return blob


def full():
    """A synthetic record with every mandated slot filled and every pin corroborated.

    The contract pin is the pin of a real checked-in contract, and its bytes are declared
    as an artifact, because the intake treats a quoted digest without bytes as unresolved
    evidence rather than as a satisfied identity.
    """
    report = template("CAN-FD")
    contract = pin(load(ROOT / "examples" / "temperature.json"))
    report.update(
        target_version="synthetic-edition",
        contract={**contract, "artifact": "contract"},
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
        retention={"state": RECORDED, "basis": "synthetic fixture retention basis",
                   "until": RETENTION_STAMP, "locator": "oaif:artifact/examples/temperature.json"},
        trace={"state": RECORDED, "items": [{"obligation": "OAIF2-047", "artifact": "fixture"}]},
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
    declared(report, "fixture", CONTENT)
    declared(report, "contract", CONTRACT_BYTES)
    return report


def measured(report, **extra):
    """Assess with the declared artifact bytes actually supplied, plus any extra blobs."""
    files = {"fixture": CONTENT, "contract": CONTRACT_BYTES}
    files.update(extra)
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        supplied = {}
        for key, blob in files.items():
            path = root / (key + (".json" if key == "contract" else ".txt"))
            path.write_bytes(blob)
            supplied[key] = path
        return assess(report, supplied)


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
        # A trace may stay "recorded" only while an independent human backs it, so this
        # AI-authored record has to declare the trace unrecorded too.
        report["trace"] = {"state": NOT_RECORDED, "items": []}
        report["campaigns"]["independent_review"] = {
            "state": "NOT_RUN", "description": "fixture only", "artifacts": [], "results": []}
        report["not_run_checks"] = [{"campaign": "independent_review",
                                     "check": "independent_review", "reason": "No independent reviewer supplied"}]
        outcome = assess(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["approver_basis"], "AI_AUTHORED")
        self.assertEqual(outcome["trace_state"], NOT_RECORDED)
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
        # With no bytes supplied in this run nothing the report cites is corroborated: both
        # the contract pin and the trace that cites the unsupplied artifact are enumerated
        # rather than silently accepted. unresolved_evidence stays pin-only because a trace
        # gap is a missing citation, not an unresolved identity.
        self.assertEqual(outcome["missing_evidence_fields"],
                         ["contract.sha256", "trace.OAIF2-047"])
        self.assertEqual(outcome["unresolved_evidence"], ["contract.sha256"])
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

    def test_passing_campaign_without_results_is_refused(self):
        # schemas/qualification.schema.json conditions both artifacts and results on the executed
        # states, so an empty PASS is refused structurally before any artifact intake happens.
        report = full()
        report["campaigns"]["trust_and_safety"]["results"] = []
        with self.assertRaisesRegex(InvalidContract, "should be non-empty"):
            assess(report)

    def test_measurement_value_cannot_be_a_placeholder(self):
        report = full()
        report["campaigns"]["data_semantics"]["results"] = [
            {"metric": "fixture", "value": NOT_RECORDED, "unit": "count", "observed_at": FIXED_STAMP}]
        with self.assertRaisesRegex(InvalidContract, "unrecorded placeholder"):
            assess(report)

    def test_malformed_timestamp_is_refused(self):
        for bad in ("2026-13-01T00:00:00Z", "2026-01-32T00:00:00Z", "2026-01-01 00:00:00Z",
                    "2026-01-01T00:00:00", "2026-01-01T24:00:00Z", "2026-01-01T00:00:00+25:00",
                    "yesterday", "", "2026-01-01T00:00:00.5", "2026-01-01T00:00:00.1234567Z",
                    "2026-1-01T00:00:00Z"):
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
        # RFC 3339 admits a second value of 60 only as the final second of a UTC day, so the recorded
        # offset decides whether an instant is that second. Which days actually carried a leap second
        # is a published table this checker does not consult.
        for admissible in ("2026-06-30T23:59:60Z", "2026-07-01T00:59:60+01:00",
                           "2026-06-30T22:59:60-01:00"):
            with self.subTest(leap_second=admissible):
                self.assertTrue(stamp(admissible, "timestamps.evidence_collected"))
        for refused in ("2026-06-30T23:59:60+01:00", "2026-07-01T00:59:60-01:00",
                        "2026-06-30T12:00:60Z"):
            report = full()
            report["timestamps"]["evidence_collected"] = refused
            with self.subTest(leap_second=refused):
                with self.assertRaisesRegex(InvalidContract, "final second of a UTC day"):
                    assess(report)
        # Last because it is the only claim here that reads bytes off the host: the intake behind
        # `measured` opens the artifact without following its name, and each half of that guarantee
        # is tested per platform in tests/test_qualification.py.
        report = full()
        report["timestamps"] = {"evidence_collected": "2024-02-29T00:00:00Z",
                                "record_asserted": "2024-02-29T00:00:00Z"}
        self.assertEqual(measured(report)["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")

    def test_as_not_applicable_flag_alone_identifies_nothing(self):
        """specification/assurance.md:17: a flag beside free text names no platform or build.

        Before this rule one NOT_APPLICABLE sentinel satisfied five mandated identities and
        still reported EVIDENCE_PRESENT_REVIEW_REQUIRED, which is the difference between
        recording an exemption and identifying evidence.
        """
        exempt = ("platform", "compiler_build", "transport", "configuration", "test_version")
        report = full()
        for name in exempt:
            report[name] = {"state": NOT_APPLICABLE, "detail": "synthetic fixture exemption"}
        outcome = measured(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["not_applicable_fields"], sorted(exempt))
        self.assertEqual(outcome["authorised_not_applicable"], [])
        for name in exempt:
            with self.subTest(field=name):
                self.assertIn(name, outcome["missing_evidence_fields"])
        # A non-applicable identity that also records a value contradicts itself.
        report["platform"] = {"state": NOT_APPLICABLE, "detail": "exemption", "name": "contradiction"}
        with self.assertRaisesRegex(InvalidContract, "cannot also record a value"):
            measured(report)

    def test_as_authorised_not_applicable_needs_cited_verified_bytes(self):
        """The one way a mandated identity may be exempted, and what that requires."""
        report = full()
        declared(report, "waiver", WAIVER_BYTES)
        report["transport"] = {"state": NOT_APPLICABLE, "detail": "no transport in this fixture",
                               "waiver": "waiver"}
        outcome = measured(report, waiver=WAIVER_BYTES)
        self.assertEqual(outcome["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")
        self.assertEqual(outcome["not_applicable_fields"], ["transport"])
        self.assertEqual(outcome["authorised_not_applicable"], ["transport"])
        self.assertNotIn("transport", outcome["missing_evidence_fields"])
        # Authorisation bytes that were not supplied in this run remain a gap: a file the
        # report mentions is not a file the checker read.
        unverified = measured(report)
        self.assertEqual(unverified["status"], "BLOCKED")
        self.assertEqual(unverified["authorised_not_applicable"], [])
        self.assertIn("transport", unverified["missing_evidence_fields"])
        # Citing an artifact the report never declares is refused, not downgraded.
        broken = full()
        broken["transport"] = {"state": NOT_APPLICABLE, "detail": "exemption", "waiver": "absent"}
        with self.assertRaisesRegex(InvalidContract, "never declares"):
            measured(broken)
        # And so is an exemption authorised by anyone other than an independent human.
        for basis in ("SELF_ATTESTED", "AI_AUTHORED"):
            claimed = full()
            declared(claimed, "waiver", WAIVER_BYTES)
            claimed["approver"]["basis"] = basis
            claimed["transport"] = {"state": NOT_APPLICABLE, "detail": "exemption", "waiver": "waiver"}
            with self.subTest(basis=basis):
                with self.assertRaisesRegex(InvalidContract, "independent human"):
                    measured(claimed)
        # A recorded identity cannot buy an exemption it does not need.
        recorded = full()
        declared(recorded, "waiver", WAIVER_BYTES)
        recorded["transport"]["waiver"] = "waiver"
        with self.assertRaises(InvalidContract):
            measured(recorded)

    def test_as_fabricated_contract_pin_is_unresolved_evidence(self):
        """A quoted 64-hex string is not identity: assurance.md:17 binds bytes, not identity."""
        report = full()
        # The pre-fix fixture value: a hex string nobody could have produced from bytes.
        report["contract"] = {"id": "org.example.fixture", "version": "1.0.0", "sha256": "1" * 64}
        outcome = measured(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["contract_pin_state"], UNCORROBORATED)
        self.assertEqual(outcome["unresolved_evidence"], ["contract.sha256"])
        self.assertIn("contract.sha256", outcome["missing_evidence_fields"])

    def test_as_corroborated_contract_pin_resolves(self):
        outcome = measured(full())
        self.assertEqual(outcome["contract_pin_state"], RESOLVED)
        self.assertEqual(outcome["unresolved_evidence"], [])
        self.assertEqual(outcome["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")
        self.assertNotIn("contract", outcome["missing_identity_fields"])

    def test_as_contract_pin_cannot_claim_foreign_bytes(self):
        # The right artifact, a digest no bytes produce.
        report = full()
        report["contract"]["sha256"] = "1" * 64
        with self.assertRaisesRegex(InvalidContract, "not the contract it cites"):
            measured(report)
        # Bytes that are not a contract at all, pinned to their own file digest.
        report = full()
        report["contract"] = {"id": "org.example.cabin_temperature", "version": "1.0.0",
                              "sha256": hashlib.sha256(CONTENT).hexdigest(), "artifact": "fixture"}
        with self.assertRaisesRegex(InvalidContract, "not the contract it cites"):
            measured(report)
        # A pin citing an artifact the report never declares.
        report = full()
        report["contract"]["artifact"] = "absent"
        with self.assertRaisesRegex(InvalidContract, "never declares"):
            measured(report)
        # An artifact whose declared digest disagrees with its verified bytes.
        report = full()
        report["artifacts"]["contract"]["sha256"] = "3" * 64
        with self.assertRaisesRegex(InvalidContract, "artifact identity mismatch"):
            measured(report)

    def test_as_declared_binding_hash_needs_cited_bytes(self):
        blob = b"synthetic fixture binding bytes\n"
        cited = {"binding_id": "org.example.fixture-binding",
                 "sha256": hashlib.sha256(blob).hexdigest(), "artifact": "binding"}
        report = full()
        declared(report, "binding", blob)
        report["binding_hashes"] = {"state": RECORDED, "entries": [cited]}
        outcome = measured(report, binding=blob)
        self.assertEqual(outcome["unresolved_evidence"], [])
        self.assertEqual(outcome["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")
        self.assertEqual(outcome["not_applicable_fields"], [])
        # Bytes not supplied: a declared hash is unresolved, never assumed.
        self.assertEqual(measured(report)["unresolved_evidence"],
                         ["binding_hashes.org.example.fixture-binding.sha256"])
        # A fabricated hash with no cited bytes at all is refused outright.
        fake = full()
        fake["binding_hashes"] = {"state": RECORDED, "entries": [
            {"binding_id": "org.example.fixture-binding", "sha256": "1" * 64}]}
        with self.assertRaisesRegex(InvalidContract, "must cite the artifact holding its bytes"):
            measured(fake)
        # So is a hash that disagrees with the bytes it cites.
        disagreeing = full()
        declared(disagreeing, "binding", blob)
        disagreeing["binding_hashes"] = {"state": RECORDED, "entries": [
            {"binding_id": "org.example.fixture-binding", "sha256": "1" * 64, "artifact": "binding"}]}
        with self.assertRaisesRegex(InvalidContract, "disagrees with the artifact bytes"):
            measured(disagreeing, binding=blob)

    def test_as_review_payload_and_intake_derive_one_contract_pin(self):
        """The envelope's contract pin and the intake's corroboration rule are the same rule.

        specification/requirements.md OAIF2-050 covers the structural review payload; a second
        place that derives a contract identity would eventually disagree with it in silence, so
        the single derivation in oaif/payload.py is pinned against both consumers here.
        """
        contract = load(ROOT / "examples" / "temperature.json")
        declared = pin(contract)
        self.assertEqual(full()["contract"], {**declared, "artifact": "contract"})
        self.assertEqual(resolve(declared, contract), contract)
        document = load(ROOT / "examples" / "values" / "temperature.json")
        self.assertEqual(json.loads(pack(contract, document))["contract"], declared)
        altered = load(ROOT / "examples" / "temperature.json")
        altered["description"] += " Modified"
        with self.assertRaises(InvalidContract):
            resolve(declared, altered)
        with self.assertRaises(InvalidContract):
            resolve({"id": declared["id"], "version": declared["version"]}, contract)

    def test_as_new_dispositions_never_assert_an_outcome(self):
        for result in (measured(full()), assess(template("CAN-FD"))):
            for key in ("contract_pin_state", "retention_state", "trace_state", "status",
                        "approval", "release_eligibility"):
                with self.subTest(key=key, result=result["status"]):
                    self.assertNotIn(result[key], APPROVAL_WORDS)
            self.assertEqual(result["release_eligibility"], "BLOCKED")
            self.assertEqual(result["approval"], "NOT_ASSESSED")
        # Nothing is invented for a fresh record: corroboration and dispositions read
        # unrecorded, and no pin is listed as unresolved because none was declared.
        fresh = assess(template("CAN-FD"))
        self.assertEqual(fresh["contract_pin_state"], NOT_RECORDED)
        self.assertEqual(fresh["retention_state"], NOT_RECORDED)
        self.assertEqual(fresh["trace_state"], NOT_RECORDED)
        self.assertEqual(fresh["unresolved_evidence"], [])
        self.assertEqual(fresh["not_applicable_fields"], [])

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
