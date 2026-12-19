"""Retention, trace and record-order gates for the assurance evidence intake.

specification/assurance.md requires a Qualified record to carry an independent assessment,
a trace and a retention disposition, and requires the Released row to carry provenance,
scope and rollback. Some of that a reference intake can enforce and some of it it cannot.
This suite pins both halves: every rule the checker actually applies, and a register that
fails if the specification ever states a mandate the tool neither enforces nor declares it
does not enforce. Nothing here is an approval: the retention disposition is a record of
what somebody decided to keep, never proof that anything was kept, audited or retained.
"""
import pathlib
import tempfile
import unittest

from oaif.contract import InvalidContract, ROOT, read_local_schema
from oaif.qualification import NOT_RECORDED, RECORDED, assess, template
from test_assurance_evidence import (CONTENT, FIXED_STAMP, HOMES, RETENTION_STAMP, full,
                                     mandated_concepts, measured)

SPEC = ROOT / "specification" / "assurance.md"
# concept -> what the reference tool does with it. "enforced" names the field the intake
# checks; "declared" names a mandate the releasing authority holds, which the intake must
# state it does not judge. A concept may not be dropped from this register silently.
REGISTER = {
    "Qualified": {
        "applicable behavioral, timing, resource, safety and security campaigns": "enforced:campaigns",
        "independent assessment": "enforced:approver",
        "trace": "enforced:trace",
        "retention disposition": "enforced:retention",
    },
    "Released": {
        "exact immutable revision": "declared",
        "authorized decision": "declared",
        "rights review": "declared",
        "provenance": "declared",
        "scope": "enforced:scope",
        "rollback": "declared",
    },
}
RETENTION_FIELDS = {"basis": "synthetic fixture retention basis",
                    "locator": "oaif:artifact/examples/temperature.json",
                    "until": RETENTION_STAMP}


def section():
    """The prose that states what the intake judges and what it only declares, unwrapped."""
    parts = SPEC.read_text(encoding="utf-8").split("## What the reference intake enforces", 1)
    if len(parts) != 2:
        raise AssertionError("specification/assurance.md no longer states what the intake does not enforce")
    return " ".join(parts[1].split())


def row(label):
    """The evidence concepts one table row of the specification asserts."""
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"| {label} |"):
            return line.split("|")[2]
    raise AssertionError(f"specification/assurance.md lost its {label} evidence row")


class AssuranceRetention(unittest.TestCase):
    def test_as_evidence_table_mandates_are_enforced_or_declared(self):
        """No mandate may be dropped from the record silently: it is enforced or it is named."""
        schema = read_local_schema("qualification.schema.json")
        scope = section()
        for label, concepts in REGISTER.items():
            cell = row(label)
            residue = cell
            for concept, disposition in concepts.items():
                self.assertIn(concept, cell, f"the {label} row no longer asserts {concept!r}")
                residue = residue.replace(concept, " ")
            self.assertLessEqual(set(residue.replace(",", " ").replace(";", " ").split()), {"and"},
                                 f"the {label} row asserts an unregistered concept: {residue.strip()}")
            for concept, disposition in concepts.items():
                with self.subTest(row=label, concept=concept):
                    if disposition == "declared":
                        self.assertIn(concept, scope,
                                      f"{concept!r} is not enforced and is not named as unenforced")
                        continue
                    field = disposition.split(":", 1)[1]
                    self.assertIn(field, schema["properties"])
                    self.assertIn(field, schema["required"])
                    self.assertIn(field, template("CAN-FD"))
        # Every concept the identification sentence lists has a home, in both directions.
        self.assertEqual(sorted(HOMES), sorted(mandated_concepts()))

    def test_as_retention_rule_is_stated_and_pinned(self):
        """A retention rule exists, is written down, and is not smuggled in as an outcome."""
        scope = section()
        for phrase in ("append-only", "this repository asserts no retention expiry"):
            self.assertIn(phrase, scope, f"the retention rule no longer states {phrase!r}")
        schema = read_local_schema("qualification.schema.json")
        self.assertIn("retention", schema["required"])
        self.assertEqual(template("CAN-FD")["retention"], {"state": NOT_RECORDED})
        self.assertNotIn("retention_policy_audited", read_local_schema("qualification.schema.json")["properties"])

    def test_as_unrecorded_retention_and_trace_are_reported_not_assumed(self):
        outcome = assess(template("CAN-FD"))
        self.assertEqual(outcome["retention_state"], NOT_RECORDED)
        self.assertEqual(outcome["trace_state"], NOT_RECORDED)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertEqual(outcome["release_eligibility"], "BLOCKED")
        # A record that looks otherwise complete still cannot imply a disposition it lacks.
        report = full()
        report["retention"] = {"state": NOT_RECORDED}
        report["trace"] = {"state": NOT_RECORDED, "items": []}
        outcome = measured(report)
        self.assertEqual(outcome["retention_state"], NOT_RECORDED)
        self.assertEqual(outcome["trace_state"], NOT_RECORDED)
        self.assertEqual(outcome["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")

    def test_as_recorded_retention_needs_basis_and_horizon(self):
        for missing in ("basis", "until", "locator"):
            report = full()
            report["retention"] = {key: value for key, value in RETENTION_FIELDS.items()
                                   if key != missing}
            report["retention"]["state"] = RECORDED
            with self.subTest(missing=missing):
                with self.assertRaises(InvalidContract):
                    measured(report)
        report = full()
        report["retention"] = {"state": RECORDED, **RETENTION_FIELDS, "basis": NOT_RECORDED}
        with self.assertRaises(InvalidContract):
            measured(report)
        # A disposition nobody recorded cannot smuggle in the fields of one somebody did.
        report = full()
        report["retention"] = {"state": NOT_RECORDED, **RETENTION_FIELDS}
        with self.assertRaises(InvalidContract):
            measured(report)

    def test_as_retention_horizon_cannot_precede_its_evidence(self):
        report = full()
        report["retention"] = {"state": RECORDED, **RETENTION_FIELDS, "until": "1999-01-01T00:00:00Z"}
        with self.assertRaisesRegex(InvalidContract, "precedes the evidence"):
            measured(report)
        report = full()
        report["retention"] = {"state": RECORDED, **RETENTION_FIELDS, "until": FIXED_STAMP}
        self.assertEqual(measured(report)["retention_state"], RECORDED)
        # An offset-aware horizon is compared as an instant, not as a string: this one reads
        # earlier than the collected moment and is still genuinely after it.
        report = full()
        report["timestamps"] = {"evidence_collected": "2030-01-01T01:00:00+02:00",
                                "record_asserted": "2030-01-01T02:00:00+02:00"}
        report["retention"] = {"state": RECORDED, **RETENTION_FIELDS, "until": "2029-12-31T23:30:00Z"}
        self.assertEqual(measured(report)["retention_state"], RECORDED)
        report["retention"]["until"] = "2029-12-31T22:30:00Z"
        with self.assertRaisesRegex(InvalidContract, "precedes the evidence"):
            measured(report)

    def test_as_trace_cannot_invent_an_obligation(self):
        for obligation in ("OAIF2-999", "OAIF2-000", "OAIF2-1"):
            report = full()
            report["trace"] = {"state": RECORDED, "items": [{"obligation": obligation, "artifact": "fixture"}]}
            with self.subTest(obligation=obligation):
                with self.assertRaises(InvalidContract):
                    measured(report)
        # Positive control: a defined obligation of another row is accepted, so the refusal
        # above is a real lookup against specification/requirements.md and not a blanket reject.
        report = full()
        report["trace"] = {"state": RECORDED, "items": [{"obligation": "OAIF2-001", "artifact": "fixture"}]}
        self.assertEqual(measured(report)["trace_state"], RECORDED)

    def test_as_trace_cannot_invent_an_assessor_or_an_artifact(self):
        # The campaign is honestly pending here, so the refusal below is the trace rule
        # itself: a recorded trace asserts an independent assessment nobody supplied.
        for basis in ("AI_AUTHORED", "SELF_ATTESTED"):
            report = full()
            report["approver"]["basis"] = basis
            report["campaigns"]["independent_review"] = {
                "state": "NOT_RUN", "description": "fixture only",
                "artifacts": ["contract", "fixture"], "results": []}
            report["not_run_checks"] = [{"campaign": "independent_review", "check": "independent_review",
                                         "reason": "No independent reviewer supplied"}]
            with self.subTest(basis=basis):
                with self.assertRaisesRegex(InvalidContract, "claims an independent assessment"):
                    measured(report)
        report = full()
        report["trace"]["items"] = [{"obligation": "OAIF2-047", "artifact": "absent"}]
        with self.assertRaisesRegex(InvalidContract, "never declares"):
            measured(report)
        # A trace with no artifact behind it is an enumerated gap, never a silent pass.
        report = full()
        report["trace"]["items"] = [{"obligation": "OAIF2-047", "artifact": None}]
        outcome = measured(report)
        self.assertEqual(outcome["status"], "BLOCKED")
        self.assertIn("trace.OAIF2-047", outcome["missing_evidence_fields"])
        # Nor does naming a declared artifact count until its bytes are supplied.
        report = full()
        report["trace"]["items"] = [{"obligation": "OAIF2-047", "artifact": "contract"}]
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "artifact.txt"
            path.write_bytes(CONTENT)
            outcome = assess(report, {"fixture": path})
        self.assertIn("trace.OAIF2-047", outcome["missing_evidence_fields"])
        self.assertEqual(outcome["status"], "BLOCKED")
        # A trace that claims items while declaring none recorded is refused by structure.
        report = full()
        report["trace"] = {"state": NOT_RECORDED, "items": [{"obligation": "OAIF2-047", "artifact": "fixture"}]}
        with self.assertRaises(InvalidContract):
            measured(report)

    def test_as_recorded_timestamp_order_is_enforced(self):
        report = full()
        report["timestamps"] = {"evidence_collected": "2026-01-02T00:00:00Z",
                                "record_asserted": "2026-01-01T00:00:00Z"}
        with self.assertRaisesRegex(InvalidContract, "before the evidence"):
            measured(report)
        # The comparison is on instants: an offset can put an earlier-looking wall clock
        # genuinely after the evidence, and that must not be refused.
        report = full()
        report["timestamps"] = {"evidence_collected": "2026-01-01T23:00:00+02:00",
                                "record_asserted": "2026-01-01T22:30:00Z"}
        self.assertEqual(measured(report)["status"], "EVIDENCE_PRESENT_REVIEW_REQUIRED")
        report = full()
        report["timestamps"] = {"evidence_collected": "2026-01-01T22:30:00Z",
                                "record_asserted": "2026-01-01T23:00:00+02:00"}
        with self.assertRaisesRegex(InvalidContract, "before the evidence"):
            measured(report)
        # An unrecorded moment is a gap, never an ordering violation to be invented about.
        report = full()
        report["timestamps"]["record_asserted"] = NOT_RECORDED
        outcome = measured(report)
        self.assertIn("timestamps.record_asserted", outcome["missing_evidence_fields"])


if __name__ == "__main__":
    unittest.main()
