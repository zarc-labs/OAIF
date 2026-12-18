# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Gate the release claim-scoping record against the live admission register.

``governance/decision-records/2026-12-18-001-release-claim-scoping.md`` records
the delegated decision that OAIF interface library 1.0.0 is an engineering /
conformance candidate and not a claim of normative admission, legal clearance or
production readiness. Like every governed record here, its claims must stay
recomputable from the repository: the eight decisions it enumerates are exactly
the ones ``governance/admission-readiness.json`` holds ``NOT RECORDED``, its
machine block carries no reviewer/approver/sign-off/acceptance-date field (the
estate standing rule), the index row and file-name convention hold, and the
README keeps its honest status banner. A future state change in any admission
decision therefore cannot pass CI silently against this record; it requires a
superseding record. Standard library only; no network is used.
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RECORD = (ROOT / "governance/decision-records"
          / "2026-12-18-001-release-claim-scoping.md")
INDEX = ROOT / "governance/decision-records/index.md"
ADMISSION = ROOT / "governance/admission-readiness.json"
README = ROOT / "README.md"
RECORD_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-\d{3}-[a-z0-9]+(?:[.-][a-z0-9]+)*\.md")
FORBIDDEN_DISPOSITION_KEYS = {
    "reviewer", "reviewer_name", "approver", "approved_by", "signed_off_by",
    "sign_off", "signoff", "review_date", "acceptance_date", "approved_on",
}
# Verbatim owner authorisation cited by the record; the record must keep quoting
# it exactly, typos included, as its only authority.
AUTHORISATION = ("I am autherizing everything and you can take recommneded "
                 "decisions on behalf of me")


def machine_block(text):
    """Return the first fenced JSON block of the record, parsed."""
    match = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    if match is None:
        raise AssertionError("decision record carries no machine-readable JSON block")
    return json.loads(match.group(1))


def walk_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key.lower()
            yield from walk_keys(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk_keys(value)


def validate(record, decisions):
    """Return the list of inconsistencies between the record and the register."""
    errors = []
    if record.get("schema") != "oaif.release-claim-scoping-decision/1":
        errors.append("unexpected record schema")
    if record.get("date") != "2026-12-18":
        errors.append("record date differs from the delegated decision")
    if record.get("status") not in {"ACCEPTED", "SUPERSEDED"}:
        errors.append("record status outside the index vocabulary")
    if record.get("normative_admission") is not False:
        errors.append("the record must not claim normative admission")
    if record.get("release_performed") is not False:
        errors.append("the record must not claim a release was performed")
    if record.get("publication_authorized") is not False:
        errors.append("the record must not claim publication authorization")
    provenance = record.get("provenance") or {}
    if provenance.get("record_type") != "DELEGATED_AGENT":
        errors.append("provenance record_type must be DELEGATED_AGENT")
    if provenance.get("token") != "DELEGATED_AGENT_DECISION_2026-12-18":
        errors.append("provenance token mismatch")
    forbidden = FORBIDDEN_DISPOSITION_KEYS & set(walk_keys(provenance))
    forbidden |= (FORBIDDEN_DISPOSITION_KEYS
                  - {"review_date", "acceptance_date"}) & set(record)
    if "review_date" in record or "acceptance_date" in record:
        forbidden.add("review_date/acceptance_date")
    if forbidden:
        errors.append("record carries a forbidden disposition field: "
                      + ", ".join(sorted(forbidden)))
    not_claimed = record.get("not_claimed")
    if not isinstance(not_claimed, list) or not any(
            "no tag" in row for row in not_claimed):
        errors.append("record must state that it creates no tag or release")
    listed = record.get("blocked_decisions")
    if not isinstance(listed, list):
        return errors + ["blocked_decisions must be a list"]
    names = {row.get("name") for row in listed}
    unrecorded = {name for name, row in decisions.items()
                  if row.get("state") == "NOT RECORDED"
                  and row.get("evidence") is None}
    if names != unrecorded:
        errors.append("record decision set differs from the NOT RECORDED set in "
                      "governance/admission-readiness.json")
    for row in listed:
        if row.get("state") != decisions.get(row.get("name"), {}).get("state"):
            errors.append(f"recorded state differs from the register: {row.get('name')}")
        for field in ("blocking_scope", "clears_only_by"):
            value = row.get(field)
            if not isinstance(value, str) or len(value) < 20:
                errors.append(f"missing {field}: {row.get('name')}")
    return errors


class ReleaseClaimScopingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = RECORD.read_text(encoding="utf-8")
        cls.record = machine_block(cls.text)
        cls.admission = json.loads(ADMISSION.read_text(encoding="utf-8"))

    def test_record_scopes_the_live_admission_register(self):
        self.assertIs(self.admission["normative_admission"], False)
        self.assertEqual(validate(self.record, self.admission["decisions"]), [])

    def test_claim_scoping_sentences_are_present(self):
        self.assertIn("engineering / conformance candidate", self.text)
        self.assertIn("not a claim of normative admission", self.text)
        self.assertIn(AUTHORISATION, self.text)
        self.assertIn("DELEGATED_AGENT_DECISION_2026-12-18", self.text)

    def test_no_human_disposition_line_in_body(self):
        # The estate rule is about dispositions, so refuse line prefixes that
        # would reintroduce them even outside the machine block.
        for prefix in ("Reviewer:", "Approver:", "Approved by:", "Signed off:",
                       "Sign-off:", "Review date:", "Acceptance date:"):
            self.assertNotIn(prefix, self.text, prefix)

    def test_index_row_and_naming_convention(self):
        index = INDEX.read_text(encoding="utf-8")
        self.assertIn(RECORD.name, index)
        for path in sorted((ROOT / "governance/decision-records").iterdir()):
            if path.name == "index.md":
                continue
            self.assertTrue(RECORD_NAME.fullmatch(path.name), path.name)

    def test_readme_banner_still_disclaims(self):
        readme = README.read_text(encoding="utf-8")
        self.assertIn("no normative specification or production release is approved",
                      readme)

    def test_broken_records_are_reported(self):
        import copy
        good = copy.deepcopy(self.record)
        self.assertEqual(validate(good, self.admission["decisions"]), [])

        broken = copy.deepcopy(good)
        broken["provenance"]["reviewer"] = "some human"
        self.assertTrue(any("forbidden disposition field" in error
                            for error in validate(broken, self.admission["decisions"])))

        broken = copy.deepcopy(good)
        broken["normative_admission"] = True
        self.assertIn("the record must not claim normative admission",
                      validate(broken, self.admission["decisions"]))

        broken = copy.deepcopy(good)
        broken["blocked_decisions"] = broken["blocked_decisions"][:-1]
        self.assertTrue(any("decision set differs" in error
                            for error in validate(broken, self.admission["decisions"])))

        # A silently cleared decision in the register must break the gate.
        cleared = copy.deepcopy(self.admission["decisions"])
        cleared["trademark-clearance"] = {"state": "RECORDED", "evidence": "x"}
        self.assertTrue(any("decision set differs" in error
                            for error in validate(good, cleared)))


if __name__ == "__main__":
    unittest.main()
