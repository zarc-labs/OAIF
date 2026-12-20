"""Behavioural and anti-drift gates for policy-constrained offer matching.

Three claims in ``specification/interoperability.md`` were unchecked at the revision this
suite was written against: matching is "policy-constrained" and "refuses unavailable or
incompatible mandatory capabilities" (:7), the reason and state vocabulary is closed, and
every technology named in the target table is a register entry. The matcher read neither
``offer["qualification"]`` nor ``requirement["security"]`` inside its candidate loop, so an
offer with no qualification evidence recorded could reach ``MATCHED`` under a security policy
that makes evidence mandatory, and no disposition or reason name appeared anywhere in
``specification/`` or in a schema.

Every set asserted here is derived: the constants in ``oaif.interop`` are the only producer, the
three match vocabularies are compared against the tables in ``specification/interoperability.md``
and the ``$defs`` enums in both record schemas, and the two vocabularies a bound direction and a
trust posture add are compared against the consumer schema and asserted absent from the offer
schema, where a provider could otherwise decide how its own interval is measured. Because no published
schema describes the result envelope, the shape rules the same document states in prose -- a matched
verdict carries no reason, a refused verdict carries one, every recorded detail belongs to a reason that
was recorded, and the result status follows the matched list -- are asserted against the verdicts the
matcher actually emits, and every emitted verdict is validated against those ``$defs`` enums rather than
only compared with them. No member count is restated as a literal. The trust trigger is read out of
``schemas/profiles.json`` by facet,
never by profile name, and it is imposed by the pinned contract's declared profiles combined with
the requirement's own, so an opt-out has to be a positive ``trust_posture`` declaration rather than
an omitted field. A pass is a consistency result about this repository; it is not an independent
review, an authorization or a qualification outcome.
"""
import re
import unittest

from jsonschema import Draft202012Validator, ValidationError

from oaif.contract import ROOT, digest, load, read_local_schema
from oaif.interop import (BOUND_DEFAULT_RELATION, BOUND_RELATIONS, CANDIDATE_DISPOSITIONS,
                          MATCHED, MATCH_REVIEW_REQUIRED, MATCHING_STATES, MATCH_STATUSES,
                          NO_OFFER_MATCHED, REASONS, REFUSED, TRUST_DEFAULT_POSTURE, TRUST_POSTURES,
                          match_offers, validate_requirement)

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
# A record class names itself once, in the ``format`` const of its own structural schema, and
# tests/test_version_authority.py binds every schema const to the package version. The fixtures read
# the label back from the schema, so this file holds no copy of a version to fall out of step with.
def record_format(schema):
    return read_local_schema(schema)["properties"]["format"]["const"]


BINDING_FORMAT = record_format("binding.schema.json")
OFFER_FORMAT = record_format("provider-offer.schema.json")
REQUIREMENT_FORMAT = record_format("consumer-requirement.schema.json")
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
    # The remaining facets exist so a contract can declare every registry profile that carries the
    # trust facet, including the names this file never lists as literals.
    "agent": {"exposed_members": [MEMBER], "approval": "read_only",
              "policy_ref": "example-policy:agent-review-only"},
    "adaptation": {"mode": "approved_only", "allowed_changes": ["mode"],
                   "fallback": "synthetic: last approved configuration", "evidence_ref": "synthetic:review",
                   "state_transfer": "none", "interruption": "pause_resume", "isolation": "process",
                   "revalidation": "on_change"},
    "safety": {"context": "synthetic closed course", "assumptions": ["synthetic assumption"],
               "failure_response": "hold last safe value", "evidence_ref": "synthetic:review"},
    "timing": {"class": "soft", "clock": {"id": "synthetic_mono", "kind": "monotonic"},
               "deadline_ns": "1000", "freshness_ns": "100", "jitter_ns": "10", "on_miss": "degrade"},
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


def contract_declaring(profiles):
    """A contract declaring exactly ``profiles`` and only the facets the registry requires for them."""
    wanted = sorted({facet for name in profiles for facet in profile_registry()[name]["required_facets"]})
    unsupported = sorted(set(wanted) - set(FACETS))
    if unsupported:
        raise AssertionError(f"the fixture facet block carries no definition for {unsupported}")
    doc = load(ROOT / "examples" / "external_observation.yaml")
    doc["profiles"] = sorted(profiles)
    doc["facets"] = {facet: FACETS[facet] for facet in wanted}
    return doc


def trusted_contract():
    """The pinned example contract, extended so the security policy can name real profiles."""
    return contract_declaring(TRUST_PROFILES | OTHER_PROFILES)


def contract_pin(doc):
    return {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}


def binding_record(doc):
    return {
        "format": BINDING_FORMAT,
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
        "format": OFFER_FORMAT,
        "id": "org.example.provider.offer",
        "version": "1.0.0",
        "status": "review_only",
        "contract": contract_pin(doc),
        "binding": {"id": bind["id"], "version": bind["version"], "sha256": digest(bind)},
        "capabilities": [OPTIONAL],
        # The offered interval covers the default requirement interval, so the qualification rule
        # under test is the only variable in every disposition asserted here.
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "400"]}},
        "identity": {"provider": "org.example.provider",
                     "implementation": {"name": "synthetic", "version": "0", "source_sha256": "1" * 64}},
        "qualification": dict(UNRECORDED),
        "valid_from": START,
        "valid_to": END,
    }
    record.update(changes)
    return record


def consumer_requirement(doc, profiles=(), posture=None, **changes):
    security = {"profiles": sorted(profiles), "effects": ["read_only"]}
    if posture is not None:
        security["trust_posture"] = posture
    record = {
        "format": REQUIREMENT_FORMAT,
        "id": "org.example.consumer.requirement",
        "version": "1.0.0",
        "status": "review_only",
        "contract": contract_pin(doc),
        "capabilities": [OPTIONAL],
        "mappings": ["exact"],
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "200"]}},
        "security": security,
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
        # The matcher keeps one record per offer ID and version, so an outcome carrying two verdicts is
        # built from a second ID rather than from the two fixtures above, which differ only in their
        # qualification block and would be refused as a duplicate submission.
        self.second_unrecorded = provider_offer(self.doc, self.bind,
                                                id="org.example.provider.offer.second")

    def review(self, need, offers, doc=None):
        subject = self.doc if doc is None else doc
        result = match_offers(need, offers, subject, [binding_record(subject)], AS_OF)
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
        # The requirement names one profile and the pinned contract declares the others: every
        # trust-bearing declaration on either side imposes the condition.
        self.assertEqual(candidate["detail"]["QUALIFICATION_UNRECORDED"], sorted(TRUST_PROFILES))
        self.assertEqual(result["trust_policy_posture"], TRUST_DEFAULT_POSTURE)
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
        """Nothing imposes a qualification condition when neither side declares a trust profile."""
        plain = contract_declaring(sorted(OTHER_PROFILES))
        offered = provider_offer(plain, binding_record(plain))
        for profiles in ([], sorted(OTHER_PROFILES)):
            with self.subTest(profiles=profiles):
                need = consumer_requirement(plain, profiles=profiles)
                result = self.review(need, [offered], doc=plain)
                candidate = self.candidate(result, offered["id"])
                self.assertEqual(candidate["reasons"], [])
                self.assertEqual(candidate["disposition"], MATCHED)
                reported = validate_requirement(need, plain)
                self.assertEqual(reported["trust_policy_profiles"], [])
                self.assertEqual(reported["trust_policy_declared"], [])
                self.assertEqual(reported["trust_policy_posture"], TRUST_DEFAULT_POSTURE)

    def test_im_requirement_omission_does_not_defeat_the_contract_trust_policy(self):
        """The second hole: leaving security.profiles out used to disarm a trust-declaring contract."""
        self.assertTrue(set(self.doc["profiles"]) & registry_trust_profiles(),
                        "the fixture contract stopped declaring a trust-bearing profile")
        for profiles in ([], sorted(OTHER_PROFILES)):
            with self.subTest(profiles=profiles):
                need = consumer_requirement(self.doc, profiles=profiles)
                reported = validate_requirement(need, self.doc)
                self.assertEqual(reported["security_profiles"], sorted(profiles))
                self.assertEqual(reported["trust_policy_profiles"], sorted(TRUST_PROFILES))
                self.assertEqual(reported["trust_policy_posture"], TRUST_DEFAULT_POSTURE)
                result = self.review(need, [self.unrecorded])
                candidate = self.candidate(result, self.unrecorded["id"])
                self.assertEqual(candidate["disposition"], REFUSED)
                self.assertEqual(candidate["reasons"], ["QUALIFICATION_UNRECORDED"])
                self.assertEqual(candidate["detail"]["QUALIFICATION_UNRECORDED"], sorted(TRUST_PROFILES))
                self.assertEqual(result["status"], NO_OFFER_MATCHED)
                self.assertEqual(result["matched"], [])

    def test_im_explicit_waived_posture_is_the_only_opt_out(self):
        """A waiver is admissible only as a positive declaration, and it still records what it set aside."""
        waived = consumer_requirement(self.doc, profiles=[SECURE_PROFILE], posture="WAIVED")
        reported = validate_requirement(waived, self.doc)
        self.assertEqual(reported["trust_policy_posture"], "WAIVED")
        self.assertEqual(reported["trust_policy_profiles"], [])
        self.assertEqual(reported["trust_policy_declared"], sorted(TRUST_PROFILES))
        result = self.review(waived, [self.unrecorded])
        candidate = self.candidate(result, self.unrecorded["id"])
        self.assertEqual(candidate["disposition"], MATCHED)
        self.assertEqual(candidate["reasons"], [])
        self.assertEqual(result["trust_policy_posture"], "WAIVED")
        self.assertEqual(result["trust_policy_declared"], sorted(TRUST_PROFILES))
        self.assertEqual(result["status"], MATCH_REVIEW_REQUIRED)
        # The waiver lifts the qualification condition only: no other check is relaxed by it.
        stranger = provider_offer(self.doc, self.bind,
                                  identity={"provider": "org.example.unlisted",
                                            "implementation": {"name": "synthetic", "version": "0",
                                                               "source_sha256": "1" * 64}})
        scoped = self.candidate(self.review(waived, [stranger]), stranger["id"])
        self.assertEqual(scoped["disposition"], REFUSED)
        self.assertEqual(scoped["reasons"], ["IDENTITY_MISMATCH"])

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

    def test_im_bounds_and_qualification_refusals_stack_in_the_documented_order(self):
        """One candidate can fail both gates: the reasons stay ordered and each names its field set."""
        short = provider_offer(self.doc, self.bind, bounds={"freshness": {"unit": "ms",
                                                                         "range": ["0", "100"]}})
        result = self.review(self.need, [short])
        candidate = self.candidate(result, short["id"])
        self.assertEqual(candidate["disposition"], REFUSED)
        self.assertEqual(candidate["reasons"], ["QUALIFICATION_UNRECORDED", "OPERATING_BOUNDS_EXCEEDED"])
        self.assertEqual(candidate["detail"], {"QUALIFICATION_UNRECORDED": sorted(TRUST_PROFILES),
                                              "OPERATING_BOUNDS_EXCEEDED": ["freshness"]})
        # The old containment reading refused exactly this offer and matched the one below; both
        # directions are pinned here so the flip cannot silently revert under the trust policy.
        covering = provider_offer(self.doc, self.bind, qualification=dict(REFERENCED),
                                 bounds={"freshness": {"unit": "ms", "range": ["0", "400"]}})
        matched = self.candidate(self.review(self.need, [covering]), covering["id"])
        self.assertEqual(matched["disposition"], MATCHED)
        self.assertEqual(matched["reasons"], [])
        boundary = provider_offer(self.doc, self.bind, qualification=dict(REFERENCED),
                                 bounds={"freshness": {"unit": "ms", "range": ["0", "200"]}})
        self.assertEqual(self.candidate(self.review(self.need, [boundary]), boundary["id"])["disposition"],
                         MATCHED)

    def test_im_trust_profiles_are_derived_from_the_profile_registry(self):
        """Every registry profile carrying the trust facet imposes, including names no fixture lists."""
        derived = sorted(registry_trust_profiles())
        self.assertTrue(derived, "no registry profile carries the trust facet")
        self.assertTrue(set(derived) - set(TRUST_PROFILES),
                        "the fixture's trust literals now cover the whole registry, so a hardcoded "
                        "name list in the matcher could no longer be told apart from the registry")
        for name in derived:
            with self.subTest(profile=name):
                doc = contract_declaring([name])
                offered = provider_offer(doc, binding_record(doc))
                need = consumer_requirement(doc, profiles=[name])
                reported = validate_requirement(need, doc)
                self.assertEqual(reported["trust_policy_profiles"], [name])
                self.assertEqual(reported["security_profiles"], [name])
                candidate = self.candidate(self.review(need, [offered], doc=doc), offered["id"])
                self.assertEqual(candidate["disposition"], REFUSED)
                self.assertEqual(candidate["reasons"], ["QUALIFICATION_UNRECORDED"])
        wide = contract_declaring(set(derived) | set(OTHER_PROFILES))
        self.assertEqual(validate_requirement(consumer_requirement(wide, profiles=[]), wide)
                         ["trust_policy_profiles"], derived)
        for name in sorted(OTHER_PROFILES):
            with self.subTest(profile=name):
                self.assertNotIn(name, registry_trust_profiles())
                doc = contract_declaring([name])
                offered = provider_offer(doc, binding_record(doc))
                inert = consumer_requirement(doc, profiles=[name])
                self.assertEqual(validate_requirement(inert, doc)["trust_policy_profiles"], [])
                self.assertEqual(self.candidate(self.review(inert, [offered], doc=doc),
                                                offered["id"])["disposition"], MATCHED)
        declared_set = set(TRUST_PROFILES) | set(OTHER_PROFILES)
        self.assertEqual(declared_set - registry_trust_profiles(), set(OTHER_PROFILES),
                         "the fixture's non-imposing profiles are not outside the registry trust set")

    def test_im_matching_under_a_trust_policy_still_authorizes_nothing(self):
        result = self.review(self.need, [self.referenced])
        self.assertEqual(result["selection"], "NOT_PERFORMED")
        self.assertEqual(result["qualification_evidence"], "NOT_VERIFIED")
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")
        self.assertEqual(result["trust_policy_profiles"], sorted(TRUST_PROFILES))
        self.assertEqual(result["trust_policy_posture"], TRUST_DEFAULT_POSTURE)
        self.assertEqual(result["trust_policy_declared"], sorted(TRUST_PROFILES))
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
        # Declared equality is only half of "one set": the published vocabulary must also admit what
        # the checker actually produces. Every verdict in one real multi-candidate outcome is validated
        # against each record schema's $defs, so a value the matcher emits that no published enum
        # carries fails here even while the two declared sets still look equal to each other.
        outcome = self.review(self.need, [self.referenced, self.second_unrecorded])
        emitted = {"match_disposition": [c["disposition"] for c in outcome["candidates"]],
                   "match_reason": sorted({r for c in outcome["candidates"] for r in c["reasons"]}),
                   "match_status": [outcome["status"]]}
        self.assertTrue(emitted["match_reason"],
                        "the fixture outcome refused nothing, so the emitted-value check below "
                        "would be vacuous")
        for name in RECORD_SCHEMAS:
            schema = read_local_schema(name)
            for key, values in emitted.items():
                validator = Draft202012Validator(schema["$defs"][key])
                with self.subTest(schema=name, emitted=key):
                    for value in values:
                        self.assertTrue(validator.is_valid(value),
                                        f"{name} $defs/{key} does not admit the value the matcher "
                                        f"emitted: {value!r}")

    def test_im_bound_and_trust_posture_vocabularies_are_one_set_across_code_and_schemas(self):
        """The two closed sets this fix adds: code constants and consumer schema agree, the offer
        side admits neither, and no member repeats."""
        need = read_local_schema("consumer-requirement.schema.json")
        offered = read_local_schema("provider-offer.schema.json")
        self.assertEqual(set(need["$defs"]["bound_relation"]["enum"]), set(BOUND_RELATIONS))
        self.assertEqual(len(need["$defs"]["bound_relation"]["enum"]), len(BOUND_RELATIONS),
                         "the bound relation enum repeats a member")
        self.assertEqual(set(need["$defs"]["trust_posture"]["enum"]), set(TRUST_POSTURES))
        self.assertEqual(len(need["$defs"]["trust_posture"]["enum"]), len(TRUST_POSTURES),
                         "the trust posture enum repeats a member")
        self.assertIn(BOUND_DEFAULT_RELATION, BOUND_RELATIONS)
        self.assertIn(TRUST_DEFAULT_POSTURE, TRUST_POSTURES)
        self.assertEqual(need["$defs"]["bound"]["properties"]["relation"]["default"],
                         BOUND_DEFAULT_RELATION)
        self.assertEqual(need["properties"]["security"]["properties"]["trust_posture"]["default"],
                         TRUST_DEFAULT_POSTURE)
        self.assertNotIn("relation", offered["$defs"]["bound"]["properties"],
                         "an offer must not decide the direction its own interval is measured in")
        self.assertNotIn("trust_posture", offered["properties"],
                         "a provider cannot state the consumer's trust posture")
        for name in ("bound_relation", "trust_posture"):
            self.assertNotIn(name, offered["$defs"], f"{name} is a consumer-side vocabulary only")

    def test_im_the_matcher_derives_the_trust_set_instead_of_naming_it(self):
        """No registry profile name may appear as a string literal in the matcher source."""
        source = INTEROP_SOURCE.read_text(encoding="utf-8")
        restated = sorted(name for name in profile_registry() if f'"{name}"' in source)
        self.assertEqual(restated, [], "oaif/interop.py names registry profiles; the imposing set "
                                       "must stay derived from schemas/profiles.json by facet")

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
        # No published schema describes the result envelope, and specification/interoperability.md
        # records that gap rather than inventing a record field. The consistency rules the same
        # document states in prose -- a MATCHED verdict explains nothing, a REFUSED verdict explains
        # itself, every explanation belongs to a reason that was recorded, and the reported status
        # follows the matched list -- are therefore asserted here over one real multi-candidate
        # outcome instead of being left to a consumer's reading of the tables. The rule only
        # discriminates because both dispositions and both result shapes appear, which the
        # assertions below check rather than assume.
        drifted = provider_offer(self.doc, self.bind, id="org.example.provider.offer.third",
                                 contract={"id": self.doc["id"], "version": "9.9.9",
                                           "sha256": "3" * 64})
        outcome = self.review(self.need, [self.referenced, self.second_unrecorded, drifted])
        dispositions = {c["disposition"] for c in outcome["candidates"]}
        self.assertEqual(dispositions, set(CANDIDATE_DISPOSITIONS),
                         "the outcome no longer exercises both dispositions, so the shape rules "
                         "below would pass against one disposition alone")
        for candidate in outcome["candidates"]:
            with self.subTest(offer=candidate["offer_id"]):
                reasons, detail = candidate["reasons"], candidate["detail"]
                self.assertTrue(set(reasons) <= set(REASONS),
                                f"{candidate['offer_id']} is refused for an undeclared reason")
                self.assertTrue(set(detail) <= set(reasons),
                                f"{candidate['offer_id']} records a detail for "
                                f"{sorted(set(detail) - set(reasons))}, which it does not report as a "
                                "reason")
                if candidate["disposition"] == MATCHED:
                    self.assertEqual(reasons, [], "a MATCHED verdict carries a refusal reason")
                    self.assertEqual(detail, {}, "a MATCHED verdict carries refusal detail")
                else:
                    self.assertTrue(reasons, "a REFUSED verdict records no reason at all")
        self.assertEqual(sorted(outcome["matched"] + outcome["refused"]),
                         sorted(c["offer_id"] for c in outcome["candidates"]),
                         "a candidate is reported in neither partition, or in one that does not "
                         "match its disposition")
        self.assertFalse(set(outcome["matched"]) & set(outcome["refused"]),
                         "one offer is reported as both matched and refused")
        self.assertEqual(outcome["status"],
                         MATCH_REVIEW_REQUIRED if outcome["matched"] else NO_OFFER_MATCHED,
                         "the result status does not follow the matched list it reports")
        self.assertNotIn(outcome["status"], dispositions,
                         "a result status appears where a per-candidate disposition belongs")
        # Positive control for the status rule: a second outcome whose every candidate is refused
        # must report the other member, so the equality above cannot hold by coincidence of shape.
        refused_only = self.review(self.need, [self.unrecorded])
        self.assertEqual(refused_only["status"], NO_OFFER_MATCHED)
        self.assertEqual(refused_only["matched"], [])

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
