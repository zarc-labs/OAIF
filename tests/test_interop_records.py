"""Provider offer and consumer requirement records and offline policy-constrained matching."""
import unittest

from jsonschema import Draft202012Validator
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema
from oaif.interop import REASONS, match_offers, validate_offer, validate_requirement

EX = ROOT / "examples"
AS_OF = "2026-06-01T00:00:00Z"
START = "2026-01-01T00:00:00Z"
END = "2026-12-31T00:00:00Z"
OPTIONAL = "diagnostic_note"
REQUIRED = "observation"


def contract():
    return load(EX / "external_observation.yaml")


def binding(doc, **changes):
    record = {
        "format": "oaif.binding/2.0.0",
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
        "format": "oaif.provider-offer/2.0.0",
        "id": "org.example.provider.offer",
        "version": "1.0.0",
        "status": "review_only",
        "contract": {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)},
        "binding": {"id": bind["id"], "version": bind["version"], "sha256": digest(bind)},
        "capabilities": [OPTIONAL],
        "bounds": {"freshness": {"unit": "ms", "range": ["0", "100"]}},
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
        "format": "oaif.consumer-requirement/2.0.0",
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
        for pin in ({"id": "org.example.other", "version": "1.0.0", "sha256": digest(self.doc)},
                    {"id": self.doc["id"], "version": "2.0.0", "sha256": digest(self.doc)}):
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
        version_changed = offer(self.doc, self.bind, contract={"id": self.doc["id"], "version": "2.0.0",
                                                              "sha256": digest(self.doc)})
        id_changed = offer(self.doc, self.bind, contract={"id": "org.example.other", "version": self.doc["version"],
                                                          "sha256": digest(self.doc)})
        silent = offer(self.doc, self.bind, capabilities=[])
        wider = offer(self.doc, self.bind, bounds={"freshness": {"unit": "ms", "range": ["0", "1000"]}})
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
                 (wider, ["OPERATING_BOUNDS_EXCEEDED"]),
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


if __name__ == "__main__":
    unittest.main()
