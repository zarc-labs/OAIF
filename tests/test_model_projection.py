"""Per-clause enforcement for the specialized model projections and IDL name refusals.

Every check here is offline: a facet declaration is refused by the projection guard with
the field-level reason naming the clause it cannot carry, and a reserved identifier or a
non-JSON document is refused by the restricted reader. No native compiler, vendor toolchain
or model runtime is invoked, so nothing here is evidence of native conformance.
"""
import copy
import json
import re
import unittest
from unittest import mock

from oaif import models
from oaif.contract import ROOT, InvalidContract, load, validate

CONTRACT = ROOT / "examples" / "bindings" / "observation.yaml"

# Facet bodies taken verbatim from the checked-in example contracts that declare them, so
# each fixture below is a declaration the reference checker itself accepts. The only edited
# value is facets.agent.exposed_members, which names a member of this contract.
AI = {"model_format": "ONNX", "model_ref": "synthetic:model-not-supplied", "model_version": "1.0.0",
      "artifact_sha256": "0" * 64, "intended_use": "Offline demonstration only",
      "uncertainty": "Detection confidence is a score, not guaranteed correctness",
      "fallback": "Return unavailable"}
RESOURCE = {"max_payload_bytes": 1048576, "max_memory_bytes": 16777216,
            "max_concurrency": 2, "allocation": "bounded"}
COMPUTE = {"devices": ["cpu", "gpu", "npu"], "transfer": "shared", "synchronization": "fence",
           "lifetime": "owner_retained", "max_inflight": 2,
           "fallback": "Refuse unsupported buffer or device"}
AGENT = {"exposed_members": ["count"], "approval": "read_only",
         "policy_ref": "synthetic:catalog-policy"}
TRUST = {"identity": "mutual", "policy_ref": "example-policy:review-only", "integrity": True,
         "confidentiality": True, "audit": True, "revocation": "required"}
ROBOTICS = {"frames": ["world", "base"], "reference_frame": "world",
            "convention": "right-handed Cartesian metres", "time_semantics": "Sample production clock"}
SIMULATION = {"time_mode": "virtual", "seed": "123", "replay": "deterministic_required",
              "scenario_ref": "synthetic:bench"}
TIMING = {"class": "soft", "clock": {"id": "virtual_sim", "kind": "simulation"},
          "deadline_ns": "5000000", "freshness_ns": "20000000", "jitter_ns": "1000000",
          "on_miss": "discard", "period_ns": "10000000"}


def contract_with(facets=None, types=None, members=None, profiles=None, extensions=None):
    """A copy of the checked-in projection contract carrying one declared clause set."""
    doc = load(CONTRACT)
    if facets is not None:
        doc["facets"] = copy.deepcopy(facets)
    if types is not None:
        doc["types"] = copy.deepcopy(types)
    if members is not None:
        for name, member in members.items():
            doc["members"][name] = copy.deepcopy(member)
    if profiles is not None:
        doc["profiles"] = list(profiles)
    if extensions is not None:
        doc["required_extensions"] = copy.deepcopy(extensions)
    return doc


def rename(contract, source, target):
    """Rename one member, keeping its declaration, so its name reaches the IDL guard."""
    doc = copy.deepcopy(contract)
    doc["members"][target] = doc["members"].pop(source)
    return doc


class ModelProjectionClauses(unittest.TestCase):
    def setUp(self):
        self.base = load(CONTRACT)

    def refusal(self, doc, member, profile):
        """Return the field-level location and reason the projection guard reported."""
        with self.assertRaises(InvalidContract) as caught:
            models.plan(doc, member, profile)
        location, _, reason = str(caught.exception).partition(":")
        return location.strip(), reason.strip()

    def test_mp_ai_facet_clauses_are_refused_by_name(self):
        doc = contract_with({"ai": AI, "resource": RESOURCE})
        validate(doc)  # the declaration itself is conformant; only the mapping is refused
        location, reason = self.refusal(doc, "count", "vss_sensor_u32")
        self.assertEqual(location, "facets.ai")
        for clause in ("artifact reference", "digest", "version", "intended use",
                       "uncertainty", "fallback"):
            self.assertIn(clause, reason, f"facets.ai refusal omits {clause!r}")
        self.assertEqual(self.refusal(contract_with({"resource": RESOURCE}), "count",
                                      "vss_sensor_u32")[0], "facets.resource")
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["profile"],
                         "vss_sensor_u32")

    def test_mp_agent_facet_capability_and_effect_clauses_are_refused(self):
        doc = contract_with({"agent": AGENT, "trust": TRUST})
        validate(doc)
        location, reason = self.refusal(doc, "count", "vss_sensor_u32")
        self.assertEqual(location, "facets.agent")
        self.assertIn("exposed member set", reason)
        self.assertIn("approval level", reason)
        self.assertIn("policy reference", reason)
        self.assertEqual(self.refusal(contract_with({"trust": TRUST}), "count",
                                      "wot_property_u32")[0], "facets.trust")
        # The agent clause is what the projection cannot express (asserted above), so the
        # surviving proof here is that a contract declaring no agent facet still projects.
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["member"], "count")

    def test_mp_device_buffer_facet_clause_is_refused(self):
        doc = contract_with({"compute": COMPUTE, "resource": RESOURCE})
        validate(doc)
        location, reason = self.refusal(doc, "count", "vss_sensor_u32")
        self.assertEqual(location, "facets.compute")
        for clause in ("device class", "transfer mode", "ownership", "synchronization",
                       "lifetime"):
            self.assertIn(clause, reason, f"facets.compute refusal omits {clause!r}")
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["member"], "count")

    def test_mp_tensor_member_is_refused_by_type_clause(self):
        doc = contract_with(types={"Grid": {"kind": "tensor", "element": "uint32",
                                           "shape": [4, {"max": 8}], "layout": "row_major"}},
                            members={"grid": {"kind": "property", "type": "Grid",
                                              "access": "read"}})
        validate(doc)
        location, reason = self.refusal(doc, "grid", "vss_sensor_u32")
        self.assertEqual(location, "members.grid.type")
        self.assertIn("tensor", reason)
        alias = contract_with(types={"Qty": {"kind": "scalar", "base": "uint64"}},
                              members={"wide": {"kind": "property", "type": "Qty",
                                                "access": "read"}})
        validate(alias)
        wide_location, wide_reason = self.refusal(alias, "wide", "vss_sensor_u32")
        self.assertEqual(wide_location, "members.wide.type")
        self.assertNotIn("tensor", wide_reason)
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["member"], "count")

    def test_mp_robotics_frame_and_time_clauses_are_refused(self):
        doc = contract_with({"robotics": ROBOTICS})
        validate(doc)
        location, reason = self.refusal(doc, "count", "vss_sensor_u32")
        self.assertEqual(location, "facets.robotics")
        for clause in ("frame set", "reference frame", "convention", "time semantics"):
            self.assertIn(clause, reason, f"facets.robotics refusal omits {clause!r}")
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["member"], "count")

    def test_mp_simulation_clock_and_replay_clauses_are_refused(self):
        doc = contract_with({"simulation": SIMULATION, "timing": TIMING})
        validate(doc)
        location, reason = self.refusal(doc, "count", "vss_sensor_u32")
        self.assertEqual(location, "facets.simulation")
        for clause in ("time mode", "seed", "replay", "scenario reference"):
            self.assertIn(clause, reason, f"facets.simulation refusal omits {clause!r}")
        self.assertEqual(self.refusal(contract_with({"timing": TIMING}), "count",
                                      "vss_sensor_u32")[0], "facets.timing")
        self.assertEqual(models.plan(self.base, "count", "vss_sensor_u32")["member"], "count")

    def test_mp_facet_clause_table_matches_the_interface_schema(self):
        schema = json.loads((ROOT / "schemas" / "interface.schema.json").read_text(encoding="utf-8"))
        declared = set(schema["$defs"]["facets"]["properties"])
        self.assertEqual(set(models.FACET_CLAUSES), declared,
                         "the projection guard's clause table and the facet schema disagree")
        self.assertFalse(schema["$defs"]["facets"]["additionalProperties"],
                         "an open facet schema would let an unlisted clause through the table")
        for name, clause in models.FACET_CLAUSES.items():
            with self.subTest(facet=name):
                self.assertTrue(clause.strip(), f"{name} has an empty clause description")

    def test_mp_profile_family_tables_are_disjoint_and_exhaustive(self):
        families = {"YAML": models.YAML_PROFILES, "JSON": models.JSON_PROFILES,
                    "TEXT": models.TEXT_PROFILES}
        self.assertEqual(set().union(*families.values()), set(models.PROFILES),
                         "a model profile has no declared native-syntax family")
        for outer, inner in (("YAML", "JSON"), ("YAML", "TEXT"), ("JSON", "TEXT")):
            self.assertFalse(families[outer] & families[inner],
                             f"{outer} and {inner} families overlap")
        idl = models.IDL_PROFILES
        self.assertTrue(idl, "no profile is recognised as an IDL family")
        self.assertTrue(idl <= set(models.PROFILES),
                        "the IDL family names a profile the registry does not declare")
        # The prose is not how the guard selects its family, so this compares them rather than
        # re-deriving one from the other: a reworded technology string that drops the word "IDL"
        # must not silently narrow which projections refuse a reserved identifier.
        named = {profile for profile, (_, technology) in models.PROFILES.items() if "IDL" in technology}
        self.assertEqual(idl, named,
                         f"the IDL family declares {sorted(idl)} but the technology prose names "
                         f"{sorted(named)}; a profile added to one must be added to the other, and "
                         "a reworded description must keep naming the family it belongs to")

    def test_mp_reserved_idl_names_are_refused_for_every_idl_projection(self):
        self.assertGreater(len(models.IDL_RESERVED), 80,
                           "the reserved set has shrunk below the OMG IDL keyword list")
        for profile, source in (("omg_idl_property_u32", "count"), ("ifex_event_u32", "observed")):
            for name in sorted(models.IDL_RESERVED):
                with self.subTest(profile=profile, name=name):
                    location, reason = self.refusal(rename(self.base, source, name),
                                                    name, profile)
                    self.assertEqual(location, "members." + name + ".name")
                    self.assertIn("reserved or enclosing IDL identifier", reason)

    def test_mp_unreserved_idl_names_are_accepted_for_idl_projections(self):
        for profile, source, name in (("omg_idl_property_u32", "count", "wheel_speed"),
                                      ("ifex_event_u32", "observed", "sample_ready")):
            with self.subTest(profile=profile, name=name):
                doc = rename(self.base, source, name)
                validate(doc)
                self.assertEqual(models.plan(doc, name, profile)["member"], name)
        self.assertIsNone(models.check_idl_identifier("OaifReviewObservation", "dds.typename"))

    def test_mp_illegal_idl_identifier_forms_are_refused_by_the_shared_guard(self):
        for bad, clause in (("2count", "not a legal"), ("-count", "not a legal"),
                            ("read only", "not a legal"), ("", "not a legal"),
                            ("Observation", "reserved or enclosing"),
                            ("OaifReview", "reserved or enclosing")):
            with self.subTest(name=bad):
                with self.assertRaises(InvalidContract) as caught:
                    models.check_idl_identifier(bad, "members.x.name")
                self.assertIn(clause, str(caught.exception))

    def test_mp_emitted_enclosing_idl_names_are_pinned_in_the_reserved_set(self):
        plan = models.plan(self.base, "count", "omg_idl_property_u32")
        emitted = re.findall(r"\b(?:module|interface)\s+([A-Za-z][A-Za-z0-9]*)",
                             models.native_object(self.base, plan))
        self.assertEqual(len(emitted), 2, f"expected a module and an interface scope: {emitted}")
        for name in emitted:
            with self.subTest(enclosing=name):
                self.assertIn(name.lower(), models.IDL_RESERVED,
                              f"{name} is an emitted enclosing scope but is not reserved here")

    def test_mp_json_native_projections_refuse_non_json_input_classes(self):
        for profile, member in (("wot_property_u32", "count"), ("asyncapi_event_u32", "observed")):
            plan = models.plan(self.base, member, profile)
            document = models.export(self.base, plan)
            for label, text in (
                    ("yaml block", "count: 1\n"),
                    ("yaml with anchor", "a: &x 1\nb: *x\n"),
                    ("jsonc comment", "// pinned\n" + document),
                    ("trailing comma", document.replace("{", "{,", 1)),
                    ("two documents", document + document),
                    ("newline delimited", document + "{}\n"),
                    ("binary", "\x00\x01\x02"),
                    ("idl text", "module OaifReview { interface Observation {}; };"),
                    ("byte order mark", "\ufeff" + document),
                    ("empty", "")):
                with self.subTest(profile=profile, form=label):
                    with self.assertRaises(InvalidContract) as caught:
                        models.assert_exact_projection(self.base, plan, text)
                    self.assertTrue(str(caught.exception).startswith("artifact:"),
                                    f"{label} did not refuse at the artifact field")
                    self.assertIn("JSON-native projection", str(caught.exception))
            # These are syntactically valid JSON, so the syntax classifier passes and the
            # strict reader is what refuses them; both paths must still refuse.
            drifted = dict(json.loads(document), unexpected_review_field="added")
            for label, text in (
                    ("duplicate key", document.replace('"title"', '"title": 1, "title"', 1)),
                    ("float", document.replace('"minimum": 0', '"minimum": 0.5', 1)),
                    ("nan constant", document.replace('"minimum": 0', '"minimum": NaN', 1)),
                    ("extra field", json.dumps(drifted, indent=2) + "\n")):
                with self.subTest(profile=profile, form=label):
                    self.assertIsInstance(json.loads(text), dict,
                                          f"{label} is not even parseable JSON")
                    self.assertRaises(InvalidContract, models.assert_exact_projection,
                                      self.base, plan, text)
            self.assertEqual(models.assert_exact_projection(self.base, plan, document)["status"],
                             "EXACT_RESTRICTED_PROJECTION")

    def test_mp_json_native_projections_refuse_non_text_and_oversized_input(self):
        plan = models.plan(self.base, "count", "wot_property_u32")
        document = models.export(self.base, plan)
        for label, text, clause in (
                ("bytes", b"{}", "bounded text"),
                ("none", None, "bounded text"),
                ("parsed object", {}, "bounded text"),
                ("unpaired surrogate", "\ud800", "not encodable as UTF-8"),
                ("oversized", document + "x" * models.MAX_PROJECTION_BYTES, "projection bound")):
            with self.subTest(form=label):
                with self.assertRaises(InvalidContract) as caught:
                    models.assert_exact_projection(self.base, plan, text)
                message = str(caught.exception)
                self.assertTrue(message.startswith("artifact:"),
                                f"{label} refused outside the artifact field: {message}")
                self.assertIn(clause, message)
        self.assertEqual(models.assert_exact_projection(
            self.base, plan, document[:models.MAX_PROJECTION_BYTES])["status"],
            "EXACT_RESTRICTED_PROJECTION")

    def test_mp_unmapped_native_family_is_refused_instead_of_defaulting_to_json(self):
        plan = models.plan(self.base, "count", "dbc_signal_u32")
        document = models.export(self.base, plan)
        with mock.patch.object(models, "TEXT_PROFILES", frozenset()), \
                mock.patch.object(models, "YAML_PROFILES", frozenset()), \
                mock.patch.object(models, "JSON_PROFILES", frozenset()):
            with self.assertRaises(InvalidContract) as caught:
                models.assert_exact_projection(self.base, plan, document)
        self.assertIn("no restricted reader", str(caught.exception))

    def test_mp_profile_and_extension_declarations_refuse_at_their_owning_field(self):
        profiled = contract_with({"resource": RESOURCE}, profiles=["embedded"])
        validate(profiled)
        self.assertEqual(self.refusal(profiled, "count", "vss_sensor_u32")[0],
                         "profiles.embedded")
        extended = contract_with(
            {"resource": RESOURCE}, profiles=["embedded"],
            extensions={"org.example.review.mapping": {
                "specification": {"uri": "urn:example:synthetic", "version": "1",
                                  "sha256": "a" * 64}, "scope": "Adds a required semantic"}})
        # Informational data for the same namespace, so the refusal is the unadmitted-extension
        # rule rather than a complaint about the extension's shape.
        extended["extensions"] = {"org.example.review.mapping": {"note": "review only"}}
        with self.assertRaises(InvalidContract) as caught:
            models.plan(extended, "count", "vss_sensor_u32")
        self.assertIn("UNSUPPORTED_REQUIRED_EXTENSION", str(caught.exception))
        self.assertEqual(models.plan(contract_with(profiles=[]), "count",
                                     "vss_sensor_u32")["member"], "count")


if __name__ == "__main__":
    unittest.main()
