"""Composition semantics: profiles, facet conflicts and the closed outcome set.

Every case below is a declaration-only review. Nothing here asserts runtime behaviour,
deployment eligibility or qualification: the checker's own report keeps those NOT_ASSESSED.
Vocabulary (profile names, required facets, timing classes, state modes, member kinds, outcome
categories, the pinned-contract cap) is read from the registry, the schemas and oaif.outcome at
test time, so this file never restates a list it expects the code to derive.
"""
import ast
import copy
import inspect
import json
import unittest

from oaif import composition, outcome
from oaif.composition import (check_accumulated_profiles, check_contract_outcomes, check_dialect,
                              check_registry_membership, check_seam, enum_values, facet_field,
                              freshness_facet, kind_named_by, member_kinds, pinned_contract_limit,
                              profile_registry, state_modes, timing_class_order, validate_composition)
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema, validate

EX = ROOT / "examples"
COMPOSITION_SOURCE = inspect.getsource(composition)


def phase_of_meaning(category):
    """The phase the vocabulary's own meaning sentence states, read independently of the map.

    oaif/outcome.py assigns phases from specification/core.md:72-73; the categories it phrases as
    "the request was ..." are acceptance-phase and those it phrases as "the interaction ..." are
    completion-phase, which is the same split without depending on the map under test.
    """
    meaning = outcome.OUTCOMES[category]
    if "the request was" in meaning:
        return "acceptance"
    if "the interaction " in meaning:
        return "completion"
    return None


def contract(name):
    """One checked-in contract example, freshly loaded and unmutated."""
    return load(EX / (name + ".yaml"))


def interface():
    return read_local_schema("interface.schema.json")


def registry_file():
    return json.loads((ROOT / "schemas" / "profiles.json").read_text(encoding="utf-8"))


def literals(module_source):
    """Every string literal written in a module, for the derive-don't-restate gate."""
    found = set()
    for node in ast.walk(ast.parse(module_source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.add(node.value)
    return found


def declaring_outcomes(name, member, categories):
    """A copy of an example contract with one member outcome declaration added."""
    document = contract(name)
    document["members"][member]["outcomes"] = list(categories)
    return document


def review(alias_to_doc, components, connections, profiles=None):
    """Build a composition whose pins are exactly the supplied documents."""
    pins = {alias: {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}
            for alias, doc in alias_to_doc.items()}
    document = {"format": "oaif.composition/2.0.0", "id": "org.example.composition_review",
                "version": "1.0.0",
                "description": "Synthetic review graph; no runtime, deployment or approval claim.",
                "contracts": pins, "components": components, "connections": connections}
    if profiles is not None:
        document["profiles"] = profiles
    return document, list(alias_to_doc.values())


def pinned(alias_to_doc, profiles=None):
    """Each contract is provided by its own component and consumed by one observer."""
    components = {alias: {"provides": [alias], "requires": []} for alias in alias_to_doc}
    components["Observer"] = {"provides": [], "requires": sorted(alias_to_doc)}
    return review(alias_to_doc, components,
                  [{"provider": alias, "consumer": "Observer", "contract": alias}
                   for alias in sorted(alias_to_doc)], profiles)


def chain(in_alias, out_alias, in_doc, out_doc, profiles=None):
    """Source provides in_doc, Bridge consumes it and offers out_doc, Sink consumes that."""
    return review({in_alias: in_doc, out_alias: out_doc},
                  {"Source": {"provides": [in_alias], "requires": []},
                   "Bridge": {"provides": [out_alias], "requires": [in_alias]},
                   "Sink": {"provides": [], "requires": [out_alias]}},
                  [{"provider": "Source", "consumer": "Bridge", "contract": in_alias},
                   {"provider": "Bridge", "consumer": "Sink", "contract": out_alias}],
                  profiles)


class GraphIncompatibilities(unittest.TestCase):
    """Which incompatibility classes the graph layer refuses, and that it still refuses them."""

    def test_cp_review_refuses_the_graph_classes_it_already_refused(self):
        base, docs = review(
            {"Speed": contract("embedded_speed"), "Perception": contract("ai_perception")},
            {"Sensor": {"provides": ["Speed"], "requires": []},
             "Compute": {"provides": ["Perception"], "requires": ["Speed"]}},
            [{"provider": "Sensor", "consumer": "Compute", "contract": "Speed"}])
        self.assertEqual(validate_composition(copy.deepcopy(base), docs)["status"], "VALID_REVIEW_GRAPH")
        cases = []
        reused = copy.deepcopy(base)
        reused["contracts"]["Second"] = dict(reused["contracts"]["Speed"])
        cases.append((reused, docs, "only one alias"))
        conflicting = copy.deepcopy(base)
        conflicting["contracts"]["Second"] = dict(conflicting["contracts"]["Speed"],
                                                  sha256="0" * 64)
        cases.append((conflicting, docs, "conflicting digests"))
        cases.append((copy.deepcopy(base), docs[:1], "supply exactly the documents"))
        cases.append((copy.deepcopy(base), docs + [contract("embedded_speed")],
                      "duplicate supplied contract"))
        orphan = copy.deepcopy(base)
        orphan["components"] = {"Sensor": {"provides": ["Speed"], "requires": []}}
        cases.append((orphan, docs, "every pinned contract must have a component role"))
        unknown = copy.deepcopy(base)
        unknown["components"]["Sensor"]["requires"] = ["Absent"]
        cases.append((unknown, docs, "known contract role"))
        bare = copy.deepcopy(base)
        bare["components"]["Sensor"] = {"provides": [], "requires": []}
        cases.append((bare, docs, "at least one known contract role"))
        wrong = copy.deepcopy(base)
        wrong["connections"][0]["contract"] = "Perception"
        cases.append((wrong, docs, "provider and consumer roles"))
        for graph, supplied, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(InvalidContract, reason):
                validate_composition(graph, supplied)
        partial = copy.deepcopy(base)
        partial["connections"] = []
        self.assertEqual(validate_composition(partial, docs)["status"], "REQUIRED_CONNECTION_BLOCKED")
        self.assertEqual(validate_composition(partial, docs)["unresolved"],
                         [{"consumer": "Compute", "contract": "Speed"}])

    def test_cp_example_review_reports_the_derived_accumulation(self):
        graph = load(EX / "compositions" / "mixed_system.json")
        names = ("embedded_speed", "ai_perception", "fleet_events", "external_observation")
        docs = [contract(name) for name in names]
        result = validate_composition(graph, docs)
        registry, registry_format = profile_registry()
        derived = {p for doc in docs for p in doc.get("profiles", [])}
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(result["profiles"], sorted(derived))
        self.assertEqual(result["profile_registry"], registry_format)
        self.assertEqual(result["dialect"], registry_format.rsplit("/", 1)[-1].split(".")[0])
        self.assertTrue(derived <= set(registry))
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")


class Derivation(unittest.TestCase):
    """The reviewer reads its vocabulary from one owner; it keeps no second copy."""

    def test_cp_profile_vocabulary_is_read_from_the_registry(self):
        registry, registry_format = profile_registry()
        self.assertEqual(registry, registry_file()["profiles"])
        self.assertEqual(registry_format, registry_file()["format"])
        schema = interface()
        self.assertEqual(sorted(registry), sorted(schema["properties"]["profiles"]["items"]["enum"]))
        stray = sorted(name for name in registry if name in literals(COMPOSITION_SOURCE))
        self.assertEqual(stray, [], "composition.py restates registry profile name(s): " + ", ".join(stray))

    def test_cp_facet_field_anchors_are_read_from_the_interface_schema(self):
        facets = interface()["$defs"]["facets"]["properties"]
        self.assertTrue(set(composition.COMPARED_FACETS) <= set(facets))
        self.assertEqual(facet_field("resource", "max_payload_bytes"), "max_payload_bytes")
        self.assertEqual(enum_values("distribution", "connectivity", ("intermittent", "offline")),
                         ("intermittent", "offline"))
        self.assertTrue(set(("intermittent", "offline"))
                        <= set(facets["distribution"]["properties"]["connectivity"]["enum"]))
        with self.assertRaises(InvalidContract):
            facet_field("resource", "max_bytes_that_was_never_declared")
        with self.assertRaises(InvalidContract):
            enum_values("distribution", "partition", ("replay_later",))

    def test_cp_state_modes_and_member_kinds_are_derived(self):
        facets = interface()["$defs"]["facets"]["properties"]
        self.assertEqual(list(state_modes()),
                         sorted(variant["properties"]["mode"]["const"] for variant in facets["state"]["oneOf"]))
        self.assertEqual(list(member_kinds()),
                         [variant["properties"]["kind"]["const"]
                          for variant in interface()["$defs"]["member"]["oneOf"]])
        # The profile-to-kind assertion the reviewer can derive today, pinned so that a new
        # collision becomes a visible decision instead of a silent rule change.
        registry, _ = profile_registry()
        kinds = member_kinds()
        self.assertEqual({p: kind_named_by(p, kinds) for p in sorted(registry) if kind_named_by(p, kinds)},
                         {"streaming": "stream"})

    def test_cp_pinned_contract_cap_is_derived_from_the_schema(self):
        schema = json.loads((ROOT / "schemas" / "composition.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(pinned_contract_limit(), schema["properties"]["contracts"]["maxProperties"])
        self.assertNotIn("128", literals(COMPOSITION_SOURCE),
                         "composition.py caps contracts with a written number, not the schema bound")

    def test_cp_timing_class_order_is_derived_from_the_schema(self):
        classes = interface()["$defs"]["facets"]["properties"]["timing"]["properties"]["class"]["enum"]
        self.assertEqual(list(timing_class_order()), classes)
        self.assertEqual(classes[0], "hard", "the schema no longer lists the strictest class first")
        self.assertEqual(classes[-1], "best_effort", "the schema no longer lists the droppable class last")
        prose = (ROOT / "specification" / "profiles.md").read_text(encoding="utf-8")
        self.assertIn("Best effort may drop", prose)


class ProfileComposition(unittest.TestCase):
    """OAIF2-011: composing profiles must reject incompatible declarations."""

    def test_cp_declared_profile_outside_the_registry_is_refused(self):
        graph, docs = pinned({"Fleet": contract("fleet_events")}, profiles=["magnetometer"])
        with self.assertRaisesRegex(InvalidContract, "not in the profile registry"):
            validate_composition(graph, docs)

    def test_cp_claimed_profile_facet_gap_is_refused(self):
        graph, docs = pinned({"Speed": contract("embedded_speed")}, profiles=["robotics"])
        with self.assertRaisesRegex(InvalidContract, r"profiles\.robotics: requires facet\(s\) robotics"):
            validate_composition(graph, docs)
        graph, docs = pinned({"Robot": contract("robot_observation")}, profiles=["robotics"])
        self.assertEqual(validate_composition(graph, docs)["profiles"],
                         sorted(set(contract("robot_observation")["profiles"]) | {"robotics"}))

    def test_cp_conflicting_state_profiles_are_refused(self):
        graph, docs = pinned({"Config": contract("stateful_config")}, profiles=["stateless"])
        with self.assertRaisesRegex(InvalidContract, "cannot coexist"):
            validate_composition(graph, docs)
        registry, _ = profile_registry()
        with self.assertRaises(InvalidContract):
            check_accumulated_profiles(["stateless"], {"stateful"}, registry, {}, {}, member_kinds())

    def test_cp_composed_state_profiles_conflict_without_a_claim(self):
        # The pin that contradicts itself is never the same document: stateful_config selects
        # stateful, this one selects stateless, and each is valid alone. Only the review sees both,
        # and no component joins them, so no seam comparison would ever notice.
        stateless = contract("stateful_config")
        stateless["version"] = "1.0.1"
        stateless["profiles"] = ["stateless", "secure"]
        stateless["facets"]["state"] = {"mode": "stateless"}
        graph, docs = pinned({"Cfg": contract("stateful_config"), "Null": stateless})
        self.assertNotIn("profiles", graph)
        self.assertNotIn("stateless", set(contract("stateful_config")["profiles"]))
        with self.assertRaisesRegex(InvalidContract, "accumulates the state profiles stateful, stateless"):
            validate_composition(graph, docs)
        alone = validate_composition(*pinned({"Null": stateless}))
        self.assertEqual(alone["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(alone["profiles"], ["secure", "stateless"])

    def test_cp_claimed_streaming_profile_needs_a_stream_member(self):
        graph, docs = pinned({"Fleet": contract("fleet_events")}, profiles=["streaming"])
        with self.assertRaisesRegex(InvalidContract, "asserts the stream interaction kind"):
            validate_composition(graph, docs)
        graph, docs = pinned({"Speed": contract("embedded_speed"),
                             "Config": declaring_outcomes("stateful_config", "set_mode",
                                                          ["accepted", "succeeded", "failed"])},
                            profiles=["streaming"])
        self.assertEqual(validate_composition(graph, docs)["status"], "VALID_REVIEW_GRAPH")

    def test_cp_delivery_claim_needs_declared_outcome_semantics(self):
        # Fleet carries the delivery facet the claim needs; Config carries the outcome declaration,
        # so each case below exercises one refusal reason and nothing else.
        graph, docs = pinned({"Fleet": contract("fleet_events")}, profiles=["asynchronous"])
        with self.assertRaisesRegex(InvalidContract, "no pinned contract declares an outcome category"):
            validate_composition(graph, docs)
        terminal_only = declaring_outcomes("stateful_config", "set_mode", ["succeeded", "failed"])
        graph, docs = pinned({"Fleet": contract("fleet_events"), "Config": terminal_only},
                            profiles=["asynchronous"])
        with self.assertRaisesRegex(InvalidContract, "acceptance-phase outcome category"):
            validate_composition(graph, docs)
        accepted = declaring_outcomes("stateful_config", "set_mode", ["accepted", "succeeded", "failed"])
        graph, docs = pinned({"Fleet": contract("fleet_events"), "Config": accepted},
                            profiles=["asynchronous"])
        self.assertEqual(validate_composition(graph, docs)["status"], "VALID_REVIEW_GRAPH")

    def test_cp_pinned_profile_outside_the_registry_is_refused(self):
        registry, _ = profile_registry()
        with self.assertRaisesRegex(InvalidContract, "outside the registry: mystery"):
            check_registry_membership({"A": {"profiles": ["mystery"]}}, registry)
        self.assertIsNone(check_registry_membership({"A": {"profiles": [sorted(registry)[0]]}}, registry))

    def test_cp_profile_dialect_mismatch_is_refused(self):
        registry, registry_format = profile_registry()
        major = registry_format.rsplit("/", 1)[-1]
        self.assertEqual(check_dialect(registry_format, "oaif.composition/" + major + ".0.0",
                                      {"A": "oaif/" + major + ".0.0"}, "2.0.0"), major)
        with self.assertRaisesRegex(InvalidContract, "composition dialect"):
            check_dialect("oaif.profiles/9", "oaif.composition/2.0.0", {}, "2.0.0")
        with self.assertRaisesRegex(InvalidContract, "contracts.A.format"):
            check_dialect(registry_format, "oaif.composition/2.0.0", {"A": "oaif/1.4.0"}, "2.0.0")
        with self.assertRaisesRegex(InvalidContract, "reference checker version"):
            check_dialect(registry_format, "oaif.composition/2.0.0", {"A": "oaif/2.0.0"}, "1.9.9")
        for lookalike in ("example.com/dialect/2", "oaifxyz/2.0.0", "oaif-x/2.0.0", "OAIF/2.0.0",
                          "oaif./2.0.0"):
            with self.subTest(identity=lookalike), \
                 self.assertRaisesRegex(InvalidContract, "is not an OAIF identity"):
                check_dialect(registry_format, lookalike, {"A": "oaif/2.0.0"}, "2.0.0")
        with self.assertRaisesRegex(InvalidContract, "cannot read a dialect major version"):
            check_dialect(registry_format, "unversioned-dialect", {"A": "oaif/2.0.0"}, "2.0.0")

    def test_cp_schema_profile_enum_and_registry_stay_one_list(self):
        # The interface schema repeats the registry as an enum. The review resolves profiles only
        # through the registry, so the two declarations must not be allowed to differ silently.
        registry, _ = profile_registry()
        self.assertEqual(sorted(interface()["properties"]["profiles"]["items"]["enum"]), sorted(registry))
        for profile, entry in registry.items():
            with self.subTest(profile=profile):
                self.assertTrue(entry["required_facets"])
                self.assertEqual(entry["required_facets"], list(dict.fromkeys(entry["required_facets"])))


class FacetConflicts(unittest.TestCase):
    """Facet conflicts between composed contracts, checked at the component that joins them."""

    def test_cp_clock_domain_reused_with_two_kinds_is_refused(self):
        robot = contract("robot_observation")
        robot["facets"]["timing"]["clock"] = {"id": "local_mono", "kind": "utc"}
        graph, docs = pinned({"Speed": contract("embedded_speed"), "Robot": robot})
        with self.assertRaisesRegex(InvalidContract, "one identifier names one clock domain"):
            validate_composition(graph, docs)
        agreed = contract("robot_observation")
        agreed["facets"]["timing"]["clock"] = {"id": "local_mono", "kind": "monotonic"}
        self.assertEqual(validate_composition(*pinned({"Speed": contract("embedded_speed"),
                                                       "Robot": agreed}))["status"], "VALID_REVIEW_GRAPH")

    def test_cp_cross_domain_timing_seam_is_refused(self):
        graph, docs = chain("Speed", "Sim", contract("embedded_speed"), contract("simulator"))
        with self.assertRaisesRegex(InvalidContract, "not comparable without a declared remapping"):
            validate_composition(graph, docs)

    def test_cp_timing_class_cannot_be_strengthened_at_a_seam(self):
        weaker = contract("robot_observation")
        weaker["profiles"] = ["robotics", "streaming", "secure"]
        weaker["facets"]["timing"]["class"] = "best_effort"
        graph, docs = chain("Robot", "Speed", weaker, contract("embedded_speed"))
        with self.assertRaisesRegex(InvalidContract, "cannot strengthen a timing class"):
            validate_composition(graph, docs)

    def test_cp_hard_timing_over_intermittent_input_needs_local_fallback(self):
        graph, docs = chain("Iot", "Speed", contract("iot_offline"), contract("embedded_speed"))
        with self.assertRaisesRegex(InvalidContract,
                                    "requires the provider to refuse or enter an approved"):
            validate_composition(graph, docs)
        covered = contract("iot_offline")
        covered["facets"]["distribution"]["partition"] = "local_fallback"
        self.assertEqual(validate_composition(*chain("Iot", "Speed", covered,
                                                     contract("embedded_speed")))["status"],
                         "VALID_REVIEW_GRAPH")

    def test_cp_state_mode_conflict_across_a_seam_is_refused(self):
        stateless = contract("external_observation")
        stateless["facets"] = {"state": {"mode": "stateless"}}
        graph, docs = chain("Config", "Obs", contract("stateful_config"), stateless)
        with self.assertRaisesRegex(InvalidContract, "state-mode contradiction"):
            validate_composition(graph, docs)

    def test_cp_dynamic_discovery_may_not_feed_a_hard_seam(self):
        # contract.validate refuses dynamic discovery on a hard real-time contract. The escape the
        # document allows is to put that discovery outside the hard path in a separate contract, so
        # the review has to refuse the composition that puts it back on the path by wiring it in.
        discovered = contract("fleet_events")
        self.assertEqual(discovered["facets"]["distribution"]["discovery"], "startup")
        discovered["facets"]["distribution"]["discovery"] = "dynamic"
        graph, docs = chain("Fleet", "Speed", discovered, contract("embedded_speed"))
        self.assertEqual(validate(docs[0])["id"], discovered["id"])
        with self.assertRaisesRegex(InvalidContract,
                                    "rejects dynamic discovery on a hard real-time path"):
            validate_composition(graph, docs)
        self.assertEqual(validate_composition(*chain("Fleet", "Speed", contract("fleet_events"),
                                                     contract("embedded_speed")))["status"],
                         "VALID_REVIEW_GRAPH")


class TimingAndResource(unittest.TestCase):
    """OAIF2-012 and OAIF2-013: finite resource bounds, timing and clock domains."""

    def test_cp_freshness_is_declared_by_the_timing_facet(self):
        self.assertEqual(freshness_facet(), "timing")
        facets = interface()["$defs"]["facets"]["properties"]
        self.assertIn("freshness_ns", facets["timing"]["properties"])
        self.assertIn("freshness_ns", facets["timing"]["required"])
        self.assertNotIn("freshness_ns", facets["delivery"].get("properties", {}),
                         "the delivery facet now declares freshness as well, so the reviewer's "
                         "attribution and the document that names delivery must be reconciled")
        bullets = {line.split(":")[0].strip("* -"): line
                   for line in (ROOT / "specification" / "profiles.md").read_text(encoding="utf-8").splitlines()
                   if line.startswith("- **")}
        self.assertIn("freshness", bullets["timing"])
        self.assertNotIn("freshness", bullets["delivery"])

    def test_cp_freshness_may_not_widen_across_a_seam(self):
        looser = contract("embedded_speed")
        looser["version"] = "1.0.1"
        looser["facets"]["timing"]["freshness_ns"] = "90000000"
        graph, docs = chain("Speed", "Slow", contract("embedded_speed"), looser)
        with self.assertRaisesRegex(InvalidContract, r"facets\.timing\.freshness_ns:"):
            validate_composition(graph, docs)
        with self.assertRaisesRegex(InvalidContract, "belongs to the timing facet"):
            validate_composition(graph, docs)
        tighter = contract("embedded_speed")
        tighter["version"] = "1.0.2"
        tighter["facets"]["timing"]["freshness_ns"] = "5000000"
        self.assertEqual(validate_composition(*chain("Speed", "Fast", contract("embedded_speed"),
                                                     tighter))["status"], "VALID_REVIEW_GRAPH")

    def test_cp_payload_bound_may_not_shrink_across_a_seam(self):
        graph, docs = chain("Perception", "Speed", contract("ai_perception"), contract("embedded_speed"))
        with self.assertRaisesRegex(InvalidContract, r"facets\.resource\.max_payload_bytes:"):
            validate_composition(graph, docs)
        with self.assertRaisesRegex(InvalidContract, "cannot bound incoming data"):
            validate_composition(graph, docs)

    def test_cp_memory_budget_may_not_shrink_across_a_seam(self):
        # Payload is not the only finite resource a pin declares: the same component that accepts a
        # contract budgeting 4096 bytes cannot offer one budgeting less, whatever it declares about
        # individual payloads. The payload bound is held equal here so only the memory bound differs.
        narrower = contract("embedded_speed")
        narrower["version"] = "1.0.1"
        narrower["facets"]["resource"]["max_memory_bytes"] = 2048
        self.assertEqual(narrower["facets"]["resource"]["max_payload_bytes"],
                         contract("embedded_speed")["facets"]["resource"]["max_payload_bytes"])
        graph, docs = chain("Speed", "Tight", contract("embedded_speed"), narrower)
        with self.assertRaisesRegex(InvalidContract, r"facets\.resource\.max_memory_bytes:"):
            validate_composition(graph, docs)
        with self.assertRaisesRegex(InvalidContract, "budgets 2048 bytes of working memory"):
            validate_composition(graph, docs)
        wider = contract("embedded_speed")
        wider["version"] = "1.0.2"
        wider["facets"]["resource"]["max_memory_bytes"] = 8192
        self.assertEqual(validate_composition(*chain("Speed", "Roomy", contract("embedded_speed"),
                                                     wider))["status"], "VALID_REVIEW_GRAPH")

    def test_cp_resource_bound_is_a_declared_requirement_not_a_measurement(self):
        graph, docs = chain("Speed", "Perception", contract("embedded_speed"), contract("ai_perception"))
        result = validate_composition(graph, docs)
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")

    def test_cp_exact_forms_are_enforced_where_the_seam_compares_them(self):
        classes, freshness = timing_class_order(), freshness_facet()
        incoming = {"In": {"facets": {"timing": {"class": "soft", "clock": {"id": "bench", "kind": "monotonic"},
                                                 "freshness_ns": "1000000"},
                                      "resource": {"max_payload_bytes": 16}}}}
        outgoing = {"Out": {"facets": {"timing": {"class": "soft", "clock": {"id": "bench", "kind": "monotonic"},
                                                  "freshness_ns": "1000000"},
                                       "resource": {"max_payload_bytes": 16}}}}
        self.assertIsNone(check_seam("Bridge", ["In"], ["Out"], dict(incoming, **outgoing),
                                    classes, freshness))
        padded = copy.deepcopy(outgoing)
        padded["Out"]["facets"]["timing"]["freshness_ns"] = "0900000"
        with self.assertRaisesRegex(InvalidContract, "canonical digit string"):
            check_seam("Bridge", ["In"], ["Out"], dict(incoming, **padded), classes, freshness)
        textual = copy.deepcopy(outgoing)
        textual["Out"]["facets"]["resource"]["max_payload_bytes"] = "16"
        with self.assertRaisesRegex(InvalidContract, "positive integer"):
            check_seam("Bridge", ["In"], ["Out"], dict(incoming, **textual), classes, freshness)
        # A declaration that drops the compared field must stop the review; silently reading
        # nothing would report a seam the reviewer never actually compared.
        omitted = copy.deepcopy(outgoing)
        del omitted["Out"]["facets"]["timing"]["freshness_ns"]
        with self.assertRaisesRegex(InvalidContract, r"facets\.timing\.freshness_ns"):
            check_seam("Bridge", ["In"], ["Out"], dict(incoming, **omitted), classes, freshness)


class OutcomeSet(unittest.TestCase):
    """OAIF2-011: the review refuses outcomes outside the closed set, per field and reason."""

    def test_oc_outcome_vocabulary_is_imported_not_restated(self):
        self.assertIs(composition.CATEGORIES, outcome.CATEGORIES)
        self.assertIs(composition.ACCEPTANCE, outcome.ACCEPTANCE)
        stray = sorted(name for name in outcome.CATEGORIES if name in literals(COMPOSITION_SOURCE))
        self.assertEqual(stray, [], "composition.py restates outcome name(s): " + ", ".join(stray))

    def test_oc_closed_set_equals_the_interface_schema_enum(self):
        enum = interface()["$defs"]["outcome"]["enum"]
        self.assertEqual(list(outcome.CATEGORIES), enum)
        self.assertEqual(len(enum), 12)
        self.assertEqual(len(set(enum)), len(enum))

    def test_oc_outcome_outside_the_closed_set_is_refused_at_the_pin(self):
        with self.assertRaisesRegex(InvalidContract, "contracts.A.members.read.outcomes") as caught:
            check_contract_outcomes("A", {"members": {"read": {"kind": "property",
                                                               "outcomes": ["mysterious"]}}})
        self.assertIn("the closed set is", str(caught.exception))
        self.assertIn(", ".join(outcome.CATEGORIES), str(caught.exception))

    def test_oc_phase_tuples_are_projections_of_one_map(self):
        # oaif/outcome.py assigns each category a phase once; the tuples are projections, so a
        # phase cannot be stated twice and then disagree with itself.
        phases, categories = outcome.PHASES, outcome.CATEGORIES
        self.assertEqual(outcome.ACCEPTANCE, tuple(c for c in categories if phases.get(c) == "acceptance"))
        self.assertEqual(outcome.COMPLETION, tuple(c for c in categories if phases.get(c) == "completion"))
        self.assertEqual(outcome.UNPHASED, tuple(c for c in categories if c not in phases))
        self.assertTrue(outcome.UNPHASED, "every category gained a phase, so the unphased rule is dead")
        self.assertEqual(len(set(outcome.ACCEPTANCE) | set(outcome.COMPLETION) | set(outcome.UNPHASED)),
                         len(categories))
        self.assertEqual(set(phases) <= set(categories), True,
                         "the phase map names a category the closed set does not declare")
        for phase in outcome.PHASE_NAMES:
            for category in categories:
                with self.subTest(category=category, phase=phase):
                    self.assertEqual(outcome.reported_at(category, phase),
                                     phase_of_meaning(category) in (None, phase))

    def test_oc_outcome_kinds_are_read_from_the_member_variants(self):
        # The set of kinds that may declare outcomes is the shape of schemas/interface.schema.json,
        # not a list this reviewer repeats.
        variants = interface()["$defs"]["member"]["oneOf"]
        declaring = tuple(sorted(v["properties"]["kind"]["const"] for v in variants
                                 if "outcomes" in v.get("properties", {})))
        other = tuple(sorted(v["properties"]["kind"]["const"] for v in variants
                             if "outcomes" not in v.get("properties", {})))
        self.assertEqual(outcome.OUTCOME_KINDS, declaring)
        self.assertTrue(declaring and other, "the member variants no longer split into kinds that "
                                           "declare outcomes and kinds that do not")
        self.assertEqual(set(declaring) | set(other), set(composition.member_kinds()))
        # An empty mapping, not None: the function is documented and consumed as
        # member -> declared categories, and a contract whose members cannot declare
        # outcomes simply declares none.
        self.assertEqual(composition.check_contract_outcomes("A", {"members": {
            "note": {"kind": other[0]}}}), {})

    def test_oc_outcome_declaration_classes_get_distinct_reasons(self):
        cases = [
            ({"kind": "property", "outcomes": []}, "empty outcome declaration"),
            ({"kind": "property", "outcomes": "succeeded"}, "must be a non-empty list"),
            ({"kind": "property", "outcomes": ["succeeded", "succeeded"]}, "duplicate outcome category"),
            ({"kind": "property", "outcomes": [None]}, "an outcome category is required"),
            ({"kind": "property", "outcomes": [7]}, "outcome category must be a string"),
            ({"kind": "property", "outcomes": ["accepted", "rejected"]}, "must include a terminal category"),
            ({"kind": "event", "outcomes": ["succeeded"]}, "declare no outcome categories"),
        ]
        for member, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(InvalidContract, reason):
                check_contract_outcomes("A", {"members": {"read": member}})
        reported = check_contract_outcomes("A", {"members": {"read": {"kind": "property",
                                                                     "outcomes": ["succeeded"]},
                                                             "note": {"kind": "event"}}})
        self.assertEqual(reported, {"read": ("succeeded",)})

    def test_oc_pinned_contract_without_outcome_declarations_still_reviews(self):
        graph, docs = pinned({"Speed": contract("embedded_speed")})
        self.assertEqual(validate_composition(graph, docs)["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(check_contract_outcomes("Speed", contract("embedded_speed")), {})
        with self.assertRaisesRegex(InvalidContract, "must declare members"):
            check_contract_outcomes("A", {})


if __name__ == "__main__":
    unittest.main()
