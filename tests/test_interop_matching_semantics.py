"""Behavioural and anti-drift gates for policy-constrained offer matching.

Three claims in ``specification/interoperability.md`` were unchecked at the revision this
suite was written against: matching is "policy-constrained" and "refuses unavailable or
incompatible mandatory capabilities" (:7), the reason and state vocabulary is closed, and
every technology named in the target table is a register entry. The matcher read neither
``offer["qualification"]`` nor ``requirement["security"]`` inside its candidate loop, so an
offer with no qualification evidence recorded could reach ``MATCHED`` under a security policy
that makes evidence mandatory, and no disposition or reason name appeared anywhere in
``specification/`` or in a schema.

Every set asserted here is derived: the constants in ``oaif.interop`` are the only producer,
the tables in ``specification/interoperability.md`` and the ``$defs`` enums in both record
schemas are compared against them, and no member count is restated as a literal. The trust
trigger is read out of ``schemas/profiles.json`` by facet, never by profile name. A pass is a
consistency result about this repository; it is not an independent review, an authorization or
a qualification outcome.
"""
import re
import unittest

from jsonschema import Draft202012Validator, ValidationError

from oaif.contract import ROOT, digest, load, read_local_schema
from oaif.interop import (CANDIDATE_DISPOSITIONS, MATCHED, MATCH_REVIEW_REQUIRED, MATCHING_STATES,
                          MATCH_STATUSES, NO_OFFER_MATCHED, REASONS, REFUSED, match_offers,
                          validate_requirement)

SPEC_DOC = ROOT / "specification" / "interoperability.md"
REGISTER = ROOT / "bindings" / "catalog.json"
INTEROP_SOURCE = ROOT / "oaif" / "interop.py"
RECORD_SCHEMAS = ("provider-offer.schema.json", "consumer-requirement.schema.json")
STATES_HEADING = "### Result statuses and candidate dispositions"
REASONS_HEADING = "### Refusal reason codes"
TARGET_HEADING = "## Technology targets (see global evaluation register and limited executable slices)"
AS_OF = "2026-06-01T00:00:00Z"
START = "2026-01-01T00:00:00Z"
END = "2026-12-31T00:00:00Z"
MEMBER = "observation"
OPTIONAL = "diagnostic_note"
UNRECORDED = {"state": "NOT_RECORDED", "report_sha256": None, "refs": []}
REFERENCED = {"state": "REFERENCED", "report_sha256": "2" * 64, "refs": ["synthetic:campaign"]}
TRUST_FACET = "trust"
# Chosen against the registry rule below and re-derived every run: the fixture contract declares
# both trust-bearing and non-trust-bearing profiles so the trigger cannot be a name match.
SECURE_PROFILE = "secure"
TRUST_PROFILES = frozenset((SECURE_PROFILE, "cloud", "distributed"))
DIAGNOSTIC_PROFILE = "diagnostics"
OTHER_PROFILES = frozenset((DIAGNOSTIC_PROFILE,))
FACETS = {
    "trust": {"identity": "mutual", "policy_ref": "example-policy:review-only", "integrity": True,
              "confidentiality": True, "audit": True, "revocation": "required"},
    "diagnostics": {"health_semantics": "Synthetic health category",
                    "correlation": "provider-local opaque event identifier",
                    "redaction_policy": "No vehicle identity or personal data"},
    "distribution": {"scope": "cloud", "connectivity": "connected", "discovery": "startup",
                     "partition": "reject"},
    "delivery": {"reliability": "reliable", "ordering": "per_source", "queue_depth": 8,
                 "history": 1, "overflow": "drop_oldest", "deduplication": "none"},
}

VOCABULARY = re.compile(r"`([A-Z][A-Z0-9_]*)`")
ACRONYM = re.compile(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]{1,})(?![A-Za-z0-9])")
DESIGNATOR = re.compile(r"\b(ISO|SAE|IEEE|IEC|ITU|GB/T|J)(\s*-?\s*\d[\w.]*)")
FLATTEN = re.compile(r"[\s/\-+]+")


def profile_registry():
    return read_local_schema("profiles.json")["profiles"]


def registry_trust_profiles():
    """Every registry profile the machine-readable registry gives the trust facet."""
    return {name for name, entry in profile_registry().items() if TRUST_FACET in entry["required_facets"]}


def trusted_contract():
    """The pinned example contract, extended so the security policy can name real profiles."""
    doc = load(ROOT / "examples" / "external_observation.yaml")
    doc["profiles"] = sorted(TRUST_PROFILES | OTHER_PROFILES)
    doc["facets"] = FACETS
    return doc


def contract_pin(doc):
    return {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}


def binding_record(doc):
    return {
        "format": "oaif.binding/2.0.0",
        "id": "org.example.external_observation_binding",
        "version": "1.0.0",
        "status": "review_only",
        "contract": contract_pin(doc),
        "technology": "synthetic unverified target",
        "technology_version": "synthetic",
        "members": {
            MEMBER: {"target": "synthetic:observation", "classification": "exact", "assumptions": [],
                     "losses": [], "evidence_refs": ["synthetic:review"]},
            OPTIONAL: {"target": "synthetic:note", "classification": "exact", "assumptions": [],
                       "losses": [], "evidence_refs": ["synthetic:review"]},
        },
    }


def provider_offer(doc, bind, **changes):
    record = {
        "format": "oaif.provider-offer/2.0.0",
        "id": "org.example.provider.offer",
        "version": "1.0.0",
        "status": "review_only",
        "contract": contract_pin(doc),
        "binding": {"id": bind["id"], "version": bind["version"], "sha256": digest(bind)},
        "capabilities": [OPTIONAL],
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "100"]}},
        "identity": {"provider": "org.example.provider",
                     "implementation": {"name": "synthetic", "version": "0", "source_sha256": "1" * 64}},
        "qualification": dict(UNRECORDED),
        "valid_from": START,
        "valid_to": END,
    }
    record.update(changes)
    return record


def consumer_requirement(doc, profiles=(), **changes):
    record = {
        "format": "oaif.consumer-requirement/2.0.0",
        "id": "org.example.consumer.requirement",
        "version": "1.0.0",
        "status": "review_only",
        "contract": contract_pin(doc),
        "capabilities": [OPTIONAL],
        "mappings": ["exact"],
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "200"]}},
        "security": {"profiles": sorted(profiles), "effects": ["read_only"]},
        "providers": ["org.example.provider"],
    }
    record.update(changes)
    return record


def table_rows(heading):
    """Cells of the single Markdown table under ``heading``, header and separator excluded."""
    lines = SPEC_DOC.read_text(encoding="utf-8").splitlines()
    if heading not in lines:
        raise AssertionError(f"{SPEC_DOC.name}: no {heading!r} section; the closed vocabulary must "
                             "stay named in the specification")
    rows = []
    for line in lines[lines.index(heading) + 1:]:
        if line.startswith("#"):
            break
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set(cells[0]) == {"-"} or not cells[0].startswith("`"):
            continue
        rows.append(cells)
    if not rows:
        raise AssertionError(f"{SPEC_DOC.name}: the {heading!r} table lists no vocabulary member row")
    return rows


def doc_members(heading):
    found = {}
    for row in table_rows(heading):
        match = VOCABULARY.fullmatch(row[0])
        if not match:
            raise AssertionError(f"{SPEC_DOC.name}: a {heading!r} row starts with {row[0]!r}; every "
                                 "vocabulary member must be one backticked uppercase token")
        found[match.group(1)] = row
    return found


class InteropMatchingSemantics(unittest.TestCase):
    def setUp(self):
        self.doc = trusted_contract()
        self.bind = binding_record(self.doc)
        self.need = consumer_requirement(self.doc, profiles=[SECURE_PROFILE])
        self.unrecorded = provider_offer(self.doc, self.bind)
        self.referenced = provider_offer(self.doc, self.bind, qualification=dict(REFERENCED))

    def review(self, need, offers):
        result = match_offers(need, offers, self.doc, [self.bind], AS_OF)
        self.assertEqual(len(result["candidates"]), len(offers))
        return result

    def candidate(self, result, offer_id):
        found = [c for c in result["candidates"] if c["offer_id"] == offer_id]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_im_unrecorded_qualification_is_refused_under_a_trust_policy(self):
        """The hole this track closes: an evidence-free offer used to reach MATCHED."""
        result = self.review(self.need, [self.unrecorded])
        candidate = self.candidate(result, self.unrecorded["id"])
        self.assertEqual(candidate["disposition"], REFUSED)
        self.assertEqual(candidate["reasons"], ["QUALIFICATION_UNRECORDED"])
        self.assertEqual(candidate["detail"]["QUALIFICATION_UNRECORDED"], [SECURE_PROFILE])
        self.assertEqual(result["matched"], [])
        self.assertEqual(result["refused"], [self.unrecorded["id"]])
        self.assertEqual(result["status"], NO_OFFER_MATCHED)
        self.assertNotIn(MATCHED, [c["disposition"] for c in result["candidates"]])

    def test_im_referenced_qualification_matches_without_verifying_evidence(self):
        """A qualified offer may match: identifiers exist, and this checker resolves none of them."""
        result = self.review(self.need, [self.referenced])
        candidate = self.candidate(result, self.referenced["id"])
        self.assertEqual(candidate["disposition"], MATCHED)
        self.assertEqual(candidate["reasons"], [])
        self.assertEqual(candidate["detail"], {})
        self.assertEqual(result["status"], MATCH_REVIEW_REQUIRED)
        self.assertEqual(result["matched"], [self.referenced["id"]])
        self.assertEqual(result["refused"], [])
        self.assertEqual(result["qualification_evidence"], "NOT_VERIFIED")

    def test_im_qualification_policy_applies_only_to_declared_trust_profiles(self):
        """No trust-bearing profile in the policy imposes no qualification condition."""
        for profiles in ([], sorted(OTHER_PROFILES)):
            with self.subTest(profiles=profiles):
                need = consumer_requirement(self.doc, profiles=profiles)
                result = self.review(need, [self.unrecorded])
                self.assertEqual(self.candidate(result, self.unrecorded["id"])["reasons"], [])
                self.assertEqual(self.candidate(result, self.unrecorded["id"])["disposition"], MATCHED)
                self.assertEqual(validate_requirement(need, self.doc)["trust_policy_profiles"], [])

    def test_im_refusal_detail_names_every_imposing_profile(self):
        """The detail is field-level: it names exactly the declared trust-bearing profiles."""
        declared = sorted(TRUST_PROFILES | OTHER_PROFILES)
        self.assertEqual(set(declared) & registry_trust_profiles(), set(TRUST_PROFILES),
                         "the fixture profile sets stopped exercising the registry trust rule")
        need = consumer_requirement(self.doc, profiles=declared)
        result = self.review(need, [self.unrecorded])
        candidate = self.candidate(result, self.unrecorded["id"])
        self.assertEqual(candidate["reasons"], ["QUALIFICATION_UNRECORDED"])
        self.assertEqual(candidate["detail"]["QUALIFICATION_UNRECORDED"], sorted(TRUST_PROFILES))
        self.assertEqual(validate_requirement(need, self.doc)["trust_policy_profiles"], sorted(TRUST_PROFILES))

    def test_im_trust_profiles_are_derived_from_the_profile_registry(self):
        """The trigger is the trust facet, so any registry profile carrying it behaves identically."""
        self.assertTrue(registry_trust_profiles(), "no registry profile carries the trust facet")
        for name in sorted(set(TRUST_PROFILES) & registry_trust_profiles()):
            with self.subTest(profile=name):
                need = consumer_requirement(self.doc, profiles=[name])
                reported = validate_requirement(need, self.doc)
                self.assertEqual(reported["trust_policy_profiles"], [name])
                self.assertEqual(reported["security_profiles"], [name])
                candidate = self.candidate(self.review(need, [self.unrecorded]), self.unrecorded["id"])
                self.assertEqual(candidate["disposition"], REFUSED)
        for name in sorted(OTHER_PROFILES):
            with self.subTest(profile=name):
                self.assertNotIn(name, registry_trust_profiles())
        declared_set = set(TRUST_PROFILES) | set(OTHER_PROFILES)
        self.assertEqual(declared_set - registry_trust_profiles(), set(OTHER_PROFILES),
                         "the fixture's non-imposing profiles are not outside the registry trust set")

    def test_im_matching_under_a_trust_policy_still_authorizes_nothing(self):
        result = self.review(self.need, [self.referenced])
        self.assertEqual(result["selection"], "NOT_PERFORMED")
        self.assertEqual(result["qualification_evidence"], "NOT_VERIFIED")
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")
        self.assertEqual(result["trust_policy_profiles"], [SECURE_PROFILE])
        reviewed = validate_requirement(self.need, self.doc)
        self.assertEqual(reviewed["authorization"], "NOT_IMPLIED")
        self.assertEqual(reviewed["deployment_eligibility"], "NOT_ASSESSED")

    def test_im_reason_codes_and_states_are_one_set_across_code_doc_and_schemas(self):
        documented = doc_members(REASONS_HEADING)
        states = doc_members(STATES_HEADING)
        self.assertEqual(set(documented), set(REASONS),
                         "specification/interoperability.md and oaif.interop.REASONS are not one set")
        self.assertEqual(set(states), set(MATCHING_STATES),
                         "specification/interoperability.md and the emitted state vocabulary diverged")
        self.assertEqual(set(MATCHING_STATES), set(CANDIDATE_DISPOSITIONS) | set(MATCH_STATUSES))
        self.assertEqual(set(CANDIDATE_DISPOSITIONS) & set(MATCH_STATUSES), set(),
                         "the disposition and result-status vocabularies are meant to stay disjoint; "
                         "MATCHING_STATES collapses them into the four-member closed set")
        for name in RECORD_SCHEMAS:
            schema = read_local_schema(name)
            with self.subTest(schema=name):
                self.assertEqual(set(schema["$defs"]["match_reason"]["enum"]), set(REASONS))
                self.assertEqual(set(schema["$defs"]["match_disposition"]["enum"]),
                                 set(CANDIDATE_DISPOSITIONS))
                self.assertEqual(set(schema["$defs"]["match_status"]["enum"]), set(MATCH_STATUSES))
                self.assertEqual(len(schema["$defs"]["match_reason"]["enum"]),
                                 len(set(schema["$defs"]["match_reason"]["enum"])),
                                 f"{name} repeats a reason member")

    def test_im_schemas_refuse_a_fabricated_reason_or_state(self):
        fabrications = {"match_reason": "EVIDENCE_MISSING", "match_disposition": "CONDITIONALLY_ACCEPTED",
                        "match_status": "MATCH_CONFIRMED"}
        self.assertTrue(set(fabrications) <= set(read_local_schema(RECORD_SCHEMAS[0])["$defs"]))
        for name in RECORD_SCHEMAS:
            schema = read_local_schema(name)
            for key, invented in fabrications.items():
                validator = Draft202012Validator(schema["$defs"][key])
                with self.subTest(schema=name, definition=key):
                    with self.assertRaises(ValidationError):
                        validator.validate(invented)
                    for member in schema["$defs"][key]["enum"]:
                        self.assertTrue(validator.is_valid(member), member)

    def test_im_doc_records_the_refusal_state_the_code_emits(self):
        rows = doc_members(REASONS_HEADING)
        self.assertEqual(set(rows), set(REASONS))
        for code, row in rows.items():
            with self.subTest(reason=code):
                emitted = VOCABULARY.fullmatch(row[2]) if len(row) > 2 else None
                self.assertIsNotNone(emitted, f"{code} names no backticked candidate disposition")
                self.assertIn(emitted.group(1), CANDIDATE_DISPOSITIONS,
                              f"{code} is documented as producing {emitted.group(1)}, which the code "
                              "never emits as a disposition")
                self.assertTrue(len(row) > 3 and row[3].strip(),
                                f"{code} has no field-level explanation column")
        candidate = self.candidate(self.review(self.need, [self.unrecorded]), self.unrecorded["id"])
        documented = VOCABULARY.fullmatch(rows["QUALIFICATION_UNRECORDED"][2]).group(1)
        self.assertEqual(candidate["disposition"], documented,
                         "the matcher emits a disposition the specification table does not record for it")

    def test_im_every_declared_reason_code_is_emitted_by_the_matcher(self):
        """A declared reason no code path can produce would make the closed vocabulary a claim."""
        source = INTEROP_SOURCE.read_text(encoding="utf-8")
        for code in REASONS:
            with self.subTest(reason=code):
                self.assertGreaterEqual(source.count(f'"{code}"'), 2,
                                        f"{code} is declared but never referenced outside REASONS")

    def test_im_standards_named_in_the_spec_have_a_binding_register_row(self):
        """Every acronym or standards designator in the target table has a register row."""
        register = REGISTER.read_text(encoding="utf-8")
        flat = FLATTEN.sub("", register)
        lines = SPEC_DOC.read_text(encoding="utf-8").splitlines()
        if TARGET_HEADING not in lines:
            raise AssertionError(f"{SPEC_DOC.name}: the technology target table moved or was renamed; "
                                 "its register-backing gate must be repointed deliberately")
        named = {}
        for line in lines[lines.index(TARGET_HEADING) + 1:]:
            if line.startswith("## "):
                break
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 3 or set(cells[1]) == {"-"} or cells[1] == "Existing approach":
                continue
            found = ACRONYM.findall(cells[1])
            found.extend(match.group(0) for match in DESIGNATOR.finditer(cells[1]))
            named[cells[0]] = found
        self.assertTrue(named, f"{SPEC_DOC.name}: no technology target row was parsed")
        for domain, names in named.items():
            with self.subTest(domain=domain):
                self.assertTrue(names, f"{SPEC_DOC.name}: the {domain!r} target row names no standard "
                                       "the register-backing gate can check; reword the row or extend "
                                       "the name pattern deliberately, not silently")
        unbacked = sorted({name for names in named.values() for name in names
                           if name not in register and FLATTEN.sub("", name) not in flat})
        self.assertEqual(unbacked, [],
                         f"specification/interoperability.md names {unbacked} with no row in "
                         "bindings/catalog.json; add the register row or stop naming it here")


if __name__ == "__main__":
    unittest.main()
