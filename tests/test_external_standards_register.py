# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Gate ``governance/external-standards-register/1``: coverage, grading and claim-safety.

OAIF-S14 measured that the tree named no functional-safety, cyber-security,
software-update, process-assessment, licensing-standard or numerics external
standard anywhere: the sweep over ``ISO/IEC 26262|ISO 26262|ISO/IEC 21434|ISO 24089|
MISRA|ASPICE|OPC-UA|GDPR|SAE J`` returned 0 hits, while the identical sweep found UNECE
R155/R156 in ``research/``. A framework claiming automotive-grade standing therefore
supported no implementer's assurance argument. The register answers that by naming the
standards relevant to each decision and profile, with what the standard requires, how far
OAIF's position is graded, and an evidence pointer or an explicit ``NO_EVIDENCE_RECORDED``.

Two properties must hold, and neither is free:

* **Coverage.** ``relevance_rule.pattern`` is the machine-readable definition of
  "standards-relevant decision". The sweep is recompiled here and every decision it
  matches must be linked by at least one row, so a future decision that invokes an
  external mandate cannot pass CI without a standards row. The positive control asserts
  the sweep still matches OAIF-065, the one decision that cited ISO/UNECE at all; a
  rule that silently stopped matching would make the gate vacuous.
* **Claim-safety.** No row may assert compliance, conformity, certification or cleared
  rights. The alignment vocabulary is closed and contains no ``ALIGNED``/``COMPLIANT``/
  ``CERTIFIED`` value at all, and a negation-aware phrase scan over the free-text fields
  rejects an affirmative claim while allowing the honest negations ("no certification is
  claimed") the register is built from. ``test_forbidden_scanner_is_not_vacuous`` plants
  both a violating and a negated row to prove the scanner discriminates.

Nothing here grades OAIF upward: rows must state what remains unverified, evidence
pointers must resolve to tracked paths, and profiles must exist in the draft registry.
Standard library only; the only thing executed is ``git``.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = "governance/external-standards-register.json"
REGISTRY = "registry/draft-interfaces.json"
# The OAIF-S14 measurement, kept verbatim so the gate re-proves the same sweep.
GAP_PATTERNS = ["ISO/IEC 26262", "ISO 26262", "ISO/IEC 21434", "ISO 24089", "MISRA",
                "ASPICE", "OPC-UA", "GDPR", "SAE J"]
# Patterns whose absence would make the register a renaming exercise rather than a fix.
MIN_PATTERNS_NOW_CITED = 7
NEGATORS = ("no ", "not ", "never", "without", "none", "non-", "unverified",
            "cannot", "only ", "rather than")
FORBIDDEN_STEMS = [
    (re.compile(r"\bcertif(y|ied|ication|ies)\b", re.I), "certification claim"),
    (re.compile(r"\bcompli(?:ant|ance|es)\b", re.I), "compliance claim"),
    (re.compile(r"\bconforms?\b", re.I), "conformance claim"),
    (re.compile(r"\baccredit(?:ed|ation)\b", re.I), "accreditation claim"),
    (re.compile(r"\brights? (?:are )?(?:cleared|resolved)\b", re.I), "rights-clearance claim"),
]
FREE_TEXT_FIELDS = ("requires", "oaif_relation", "next_action")
ROW_KEYS = {"id", "standard", "clause", "requires", "oaif_relation", "alignment", "claims",
            "unverified", "decisions", "profiles", "evidence", "evidence_status", "next_action"}


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), *args],
                          check=False, capture_output=True)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def tracked_paths():
    raw = git("ls-files", "-z").stdout
    return {p.decode("utf-8", "surrogateescape") for p in raw.split(b"\0") if p}


def all_decisions(register):
    """Every decision id OAIF has recorded, from the register's own declared sources."""
    decisions = {}
    for source in register["decision_sources"]:
        document = load(source["path"])
        for row in document[source["collection"]]:
            decisions[row["id"]] = row
    return decisions


def relevant_decisions(register, decisions):
    """Recompute the standards-relevant decision set from relevance_rule, not from the file."""
    rule = register["relevance_rule"]
    pattern = re.compile(rule["pattern"], re.IGNORECASE if "IGNORECASE" in rule["flags"] else 0)
    return {rid for rid, row in decisions.items() if pattern.search(row.get("statement", ""))}


def negation_covered(text, match_start):
    """Is a claim phrase inside a negation, i.e. a disclaimer rather than an assertion?"""
    window = text[max(0, match_start - 60):match_start].lower()
    return any(neg in window for neg in NEGATORS)


def claim_violations(register):
    """(row_id, field, reason) for every affirmative standards claim the register states."""
    found = []
    for row in register["rows"]:
        if row["alignment"] not in register["alignment_vocabulary"]:
            found.append((row["id"], "alignment", "alignment outside the closed vocabulary"))
        if row["alignment"] in {"ALIGNED", "COMPLIANT", "CERTIFIED", "CONFORMANT"}:
            found.append((row["id"], "alignment", "assertive grade is not gradable here"))
        for claim, value in row["claims"].items():
            if value is not False:
                found.append((row["id"], "claims." + claim, "claim flag must be false"))
        for field in FREE_TEXT_FIELDS:
            text = row[field]
            for pattern, reason in FORBIDDEN_STEMS:
                for match in pattern.finditer(text):
                    if not negation_covered(text, match.start()):
                        found.append((row["id"], field, reason + " (" + match.group(0) + ")"))
    return found


def validate(register, decisions, registry_ids, tracked):
    """Return every structural, coverage and claim-safety problem in the register."""
    errors = []
    if register["schema"] != "oaif.external-standards-register/1":
        errors.append("unexpected register schema")
    for field in ("normative_admission", "compliance_claimed", "conformance_claimed",
                  "certification_claimed"):
        if register.get(field) is not False:
            errors.append(field + " must be false")
    if register.get("rights_clearance") != "NOT_RECORDED":
        errors.append("rights_clearance must stay NOT_RECORDED")
    vocabulary = set(register["alignment_vocabulary"])
    if not vocabulary:
        errors.append("alignment vocabulary is empty")
    for banned in ("ALIGNED", "COMPLIANT", "CERTIFIED", "CONFORMANT"):
        if banned in vocabulary:
            errors.append("alignment vocabulary admits the assertion " + banned)
    selected = relevant_decisions(register, decisions)
    if not selected:
        errors.append("relevance_rule matched no decision; the coverage gate is vacuous")
    linked = set()
    seen_rows = set()
    for row in register["rows"]:
        missing = ROW_KEYS - set(row)
        if missing:
            errors.append(f"{row.get('id')}: missing keys {sorted(missing)}")
            continue
        if row["id"] in seen_rows:
            errors.append("duplicate row id " + row["id"])
        seen_rows.add(row["id"])
        if not row["standard"].get("designation", "").strip():
            errors.append(row["id"] + ": standard without a designation")
        if not row["clause"].get("value", "").strip():
            errors.append(row["id"] + ": clause identifier is empty")
        if row["clause"]["value"] == "NOT_LOCATED_IN_LICENSED_TEXT" and \
                not row["clause"].get("section_named_in_prose", "").strip():
            errors.append(row["id"] + ": unverified clause with no prose section named")
        if not row["requires"].strip() or not row["oaif_relation"].strip():
            errors.append(row["id"] + ": requires/oaif_relation must both be stated")
        if not row["unverified"]:
            errors.append(row["id"] + ": a row that names nothing unverified is not graded")
        if not row["decisions"]:
            errors.append(row["id"] + ": no decision linkage")
        linked.update(row["decisions"])
        fabricated = sorted(set(row["decisions"]) - set(decisions))
        if fabricated:
            errors.append(f"{row['id']}: decision ids not in the sources {fabricated}")
        unregistered = sorted(set(row["profiles"]) - registry_ids)
        if unregistered:
            errors.append(f"{row['id']}: profiles absent from {REGISTRY} {unregistered}")
        if row["evidence_status"] not in register["evidence_status_vocabulary"]:
            errors.append(row["id"] + ": evidence_status outside the vocabulary")
        if row["evidence_status"] == "NO_EVIDENCE_RECORDED" and row["evidence"]:
            errors.append(row["id"] + ": claims no evidence while carrying pointers")
        if row["evidence_status"] == "REPO_POINTER" and not row["evidence"]:
            errors.append(row["id"] + ": REPO_POINTER with no evidence pointer")
        for pointer in row["evidence"]:
            if pointer["path"] not in tracked:
                errors.append(f"{row['id']}: evidence path is not tracked: {pointer['path']}")
    for gap in sorted(selected - linked):
        errors.append("standards-relevant decision has no linkage row: " + gap)
    for row_id, field, reason in claim_violations(register):
        errors.append(f"{row_id}[{field}]: {reason}")
    return errors


class ExternalStandardsRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = load(REGISTER)
        cls.decisions = all_decisions(cls.register)
        cls.registry_ids = {e["id"] for e in load(REGISTRY)["entries"]}
        cls.tracked = tracked_paths()
        cls.errors = validate(cls.register, cls.decisions, cls.registry_ids, cls.tracked)

    def test_register_is_present_and_classified(self):
        self.assertIn(REGISTER, self.tracked, "the register is not a tracked path")
        self.assertGreaterEqual(len(self.register["rows"]), 15,
                                "the register names too few standards to be a real inventory")

    def test_register_is_self_consistent(self):
        self.assertEqual(self.errors, [], "external-standards register defects:\n"
                         + "\n".join(self.errors))

    def test_every_relevant_decision_has_a_standards_linkage_row(self):
        selected = relevant_decisions(self.register, self.decisions)
        self.assertGreaterEqual(len(selected), 20,
                                "the relevance sweep matched almost nothing; the coverage "
                                "gate would be vacuous")
        self.assertIn("OAIF-065", selected,
                      "the relevance sweep no longer matches the one decision that cited "
                      "ISO/UNECE, so the rule itself is broken")
        linked = {d for row in self.register["rows"] for d in row["decisions"]}
        self.assertEqual(sorted(selected - linked), [])
        self.assertLessEqual(self.register["relevance_rule"]["measured_decision_count"],
                             len(selected),
                             "the recorded decision count overstates what the rule matches; "
                             "a count may only be re-measured upward against reality")

    def test_no_row_asserts_certification_compliance_or_clearance(self):
        self.assertEqual(claim_violations(self.register), [])

    def test_forbidden_scanner_is_not_vacuous(self):
        row = dict(self.register["rows"][0])
        base = {"id": row["id"], "standard": row["standard"], "clause": row["clause"],
                "requires": row["requires"], "oaif_relation": row["oaif_relation"],
                "alignment": row["alignment"], "claims": row["claims"],
                "unverified": row["unverified"], "decisions": row["decisions"],
                "profiles": row["profiles"], "evidence": row["evidence"],
                "evidence_status": row["evidence_status"], "next_action": row["next_action"]}
        planted = [
            dict(base, id="PLANT-CERT", requires="OAIF is certified against ISO 26262.",
                 oaif_relation=row["oaif_relation"], next_action=row["next_action"]),
            dict(base, id="PLANT-COMPLY", requires=row["requires"],
                 oaif_relation="The framework is compliant with ISO/IEC 21434.",
                 next_action=row["next_action"]),
        ]
        synthetic = dict(self.register, rows=planted)
        reasons = {reason.split(" (")[0]
                   for _row_id, _field, reason in claim_violations(synthetic)}
        self.assertTrue({"certification claim", "compliance claim"} <= reasons,
                        "the scanner accepted a planted assertion: " + str(sorted(reasons)))
        # The honest negation the real register uses must NOT be flagged.
        disclaimer = dict(base, id="PLANT-SAFE", requires=row["requires"],
                          oaif_relation="No certification is claimed and OAIF is not "
                                         "compliant with any standard.",
                          next_action=row["next_action"])
        self.assertEqual([v for v in claim_violations(dict(self.register, rows=[disclaimer]))
                          if v[0] == "PLANT-SAFE" and "claim (" in v[2]], [])

    def test_the_measured_citation_gap_is_now_closed_for_the_domains_that_matter(self):
        """OAIF-S14's own sweep is the proof: patterns that hit nothing must now be cited."""
        cited = 0
        for pattern in GAP_PATTERNS:
            completed = git("grep", "--cached", "-l", "-F", pattern, "--", REGISTER)
            if completed.returncode == 0 and completed.stdout.strip():
                cited += 1
        self.assertGreaterEqual(cited, MIN_PATTERNS_NOW_CITED,
                                f"only {cited}/{len(GAP_PATTERNS)} of the originally absent "
                                "standard designations are now named by the register")
        positive_control = git("grep", "-l", "-F", "UNECE", self.register["authored_at_commit"])
        self.assertEqual(positive_control.returncode, 0,
                         "the positive control fails: UNECE is not citable at all")

    def test_limitations_decline_admission_and_reviewer_records(self):
        joined = " ".join(self.register["limitations"]).lower()
        self.assertIn("review evidence only", joined)
        self.assertIn("no reviewer", joined)
        for forbidden in ("approved by", "signed off by", "review date"):
            self.assertNotIn(forbidden, joined)
        forbidden_keys = {"reviewer", "approver", "approved_by", "signed_off_by",
                          "signoff", "review_date", "acceptance_date"}
        for row in self.register["rows"]:
            keys = set(row) | set(row["standard"]) | set(row["clause"])
            self.assertEqual(keys & forbidden_keys, set(),
                             row["id"] + " records a reviewer or approval field")


if __name__ == "__main__":
    unittest.main()
