"""Provider offer and consumer requirement records and offline policy-constrained matching.

A requirement bound carries a direction (``covers``, ``within`` or ``equal``, defaulting to
``covers``), so the matcher measures the offered interval against the needed one; an offer bound
carries no direction at all. The qualification condition likewise follows a positive
``security.trust_posture`` declaration rather than an omitted field.
"""
import unittest

from jsonschema import Draft202012Validator
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema
from oaif.interop import (BOUND_DEFAULT_RELATION, BOUND_RELATIONS, REASONS, TRUST_DEFAULT_POSTURE,
                          TRUST_POSTURES, match_offers, validate_offer, validate_requirement)

EX = ROOT / "examples"
AS_OF = "2026-06-01T00:00:00Z"
START = "2026-01-01T00:00:00Z"
END = "2026-12-31T00:00:00Z"
OPTIONAL = "diagnostic_note"
REQUIRED = "observation"
# Each record class declares its own identity once, as the ``format`` const of its structural
# schema, and tests/test_version_authority.py binds every schema const to oaif.__version__. Reading
# the label back from the schema keeps this fixture honest on a release instead of restating the
# version here, where a stale copy would only ever be caught by the schema refusing it at runtime.
BINDING_FORMAT = read_local_schema("binding.schema.json")["properties"]["format"]["const"]
OFFER_FORMAT = read_local_schema("provider-offer.schema.json")["properties"]["format"]["const"]
REQUIREMENT_FORMAT = (read_local_schema("consumer-requirement.schema.json")
                      ["properties"]["format"]["const"])


def contract():
    return load(EX / "external_observation.yaml")


def binding(doc, **changes):
    record = {
        "format": BINDING_FORMAT,
        "id": "org.example.external_observation_binding",
        "version": "1.0.0",
        "status": "review_only",
        "contract": {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)},
        "technology": "synthetic unverified target",
        "technology_version": "synthetic",
        "members": {
            REQUIRED: {"target": "synthetic:observation", "classification": "exact", "assumptions": [],
                       "losses": [], "evidence_refs": ["synthetic:review"]},
            OPTIONAL: {"target": "synthetic:note", "classification": "conditional",
                       "assumptions": ["synthetic assumption"], "losses": [],
                       "evidence_refs": ["synthetic:review"]},
        },
    }
    record.update(changes)
    return record


def offer(doc, bind, **changes):
    record = {
        "format": OFFER_FORMAT,
        "id": "org.example.provider.offer",
        "version": "1.0.0",
        "status": "review_only",
        "contract": {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)},
        "binding": {"id": bind["id"], "version": bind["version"], "sha256": digest(bind)},
        "capabilities": [OPTIONAL],
        # The default offer covers the default requirement interval: under the declared bound
        # relation an offer that falls short of what the consumer needs cannot match, so the
        # fixture a positive match is asserted against has to be an adequate provider.
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "400"]}},
        "identity": {"provider": "org.example.provider",
                     "implementation": {"name": "synthetic", "version": "0", "source_sha256": "1" * 64}},
        "qualification": {"state": "NOT_RECORDED", "report_sha256": None, "refs": []},
        "valid_from": START,
        "valid_to": END,
    }
    record.update(changes)
    return record


def requirement(doc, **changes):
    record = {
        "format": REQUIREMENT_FORMAT,
        "id": "org.example.consumer.requirement",
        "version": "1.0.0",
        "status": "review_only",
        "contract": {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)},
        "capabilities": [OPTIONAL],
        "mappings": ["exact", "conditional"],
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "200"]}},
        "security": {"profiles": [], "effects": ["read_only"]},
        "providers": ["org.example.provider"],
    }
    record.update(changes)
    return record


class InteropRecords(unittest.TestCase):
    def setUp(self):
        self.doc = contract()
        self.bind = binding(self.doc)
        self.offer = offer(self.doc, self.bind)
        self.need = requirement(self.doc)

    def test_schemas_and_wellformed_records_pass(self):
        for name in ("provider-offer.schema.json", "consumer-requirement.schema.json"):
            Draft202012Validator.check_schema(read_local_schema(name))
        self.assertEqual(validate_offer(self.offer, self.doc, as_of=AS_OF)["status"], "VALID_REVIEW_RECORD")
        self.assertEqual(validate_requirement(self.need, self.doc)["status"], "VALID_REVIEW_RECORD")
        result = validate_offer(self.offer, self.doc)
        self.assertEqual(result["sha256"], digest(self.offer))
        self.assertEqual(result["advertised_capabilities"], [OPTIONAL])
        self.assertEqual(result["advertised_unavailable"], [])
        self.assertEqual(result["qualification_evidence"], "NOT_VERIFIED")
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(validate_requirement(self.need, self.doc)["identity_policy"], "CONSTRAINED")

    def test_mandated_offer_fields_are_required(self):
        for field in ("format", "id", "version", "status", "contract", "binding", "capabilities",
                      "bounds", "identity", "qualification", "valid_from", "valid_to"):
            broken = offer(self.doc, self.bind)
            del broken[field]
            with self.subTest(field=field), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)
        extra = offer(self.doc, self.bind)
        extra["discovery_endpoint"] = "https://unverified.example"
        with self.assertRaises(InvalidContract):
            validate_offer(extra, self.doc)

    def test_mandated_requirement_fields_are_required(self):
        for field in ("format", "id", "version", "status", "contract", "capabilities", "mappings",
                      "bounds", "security", "providers"):
            broken = requirement(self.doc)
            del broken[field]
            with self.subTest(field=field), self.assertRaises(InvalidContract):
                validate_requirement(broken, self.doc)
        for profiles in (["secue"], ["secure"]):
            broken = requirement(self.doc, security={"profiles": profiles, "effects": ["read_only"]})
            with self.subTest(profiles=profiles), self.assertRaises(InvalidContract):
                validate_requirement(broken, self.doc)
        broken = requirement(self.doc, security={"profiles": [], "effects": ["logical_write"]})
        with self.assertRaises(InvalidContract):
            validate_requirement(broken, self.doc)

    def test_contract_identity_must_be_exact(self):
        broken = offer(self.doc, self.bind)
        broken["contract"]["sha256"] = "0" * 64
        with self.assertRaises(InvalidContract):
            validate_offer(broken, self.doc)
        # Both pins must disagree with the contract in exactly one field. The version here is
        # an arbitrary token chosen to differ from the fixture contract's own "1.0.0"; it is
        # deliberately not read from the candidate authority, because a probe derived from the
        # released version would silently become a correct pin on the next release and would
        # then refuse nothing.
        for pin in ({"id": "org.example.other", "version": "1.0.0", "sha256": digest(self.doc)},
                    {"id": self.doc["id"], "version": "3.0.0", "sha256": digest(self.doc)}):
            broken = offer(self.doc, self.bind, contract=pin)
            with self.subTest(pin=pin), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)
            broken = requirement(self.doc, contract=pin)
            with self.subTest(pin=pin), self.assertRaises(InvalidContract):
                validate_requirement(broken, self.doc)

    def test_capability_subset_is_optional_only(self):
        with self.assertRaisesRegex(InvalidContract, "only an optional contract member"):
            validate_offer(offer(self.doc, self.bind, capabilities=[REQUIRED]), self.doc)
        with self.assertRaisesRegex(InvalidContract, "optional contract member"):
            validate_requirement(requirement(self.doc, capabilities=[REQUIRED]), self.doc)
        with self.assertRaises(InvalidContract):
            validate_offer(offer(self.doc, self.bind, capabilities=["undeclared_member"]), self.doc)
        unknown = offer(self.doc, self.bind, capabilities=[OPTIONAL, OPTIONAL])
        with self.assertRaises(InvalidContract):
            validate_offer(unknown, self.doc)
        with self.assertRaises(InvalidContract):
            match_offers(self.need, [offer(self.doc, self.bind, capabilities=[REQUIRED])], self.doc,
                         [self.bind], AS_OF)

    def test_operating_bounds_are_exact_and_closed(self):
        for bounds in ({"freshness": {"unit": "ms", "range": ["100", "0"]}},
                       {"freshness": {"unit": "ms", "range": ["1.10", "100"]}},
                       {"freshness": {"unit": "ms", "range": ["0", "+100"]}},
                       {"freshness": {"range": ["0", "100"]}}):
            broken = offer(self.doc, self.bind, bounds=bounds)
            with self.subTest(bounds=bounds), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)
        broken = requirement(self.doc, bounds={"freshness": {"unit": "ms", "range": ["200", "0"]}})
        with self.assertRaises(InvalidContract):
            validate_requirement(broken, self.doc)

    def bounds_case(self, need_bounds, offer_bounds):
        """One candidate disposition for one required interval against one offered interval."""
        need = requirement(self.doc, bounds=need_bounds)
        offered = offer(self.doc, self.bind, bounds=offer_bounds)
        return self.reasons([offered], [self.bind], need)

    def test_bound_relation_default_requires_the_offer_to_cover(self):
        """The measured defect: a required range is a need, not an envelope the offer sits in."""
        required = {"temperature": {"unit": "degC", "range": ["-40", "85"]}}
        short = {"temperature": {"unit": "degC", "range": ["0", "85"]}}
        covering = {"temperature": {"unit": "degC", "range": ["-40", "125"]}}
        exact_fit = {"temperature": {"unit": "degC", "range": ["-40", "85"]}}
        refused = self.bounds_case(required, short)
        self.assertEqual(refused["disposition"], "REFUSED")
        self.assertEqual(refused["reasons"], ["OPERATING_BOUNDS_EXCEEDED"])
        self.assertEqual(refused["detail"]["OPERATING_BOUNDS_EXCEEDED"], ["temperature"])
        for adequate in (covering, exact_fit):
            with self.subTest(offered=adequate["temperature"]["range"]):
                matched = self.bounds_case(required, adequate)
                self.assertEqual(matched["disposition"], "MATCHED")
                self.assertEqual(matched["reasons"], [])
                self.assertEqual(matched["detail"], {})

    def test_bound_relation_within_accepts_an_inner_offered_interval(self):
        required = {"freshness": {"unit": "ms", "range": ["0", "200"], "relation": "within"}}
        for accepted in ({"freshness": {"unit": "ms", "range": ["10", "50"]}},
                         {"freshness": {"unit": "ms", "range": ["0", "200"]}}):
            with self.subTest(offered=accepted["freshness"]["range"]):
                self.assertEqual(self.bounds_case(required, accepted)["disposition"], "MATCHED")
        for refused in ({"freshness": {"unit": "ms", "range": ["0", "400"]}},
                        {"freshness": {"unit": "ms", "range": ["-10", "100"]}}):
            with self.subTest(offered=refused["freshness"]["range"]):
                candidate = self.bounds_case(required, refused)
                self.assertEqual(candidate["disposition"], "REFUSED")
                self.assertEqual(candidate["reasons"], ["OPERATING_BOUNDS_EXCEEDED"])

    def test_bound_relation_equal_requires_identical_endpoints(self):
        required = {"freshness": {"unit": "ms", "range": ["0", "200"], "relation": "equal"}}
        self.assertEqual(self.bounds_case(
            required, {"freshness": {"unit": "ms", "range": ["0", "200"]}})["disposition"], "MATCHED")
        for wider in ({"freshness": {"unit": "ms", "range": ["0", "201"]}},
                      {"freshness": {"unit": "ms", "range": ["-1", "200"]}},
                      {"freshness": {"unit": "ms", "range": ["10", "50"]}}):
            with self.subTest(offered=wider["freshness"]["range"]):
                candidate = self.bounds_case(required, wider)
                self.assertEqual(candidate["disposition"], "REFUSED")
                self.assertEqual(candidate["reasons"], ["OPERATING_BOUNDS_EXCEEDED"])
                self.assertEqual(candidate["detail"]["OPERATING_BOUNDS_EXCEEDED"], ["freshness"])

    def test_bound_relation_unit_mismatch_stays_a_distinct_reason(self):
        """A differing unit is reported as a unit problem, never folded into a range failure."""
        required = {"freshness": {"unit": "ms", "range": ["0", "200"], "relation": "covers"}}
        candidate = self.bounds_case(required, {"freshness": {"unit": "s", "range": ["0", "1"]}})
        self.assertEqual(candidate["reasons"], ["BOUND_UNIT_MISMATCH"])
        self.assertEqual(candidate["detail"], {"BOUND_UNIT_MISMATCH": ["freshness"]})
        self.assertNotIn("OPERATING_BOUNDS_EXCEEDED", candidate["detail"])

    def test_requirement_bound_relation_vocabulary_is_closed(self):
        schema = read_local_schema("consumer-requirement.schema.json")
        declared = schema["$defs"]["bound"]["properties"]["relation"]
        self.assertEqual(declared["$ref"], "#/$defs/bound_relation")
        self.assertEqual(declared["default"], BOUND_DEFAULT_RELATION)
        self.assertEqual(set(schema["$defs"]["bound_relation"]["enum"]), set(BOUND_RELATIONS))
        self.assertEqual(len(schema["$defs"]["bound_relation"]["enum"]), len(BOUND_RELATIONS),
                         "the schema enum and the code tuple are not the same size")
        for invented in ("approximately", "Covers", "contains", ""):
            broken = requirement(self.doc, bounds={"freshness": {"unit": "ms", "range": ["0", "200"],
                                                                "relation": invented}})
            with self.subTest(relation=invented), self.assertRaises(InvalidContract):
                validate_requirement(broken, self.doc)

    def test_offer_bound_declares_no_relation(self):
        """A provider cannot decide the direction its own interval is measured in."""
        broken = offer(self.doc, self.bind,
                       bounds={"freshness": {"unit": "ms", "range": ["0", "400"], "relation": "covers"}})
        with self.assertRaises(InvalidContract):
            validate_offer(broken, self.doc)
        schema = read_local_schema("provider-offer.schema.json")
        self.assertNotIn("relation", schema["$defs"]["bound"]["properties"])
        self.assertFalse(schema["$defs"]["bound"]["additionalProperties"])

    def test_validity_interval_is_ordered_and_covers_the_instant(self):
        for interval in ((END, START), (START, START), ("2026-06-01T00:00:00Z", "2026-06-01T00:00:00.000000Z")):
            broken = offer(self.doc, self.bind, valid_from=interval[0], valid_to=interval[1])
            with self.subTest(interval=interval), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)
        broken = offer(self.doc, self.bind, valid_to="2026-02-01T00:00:00Z")
        self.assertEqual(validate_offer(broken, self.doc)["status"], "VALID_REVIEW_RECORD")
        with self.assertRaisesRegex(InvalidContract, "does not cover the supplied evaluation instant"):
            validate_offer(broken, self.doc, as_of=AS_OF)
        for instant in ("2026-13-45T00:00:00Z", "2026-06-01T00:00:00", "2026-06-01 00:00:00Z"):
            broken = offer(self.doc, self.bind, valid_from=instant)
            with self.subTest(instant=instant), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)

    def test_offset_instant_denotes_the_same_utc_instant(self):
        # RFC 3339 admits an offset and any sub-second precision; the review compares one UTC
        # timeline, so an offset-bearing instant denotes the same moment and must not be refused.
        record = offer(self.doc, self.bind)
        baseline = validate_offer(record, self.doc, as_of=AS_OF)
        for instant in ("2026-06-01T02:00:00+02:00", "2026-05-31T22:00:00-02:00",
                        "2026-06-01T00:00:00.123Z", "2026-06-01t00:00:00z"):
            with self.subTest(instant=instant):
                outcome = validate_offer(record, self.doc, as_of=instant)
                self.assertEqual(outcome["status"], baseline["status"])
        for instant in ("2026-06-01T02:00:00+2:00", "2026-06-01T00:00:00+0200",
                        "2026-06-01T00:00:00.1234567890Z"):
            with self.subTest(malformed=instant), self.assertRaises(InvalidContract):
                validate_offer(record, self.doc, as_of=instant)
        # Audit PYP-10: these two modules once parsed an instant with separate grammars and could
        # disagree. Both now call qualification.parse_instant, so they cannot disagree on any
        # string both grammars match: with no leap second the floor and refuse policies denote the
        # same instant, and a fraction past the six digits both comparisons retain is refused.
        from oaif.qualification import parse_instant
        for instant in ("2026-06-01T02:00:00+02:00", "2026-05-31T22:00:00-02:00",
                        "2026-06-01T00:00:00.123Z", "2026-06-01t00:00:00z"):
            with self.subTest(agrees=instant):
                self.assertEqual(parse_instant(instant, where="qualification", leap_second="floor"),
                                 parse_instant(instant, where="interop", leap_second="refuse"))
        for malformed in ("2026-06-01T02:00:00+2:00", "2026-06-01T00:00:00+0200",
                          "2026-06-01T00:00:00.1234567890Z", "2026-06-01T00:00:00.1234567Z"):
            with self.subTest(refused=malformed):
                with self.assertRaises(InvalidContract):
                    parse_instant(malformed, where="qualification", leap_second="floor")
                with self.assertRaises(InvalidContract):
                    parse_instant(malformed, where="interop", leap_second="refuse")

    def test_qualification_evidence_is_identified_never_resolved(self):
        referenced = offer(self.doc, self.bind, qualification={
            "state": "REFERENCED", "report_sha256": "2" * 64, "refs": ["synthetic:campaign"]})
        self.assertEqual(validate_offer(referenced, self.doc)["qualification_evidence"], "NOT_VERIFIED")
        for evidence in ({"state": "REFERENCED", "report_sha256": None, "refs": []},
                         {"state": "REFERENCED", "report_sha256": "2" * 64, "refs": []},
                         {"state": "NOT_RECORDED", "report_sha256": "2" * 64, "refs": []},
                         {"state": "NOT_RECORDED", "report_sha256": None, "refs": ["synthetic:campaign"]}):
            broken = offer(self.doc, self.bind, qualification=evidence)
            with self.subTest(evidence=evidence), self.assertRaises(InvalidContract):
                validate_offer(broken, self.doc)

    def test_requirement_trust_posture_must_be_positively_declared(self):
        """Absence is the enforced posture; only an explicit WAIVED declaration is an opt-out."""
        schema = read_local_schema("consumer-requirement.schema.json")
        security = schema["properties"]["security"]
        posture = security["properties"]["trust_posture"]
        self.assertEqual(posture["$ref"], "#/$defs/trust_posture")
        self.assertEqual(set(schema["$defs"]["trust_posture"]["enum"]), set(TRUST_POSTURES))
        self.assertEqual(len(schema["$defs"]["trust_posture"]["enum"]), len(TRUST_POSTURES),
                         "the posture enum and the code tuple are not the same size")
        self.assertNotIn("trust_posture", security["required"],
                         "an optional posture field keeps every pre-existing requirement conformant")
        self.assertEqual(posture["default"], TRUST_DEFAULT_POSTURE)
        derived = validate_requirement(self.need, self.doc)
        self.assertEqual(derived["trust_policy_posture"], TRUST_DEFAULT_POSTURE)
        self.assertEqual(derived["trust_policy_profiles"], [])
        waived = requirement(self.doc, security={"profiles": [], "effects": ["read_only"],
                                                 "trust_posture": "WAIVED"})
        reported = validate_requirement(waived, self.doc)
        self.assertEqual(reported["trust_policy_posture"], "WAIVED")
        self.assertEqual(reported["trust_policy_profiles"], [])
        for invented in ("MAYBE", "waived", "", None, True):
            broken = requirement(self.doc, security={"profiles": [], "effects": ["read_only"],
                                                     "trust_posture": invented})
            with self.subTest(posture=invented), self.assertRaises(InvalidContract):
                validate_requirement(broken, self.doc)

    def reasons(self, offers, bindings, need=None, as_of=AS_OF):
        result = match_offers(need or self.need, offers, self.doc, bindings, as_of)
        self.assertEqual(len(result["candidates"]), 1)
        return result["candidates"][0]

    def test_positive_match_is_review_only(self):
        candidate = self.reasons([self.offer], [self.bind])
        self.assertEqual(candidate["disposition"], "MATCHED")
        self.assertEqual(candidate["reasons"], [])
        result = match_offers(self.need, [self.offer], self.doc, [self.bind], AS_OF)
        self.assertEqual(result["status"], "MATCH_REVIEW_REQUIRED")
        self.assertEqual(result["matched"], [self.offer["id"]])
        self.assertEqual(result["selection"], "NOT_PERFORMED")
        self.assertEqual(result["qualification_evidence"], "NOT_VERIFIED")
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")
        self.assertEqual(result["contract"], {"id": self.doc["id"], "version": self.doc["version"],
                                             "sha256": digest(self.doc)})

    def test_reason_codes_for_contract_identity_capability_bounds_validity_and_identity(self):
        stale = offer(self.doc, self.bind, valid_to="2026-02-01T00:00:00Z")
        pending = offer(self.doc, self.bind, valid_from="2026-09-01T00:00:00Z")
        digest_changed = offer(self.doc, self.bind)
        digest_changed["contract"]["sha256"] = "0" * 64
        version_changed = offer(self.doc, self.bind, contract={"id": self.doc["id"], "version": "3.0.0",
                                                              "sha256": digest(self.doc)})
        id_changed = offer(self.doc, self.bind, contract={"id": "org.example.other", "version": self.doc["version"],
                                                          "sha256": digest(self.doc)})
        silent = offer(self.doc, self.bind, capabilities=[])
        short = offer(self.doc, self.bind, id="org.example.short_offer",
                      bounds={"freshness": {"unit": "ms", "range": ["0", "100"]}})
        raised = offer(self.doc, self.bind, id="org.example.raised_floor_offer",
                       bounds={"freshness": {"unit": "ms", "range": ["50", "400"]}})
        undeclared = offer(self.doc, self.bind, bounds={})
        other_unit = offer(self.doc, self.bind, bounds={"freshness": {"unit": "s", "range": ["0", "1"]}})
        stranger = offer(self.doc, self.bind, identity={"provider": "org.example.unlisted",
                                                       "implementation": {"name": "synthetic", "version": "0",
                                                                          "source_sha256": "1" * 64}})
        unverified = offer(self.doc, self.bind)
        unverified["binding"]["sha256"] = "0" * 64
        cases = ((digest_changed, ["CONTRACT_DIGEST_MISMATCH"]),
                 (version_changed, ["CONTRACT_VERSION_MISMATCH"]),
                 (id_changed, ["CONTRACT_ID_MISMATCH"]),
                 (stale, ["VALIDITY_EXPIRED"]),
                 (pending, ["VALIDITY_PENDING"]),
                 (silent, ["CAPABILITY_UNSUPPORTED"]),
                 (short, ["OPERATING_BOUNDS_EXCEEDED"]),
                 (raised, ["OPERATING_BOUNDS_EXCEEDED"]),
                 (undeclared, ["OPERATING_BOUNDS_EXCEEDED"]),
                 (other_unit, ["BOUND_UNIT_MISMATCH"]),
                 (stranger, ["IDENTITY_MISMATCH"]),
                 (unverified, ["BINDING_UNVERIFIED"]))
        for case, expected in cases:
            with self.subTest(offer=case["id"], expected=expected):
                candidate = self.reasons([case], [self.bind])
                self.assertEqual(candidate["disposition"], "REFUSED")
                self.assertEqual(candidate["reasons"], expected)
        refused = match_offers(self.need, [offer(self.doc, self.bind, id="org.example.refused_a", capabilities=[]),
                                           offer(self.doc, self.bind, id="org.example.refused_b",
                                                  valid_to="2026-02-01T00:00:00Z")],
                               self.doc, [self.bind], AS_OF)
        self.assertEqual(refused["status"], "NO_OFFER_MATCHED")
        self.assertEqual(refused["matched"], [])
        self.assertEqual([c["offer_id"] for c in refused["candidates"]],
                         ["org.example.refused_a", "org.example.refused_b"])
        self.assertEqual([c["reasons"] for c in refused["candidates"]],
                         [["CAPABILITY_UNSUPPORTED"], ["VALIDITY_EXPIRED"]])
        for candidate in refused["candidates"]:
            self.assertTrue(set(candidate["reasons"]) <= set(REASONS), candidate["reasons"])

    def test_reason_codes_for_mapping_and_degraded_capability(self):
        exact_only = requirement(self.doc, mappings=["exact"])
        candidate = self.reasons([self.offer], [self.bind], need=exact_only)
        self.assertEqual(candidate["reasons"], ["MAPPING_INCOMPATIBLE"])
        self.assertEqual(candidate["detail"]["MAPPING_INCOMPATIBLE"], [OPTIONAL])
        degraded = binding(self.doc)
        degraded["members"][REQUIRED] = {"target": None, "classification": "unsupported", "assumptions": [],
                                         "losses": ["no synthetic mapping"], "evidence_refs": []}
        candidate = self.reasons([offer(self.doc, degraded)], [degraded])
        self.assertEqual(candidate["reasons"], ["MAPPING_BLOCKED", "MAPPING_INCOMPATIBLE"])
        self.assertEqual(candidate["detail"]["MAPPING_BLOCKED"], [REQUIRED])
        lossy = binding(self.doc)
        lossy["members"][OPTIONAL] = {"target": "synthetic:note", "classification": "lossy", "assumptions": [],
                                      "losses": ["synthetic note precision is lost"], "evidence_refs": []}
        candidate = self.reasons([offer(self.doc, lossy)], [lossy])
        self.assertEqual(candidate["reasons"], ["MAPPING_INCOMPATIBLE", "CAPABILITY_UNSUPPORTED"])
        self.assertEqual(candidate["detail"]["CAPABILITY_UNSUPPORTED"], [OPTIONAL])
        unused = binding(self.doc, id="org.example.other_binding")
        self.assertEqual(self.reasons([self.offer], [unused])["reasons"], ["BINDING_UNVERIFIED"])
        # A supplied record is only depth-checked before use, so one validate_binding refuses pins
        # the candidate that references it. It must not abort the report for every other offer.
        broken = binding(self.doc)
        broken["members"][REQUIRED]["classification"] = "not a classification"
        candidate = self.reasons([offer(self.doc, broken)], [broken])
        self.assertEqual(candidate["reasons"], ["BINDING_UNVERIFIED"])
        self.assertEqual(candidate["disposition"], "REFUSED")
        report = match_offers(self.need, [offer(self.doc, broken),
                                         offer(self.doc, self.bind, id="org.example.provider.healthy")],
                             self.doc, [self.bind, broken], AS_OF)
        self.assertEqual([(c["offer_id"], c["reasons"]) for c in report["candidates"]],
                         [("org.example.provider.healthy", []), ("org.example.provider.offer",
                                                                  ["BINDING_UNVERIFIED"])])

    def test_supplied_records_are_bounded_and_unique(self):
        with self.assertRaisesRegex(InvalidContract, "one offer record per ID and version"):
            match_offers(self.need, [self.offer, offer(self.doc, self.bind)], self.doc, [self.bind], AS_OF)
        with self.assertRaisesRegex(InvalidContract, "duplicate supplied binding record"):
            match_offers(self.need, [self.offer], self.doc, [self.bind, dict(self.bind)], AS_OF)
        with self.assertRaises(InvalidContract):
            match_offers(self.need, [self.offer], self.doc, [self.bind], "2026-06-01")
        with self.assertRaises(InvalidContract):
            match_offers(requirement(self.doc, contract={"id": "org.example.other", "version": "1.0.0",
                                                        "sha256": "3" * 64}), [self.offer], self.doc,
                         [self.bind], AS_OF)


    def test_ir_interop_records_use_the_core_endpoint_and_unit_grammars(self):
        """A record must not pass its own schema and then be refused as invalid.

        The endpoint and unit forms are decided once, in core.md section 3 and in oaif.contract.
        Both interop record schemas route their bound slots through defs carrying those exact
        patterns, so the looser shapes an unvalidated schema would admit -- a redundant trailing
        fractional zero, negative zero, and a rational over a denominator of one -- are refused at
        the structural layer too.
        """
        from oaif.contract import RANGE_TOKEN_RX, UNIT_RX
        for name in ("provider-offer", "consumer-requirement"):
            schema = read_local_schema(f"{name}.schema.json")
            with self.subTest(schema=name):
                self.assertEqual(schema["$defs"]["exact"]["pattern"], RANGE_TOKEN_RX.pattern)
                self.assertEqual(schema["$defs"]["unit"]["pattern"], UNIT_RX.pattern)
                self.assertEqual(schema["$defs"]["bound"]["properties"]["unit"]["$ref"],
                                 "#/$defs/unit")
                self.assertEqual(schema["$defs"]["bound"]["properties"]["range"]["items"]["$ref"],
                                 "#/$defs/exact")
                # Bound as the root, with the document's $defs supplied, so the relative
                # pointers inside it resolve the way they do in a whole-record instance.
                checker = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/bound"})
                for bad in ("1.0", "1.50", "-0", "3/1"):
                    self.assertFalse(checker.is_valid({"unit": "m", "range": [bad, "2"]}),
                                     f"{bad} passes the schema but oaif.contract refuses it")
                for spaced in ("m /s", "m ", "é", "m/s/"):
                    self.assertFalse(checker.is_valid({"unit": spaced, "range": ["1", "2"]}),
                                     f"{spaced!r} is admitted as a unit code")
                for good in ("1", "-1", "1.5", "-1/2", "0"):
                    self.assertTrue(checker.is_valid({"unit": "m", "range": [good, "2"]}),
                                    f"{good} is a declared endpoint form")
        # interface.schema.json carries the same $defs/unit block and is not one of the two records
        # this loop walks, so pin it here instead of leaving it free to drift from the checker.
        self.assertEqual(read_local_schema("interface.schema.json")["$defs"]["unit"]["pattern"],
                         UNIT_RX.pattern,
                         "the interface unit vocabulary diverged from oaif.contract.UNIT_RX")

    def test_ir_unit_class_admits_no_ascii_range_span(self):
        """``+-_`` inside a character class is the span U+002B..U+005F, not three literals.

        Read as a span it admitted ',', ':', ';', '<', '=', '>', '?', '@' and the backslash as
        interior characters of a unit code -- nine ASCII positions the specification never declares
        -- which is fail-open intake at the vocabulary check rather than a style complaint. The
        hyphen now sits last in all four copies of the pattern. Both directions are asserted so a
        reorder that recreates the span cannot pass as cosmetic, and the schemas are checked
        behaviourally as well as textually because a normative schema that disagrees with the
        checker is a second authority.
        """
        from oaif.contract import UNIT_RX
        range_only = (",", ":", ";", "<", "=", ">", "?", "@", chr(92))
        intended = ("m", "m/s", "kg.m-2", "m.s-1", "m_2", "%", "rad/s2", "m^2", "(m/s)", "{custom}")
        for character in range_only:
            with self.subTest(character=character):
                self.assertFalse(UNIT_RX.fullmatch("m" + character + "s"),
                                 f"{character!r} is still admitted between two terms")
        for form in intended:
            with self.subTest(form=form):
                self.assertTrue(UNIT_RX.fullmatch(form), f"{form!r} is a declared unit form")
        patterns = {UNIT_RX.pattern,
                    read_local_schema("interface.schema.json")["$defs"]["unit"]["pattern"],
                    read_local_schema("provider-offer.schema.json")["$defs"]["unit"]["pattern"],
                    read_local_schema("consumer-requirement.schema.json")["$defs"]["unit"]["pattern"]}
        self.assertEqual(len(patterns), 1,
                         f"the unit vocabulary is declared {len(patterns)} different ways")
        for name in ("interface", "provider-offer", "consumer-requirement"):
            schema = read_local_schema(f"{name}.schema.json")
            checker = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/unit"})
            for character in range_only:
                with self.subTest(schema=name, character=character):
                    self.assertFalse(checker.is_valid("m" + character + "s"),
                                     f"{name} schema admits {character!r} as a unit code")
            for form in ("m/s", "kg.m-2", "m_2"):
                with self.subTest(schema=name, form=form):
                    self.assertTrue(checker.is_valid(form), f"{name} schema refuses {form!r}")


if __name__ == "__main__":
    unittest.main()
