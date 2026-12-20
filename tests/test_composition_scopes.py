"""OAIF-001/OAIF-003: subsystem scopes, scoped state discipline and obligation attribution.

These cases exercise ``oaif/composition_scopes.py`` through ``validate_composition`` and, for the
rows and ranks the graph cannot reach alone, through the module's own public functions. Every case
is a declaration-only review: nothing here asserts runtime behaviour, deployment eligibility or
qualification, and the checker's own report keeps those NOT_ASSESSED. Vocabulary (state modes,
isolation levels, profile names, registry conflicts) is read from the schemas and the profile
registry at test time, so this file never restates a list it expects the code to derive.

One brief item has no counterpart in the code, and this file does not pretend otherwise: a scope
that names a subsystem absent from the graph is not refused because no authored scope exists to
refuse -- subsystem identifiers are derived from the component roles (test_cs_scope_labels_are_derived_not_authored).
The nearest real refusal is the flow model resolving a contract or member the pins do not declare,
which tests/test_composition_flows.py pins.
"""
import copy
import inspect
import json
import unittest

from oaif.composition import (accumulate_obligations, check_accumulated_profiles, freshness_facet,
                              member_kinds, profile_registry, state_modes, timing_class_order,
                              validate_composition)
from oaif.composition_scopes import (attribute_obligations, check_attribution, check_scoped_state,
                                     component_roles, facet_group, isolates, isolation_levels,
                                     joined_pairs, registry_conflicts, registry_state_profiles,
                                     seam_inventory, scope_members, state_coexistence,
                                     subsystem_scopes, subsystem_state)
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema
from oaif.outcome import ACCEPTANCE

EX = ROOT / "examples"
COMPOSITION_FORMAT = read_local_schema("composition.schema.json")["properties"]["format"]["const"]


def contract(name):
    """One checked-in contract example, freshly loaded and unmutated."""
    return load(EX / (name + ".yaml"))


def stateless_twin():
    """external_observation, which declares no facets, given the stateless discipline explicitly."""
    document = contract("external_observation")
    document["facets"] = {"state": {"mode": "stateless"}}
    return document


def review(alias_to_doc, components, connections, profiles=None, description=None):
    """Build a composition whose pins are exactly the supplied documents."""
    pins = {alias: {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}
            for alias, doc in alias_to_doc.items()}
    document = {"format": COMPOSITION_FORMAT, "id": "org.example.composition_review",
                "version": "1.0.0",
                "description": description or "Synthetic review graph; no runtime or approval claim.",
                "contracts": pins, "components": components, "connections": connections}
    if profiles is not None:
        document["profiles"] = profiles
    return document, list(alias_to_doc.values())


def disjoint_graph(profiles=None, description=None):
    """Cfg (stateful) and Null (stateless) in two subsystems no component joins.

    Providers and consumers are separate nodes; no component plays both, so no seam exists and the
    only partition input is the join relation itself.
    """
    return review({"Cfg": contract("stateful_config"), "Null": stateless_twin()},
                  {"Pub": {"provides": ["Cfg"], "requires": []},
                   "Pub2": {"provides": ["Null"], "requires": []},
                   "Side1": {"provides": [], "requires": ["Cfg"]},
                   "Side2": {"provides": [], "requires": ["Null"]}},
                  [{"provider": "Pub", "consumer": "Side1", "contract": "Cfg"},
                   {"provider": "Pub2", "consumer": "Side2", "contract": "Null"}],
                  profiles, description)


def joined_graph():
    """The same two pins with one component consuming both, which assembles them into one subsystem."""
    return review({"Cfg": contract("stateful_config"), "Null": stateless_twin()},
                  {"Pub": {"provides": ["Cfg"], "requires": []},
                   "Pub2": {"provides": ["Null"], "requires": []},
                   "Hub": {"provides": [], "requires": ["Cfg", "Null"]}},
                  [{"provider": "Pub", "consumer": "Hub", "contract": "Cfg"},
                   {"provider": "Pub2", "consumer": "Hub", "contract": "Null"}])


class ScopedState(unittest.TestCase):
    """Where a declared state discipline binds: inside a subsystem it contradicts, across two it coexists."""

    def test_cs_disjoint_subsystems_keep_their_own_disciplines(self):
        graph, docs = disjoint_graph()
        result = validate_composition(graph, docs)
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(result["subsystems"]["assignment"],
                         {"Cfg": "subsystem_1", "Null": "subsystem_2"})
        coexistence = result["subsystems"]["coexistence"]
        self.assertTrue(coexistence["coexisting"])
        self.assertEqual(coexistence["disciplines"], sorted(state_modes()))
        # review_wide is the report's own refusal to read this as the pre-OAIF-001 single discipline.
        self.assertIs(coexistence["review_wide"], False)
        rows = {row["scope"]: row for row in result["subsystems"]["state"]}
        self.assertEqual(rows["subsystem_1"]["declared"], ["stateful"])
        self.assertEqual(rows["subsystem_2"]["declared"], ["stateless"])
        self.assertEqual(rows["subsystem_1"]["contracts"], ["Cfg"])
        self.assertEqual(rows["subsystem_2"]["contracts"], ["Null"])

    def test_cs_component_joining_two_disciplines_is_refused(self):
        graph, docs = joined_graph()
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        message = str(caught.exception)
        self.assertTrue(message.startswith("facets.state.mode:"), message)
        self.assertIn("subsystem subsystem_1 declares the state modes 'stateful', 'stateless'", message)
        self.assertIn("profiles.md:48 rejects a state-mode contradiction", message)
        self.assertIn("handled together inside one subsystem", message)

    def test_cs_claimed_mode_binds_every_subsystem_and_names_the_contradicted_one(self):
        # A profile the composition names for itself is the review's own claim, so it binds every
        # subsystem it draws; a subsystem that declares the other discipline contradicts inside itself.
        graph, docs = disjoint_graph(profiles=["stateful"])
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        message = str(caught.exception)
        self.assertIn("the composition claims the state profile(s) pinning mode stateful "
                      "while subsystem subsystem_2 declares 'stateless'", message)
        self.assertIn("binds every subsystem", message)
        graph, docs = disjoint_graph(profiles=["stateless"])
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        # The other direction still binds per subsystem; here the contradicted subsystem accumulates
        # both registry profiles inside itself (its pin selects stateful, the claim adds stateless).
        message = str(caught.exception)
        self.assertTrue(message.startswith("profiles:"), message)
        self.assertIn("subsystem subsystem_1 accumulates the state profiles stateful, stateless",
                      message)
        # Positive direction: a claim the subsystem it binds answers passes.
        graph, docs = review({"Cfg": contract("stateful_config")},
                             {"Pub": {"provides": ["Cfg"], "requires": []},
                              "Observer": {"provides": [], "requires": ["Cfg"]}},
                             [{"provider": "Pub", "consumer": "Observer", "contract": "Cfg"}],
                             profiles=["stateful"])
        self.assertEqual(validate_composition(graph, docs)["status"], "VALID_REVIEW_GRAPH")

    def test_cs_mode_outside_the_schema_vocabulary_stops_the_review(self):
        modes = state_modes()
        self.assertIn("stateful", modes)
        self.assertIn("stateless", modes)
        with self.assertRaisesRegex(InvalidContract, "declares state mode 'quantum'"):
            subsystem_state({"A": {"facets": {"state": {"mode": "quantum"}}}},
                            {"A": "subsystem_1"}, modes, {}, ())
        # The declared row of a vocabulary-conforming pin states the mode and the declaring alias.
        rows = subsystem_state({"A": contract("stateful_config")}, {"A": "subsystem_1"},
                               modes, {}, ())
        self.assertEqual(rows[0]["declared"], ["stateful"])
        self.assertEqual(rows[0]["declared_by"], {"A": "stateful"})

    def test_cs_no_scopes_argument_keeps_the_refusal_review_wide(self):
        # A caller that supplies no scopes gets every pin in one subsystem: the coexistence this
        # module reports for a split graph must not be reachable by forgetting to say which pins meet.
        pinned = {"Cfg": contract("stateful_config"), "Null": stateless_twin()}
        classes, freshness = timing_class_order(), freshness_facet()
        with self.assertRaisesRegex(InvalidContract, "declares the state modes"):
            accumulate_obligations(pinned, classes, freshness)
        registry, _ = profile_registry()
        with self.assertRaisesRegex(InvalidContract,
                                    "accumulates the state profiles stateful, stateless"):
            check_accumulated_profiles([], {"stateful", "stateless"}, registry, {}, {},
                                       member_kinds(), classes, None)
        # The same names with scopes supplied are coexistence: the refusal follows the join, not the
        # document set.
        scoped = {"A": "subsystem_1", "B": "subsystem_2"}
        self.assertIsNone(check_accumulated_profiles(
            [], {"stateful", "stateless"}, registry,
            {"A": contract("stateful_config"), "B": stateless_twin()}, {},
            member_kinds(), classes, scoped))

    def test_cs_registry_conflict_and_claim_rules_are_per_subsystem(self):
        base = {"scope": "subsystem_1", "contracts": ["A", "B"], "declared_by": {},
                "declared": [], "profiles": [], "conflicting": [], "profile_modes": [],
                "claim_modes": [], "omitted_by": ["A", "B"]}
        self.assertIsNone(check_scoped_state([dict(base)]))
        conflicting = dict(base, conflicting=["stateful", "stateless"],
                           profiles=["stateful", "stateless"])
        with self.assertRaisesRegex(InvalidContract,
                                    "subsystem subsystem_1 accumulates the state profiles "
                                    "stateful, stateless"):
            check_scoped_state([conflicting])
        # Two modes pinned with no registry-declared conflict: the reviewer refuses rather than
        # accumulate disciplines whose incompatibility the registry stopped stating.
        unranked = dict(base, profiles=["alpha", "beta"], profile_modes=["stateful", "stateless"])
        with self.assertRaisesRegex(InvalidContract, "declares no conflict between them"):
            check_scoped_state([unranked])
        # A second, coherent subsystem is not refused because of the first row's contradiction:
        # every message names its own scope.
        rows = [conflicting, dict(base, scope="subsystem_2")]
        with self.assertRaises(InvalidContract) as caught:
            check_scoped_state(rows)
        self.assertIn("subsystem subsystem_1", str(caught.exception))
        self.assertNotIn("subsystem subsystem_2 accumulates", str(caught.exception))

    def test_cs_registry_rows_are_read_without_being_restated(self):
        registry, _ = profile_registry()
        profiles_by_mode = registry_state_profiles(registry)
        self.assertEqual(profiles_by_mode,
                         {name: entry["state_mode"] for name, entry in registry.items()
                          if entry.get("state_mode")})
        self.assertTrue(profiles_by_mode, "no registry profile pins a state mode")
        for mode in profiles_by_mode.values():
            self.assertIn(mode, state_modes())
        conflicts = registry_conflicts(registry)
        self.assertEqual(conflicts, {name: tuple(entry["conflicts_with"])
                                     for name, entry in registry.items()
                                     if entry.get("conflicts_with")})
        for profile, opposed in conflicts.items():
            for other in opposed:
                with self.subTest(profile=profile, conflicts_with=other):
                    self.assertIn(other, profiles_by_mode)
                    self.assertNotEqual(profiles_by_mode[profile], profiles_by_mode[other],
                                        "a conflict row joins two profiles pinning one mode")

    def test_cs_state_coexistence_report_names_its_own_contracts(self):
        rows = subsystem_state({"A": contract("stateful_config"), "B": stateless_twin()},
                               {"A": "subsystem_1", "B": "subsystem_2"}, state_modes(), {}, ())
        report = state_coexistence(rows)
        self.assertTrue(report["coexisting"])
        self.assertIs(report["review_wide"], False)
        self.assertEqual([entry["scope"] for entry in report["per_subsystem"]],
                         ["subsystem_1", "subsystem_2"])
        self.assertEqual(report["per_subsystem"][0]["contracts"], ["A"])
        self.assertIn("profiles.md:52", report["reason"])
        single = subsystem_state({"A": contract("stateful_config")}, {"A": "subsystem_1"},
                                 state_modes(), {}, ())
        self.assertFalse(state_coexistence(single)["coexisting"])

    def test_cs_scope_labels_are_derived_not_authored(self):
        # Nothing in a review may name a subsystem: an authored scope referencing a subsystem the
        # graph does not assemble is therefore not a refusal but an input that does not exist. The
        # report's labels are exactly the derived partition, and a bogus label written into the
        # composition text appears nowhere in the result.
        graph, docs = disjoint_graph(description="Mentions subsystem_9 and subsystem_42; neither "
                                                 "is a label the checker may accept.")
        result = validate_composition(graph, docs)
        derived = set(result["subsystems"]["assignment"].values())
        self.assertEqual(derived, {"subsystem_1", "subsystem_2"})
        self.assertEqual({row["scope"] for row in result["subsystems"]["state"]}, derived)
        self.assertEqual(set(result["subsystems"]["coexistence"]["per_subsystem"][0]["contracts"]),
                         {"Cfg"})
        serialised = json.dumps(result, sort_keys=True)
        self.assertNotIn("subsystem_9", serialised)
        self.assertNotIn("subsystem_42", serialised)
        parameters = list(inspect.signature(validate_composition).parameters)
        self.assertEqual(parameters, ["composition", "contracts", "model"])


class Partition(unittest.TestCase):
    """How the graph assembles subsystems: joins, role pairs, isolation ranks and seam names."""

    def test_cs_joined_pairs_carry_every_role_pair_of_a_component(self):
        pairs = joined_pairs({"Hub": {"provides": [], "requires": ["A", "B"]}}, ("A", "B", "C"))
        self.assertEqual(pairs, {frozenset({"A", "B"})})
        provider = joined_pairs({"Hub": {"provides": ["A", "B"], "requires": []}}, ("A", "B"))
        self.assertEqual(provider, {frozenset({"A", "B"})})
        disjoint = joined_pairs({"P1": {"provides": ["A"], "requires": []},
                                 "P2": {"provides": ["B"], "requires": []}}, ("A", "B"))
        self.assertEqual(disjoint, set())
        self.assertEqual(component_roles({"Hub": {"provides": ["A"], "requires": ["B", "A"]}}),
                         {"Hub": ({"A"}, {"A", "B"})})

    def test_cs_separated_pairs_keep_a_join_from_merging_subsystems(self):
        components = {"Hub": {"provides": [], "requires": ["A", "B"]}}
        merged = subsystem_scopes(components, ("A", "B"))
        self.assertEqual(len(set(merged.values())), 1)
        split = subsystem_scopes(components, ("A", "B"), separated={frozenset({"A", "B"})})
        self.assertEqual(split, {"A": "subsystem_1", "B": "subsystem_2"})
        self.assertEqual(scope_members(split), {"subsystem_1": ["A"], "subsystem_2": ["B"]})

    def test_cs_isolation_ranking_is_read_from_the_interface_schema(self):
        declared = tuple(read_local_schema("interface.schema.json")["$defs"]["facets"]
                         ["properties"]["adaptation"]["properties"]["isolation"]["enum"])
        self.assertEqual(isolation_levels(), declared)
        self.assertEqual(list(declared), ["none", "shared", "process", "partition"],
                         "the interface schema reordered isolation; a shared address space must "
                         "stay below the separating threshold, not above it")
        self.assertFalse(isolates("none", "x"))
        self.assertFalse(isolates("shared", "x"))
        self.assertTrue(isolates("process", "x"))
        self.assertTrue(isolates("partition", "x"))
        with self.assertRaisesRegex(InvalidContract, "isolation level 'quantum' is not one"):
            isolates("quantum", "x")

    def test_cs_seam_inventory_names_only_directional_seams(self):
        seams = seam_inventory({"Provider": {"provides": ["A"], "requires": []},
                                "Consumer": {"provides": [], "requires": ["B"]},
                                "Bridge": {"provides": ["B"], "requires": ["A"]},
                                "Empty": {"provides": [], "requires": []}}, ("A", "B"))
        self.assertEqual(seams, [{"seam": "components.Bridge.A>B", "component": "Bridge",
                                  "from": "A", "to": "B"}])
        both_in = seam_inventory({"Hub": {"provides": [], "requires": ["A", "B"]}}, ("A", "B"))
        self.assertEqual(both_in, [], "two inputs of one component are a join, not a seam")


class Attribution(unittest.TestCase):
    """OAIF-003: a claimed obligation is discharged where the claim binds, not somewhere in the review."""

    def test_cs_attribution_refuses_in_the_subsystem_that_lacks_evidence(self):
        graph, docs = disjoint_graph(profiles=["secure"])
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        message = str(caught.exception)
        self.assertTrue(message.startswith("profiles.secure.subsystem_2:"), message)
        self.assertIn("secure requires facet(s) trust", message)
        self.assertIn("no contract of subsystem subsystem_2 declares one, "
                      "and Cfg elsewhere in the review does", message)
        self.assertIn("profiles.md:52", message)
        # Positive direction: the same claim inside the subsystem that declares the facet discharges.
        graph, docs = review({"Cfg": contract("stateful_config")},
                             {"Pub": {"provides": ["Cfg"], "requires": []},
                              "Observer": {"provides": [], "requires": ["Cfg"]}},
                             [{"provider": "Pub", "consumer": "Observer", "contract": "Cfg"}],
                             profiles=["secure"])
        result = validate_composition(graph, docs)
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        rows = [row for row in result["attribution"] if row["profile"] == "secure"]
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(obligation=row["obligation"]):
                self.assertEqual(row["status"], "DISCHARGED")
                self.assertEqual(row["scope"], "subsystem_1")
                self.assertEqual(row["discharged_by"], ["Cfg"])

    def test_cs_outcome_claim_is_discharged_per_subsystem(self):
        # Fleet supplies the delivery facet in one subsystem; a twin of stateful_config supplies the
        # delivery facet and the acceptance outcome in the other. The review-wide floor passes
        # because some pin declares both, and the attribution refuses the subsystem where the claim
        # has no evidence -- which is exactly what a review-wide union would hide.
        fleet = contract("fleet_events")
        twin = contract("stateful_config")
        twin["version"] = "1.0.1"
        twin["profiles"] = ["stateful", "secure", "asynchronous"]
        twin["facets"]["delivery"] = dict(fleet["facets"]["delivery"])
        twin["members"]["set_mode"]["outcomes"] = ["accepted", "succeeded"]
        graph, docs = review({"Fleet": fleet, "Twin": twin},
                             {"P1": {"provides": ["Fleet"], "requires": []},
                              "P2": {"provides": ["Twin"], "requires": []},
                              "S1": {"provides": [], "requires": ["Fleet"]},
                              "S2": {"provides": [], "requires": ["Twin"]}},
                             [{"provider": "P1", "consumer": "S1", "contract": "Fleet"},
                              {"provider": "P2", "consumer": "S2", "contract": "Twin"}],
                             profiles=["asynchronous"])
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        message = str(caught.exception)
        self.assertTrue(message.startswith("profiles.asynchronous.subsystem_1:"), message)
        self.assertIn("subsystem subsystem_1 declares no acceptance-phase outcome category", message)
        self.assertIn("profiles.md:13 makes outcome semantics an observable part", message)
        self.assertIn("do not reach it", message)
        # Positive direction: one component that consumes both assembles one subsystem where the
        # same claim finds its evidence.
        graph, docs = review({"Fleet": fleet, "Twin": twin},
                             {"P1": {"provides": ["Fleet"], "requires": []},
                              "P2": {"provides": ["Twin"], "requires": []},
                              "Sink": {"provides": [], "requires": ["Fleet", "Twin"]}},
                             [{"provider": "P1", "consumer": "Sink", "contract": "Fleet"},
                              {"provider": "P2", "consumer": "Sink", "contract": "Twin"}],
                             profiles=["asynchronous"])
        result = validate_composition(graph, docs)
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        outcome_rows = [row for row in result["attribution"]
                        if row["obligation"] == "outcome_semantics"]
        self.assertTrue(outcome_rows)
        for row in outcome_rows:
            self.assertEqual(row["status"], "DISCHARGED")
            self.assertEqual(row["discharged_by"], ["Twin.set_mode"])

    def test_cs_undischarged_rows_are_refused_at_their_own_path_or_scope(self):
        scopes = {"A": "subsystem_1", "B": "subsystem_2"}
        pinned = {"A": {"facets": {"trust": {}}}, "B": {"facets": {}}}
        registry = {"secure": {"required_facets": ["trust"], "state_mode": None,
                               "conflicts_with": []}}
        rows = [{"profile": "secure", "obligation": "facet:trust", "scope": "subsystem_2",
                 "contracts": ["B"], "discharged_by": [], "status": "UNDISCHARGED",
                 "reason": "requires facet(s) trust; no contract of subsystem subsystem_2 does"}]
        with self.assertRaises(InvalidContract) as caught:
            check_attribution(rows)
        self.assertTrue(str(caught.exception).startswith("profiles.secure.subsystem_2:"))
        discharged = [dict(row, status="DISCHARGED") for row in rows]
        self.assertIsNone(check_attribution(discharged))
        # attribute_obligations rows a reviewer can act on: one row per (profile, obligation, scope).
        produced = attribute_rows(["secure"], scopes, pinned, registry)
        facet_rows = [row for row in produced if row["obligation"] == "facet:trust"]
        self.assertEqual([row["scope"] for row in facet_rows], ["subsystem_1", "subsystem_2"])
        self.assertEqual(facet_rows[0]["status"], "DISCHARGED")
        self.assertEqual(facet_rows[1]["status"], "UNDISCHARGED")


def attribute_rows(claiming, scopes, pinned, registry):
    return attribute_obligations(claiming, scopes, pinned, {}, registry, ACCEPTANCE,
                                 {profile: None for profile in claiming})


class Honesty(unittest.TestCase):
    """The report says what it measured and cites the layer that says it."""

    def test_cs_facet_group_absent_reads_as_the_empty_mapping(self):
        self.assertEqual(facet_group({}, "state"), {})
        self.assertEqual(facet_group({"facets": None}, "state"), {})
        self.assertEqual(facet_group({"facets": {"state": "not-a-mapping"}}, "state"), {})
        self.assertEqual(facet_group(contract("stateful_config"), "state")["mode"], "stateful")
        self.assertEqual(facet_group(contract("stateful_config"), "nonexistent"), {})

    def test_cs_document_citation_names_the_review_graph_layer(self):
        # The composition layer row of architecture.md is the sentence that keeps the review graph
        # free of implicit topology; the interaction-kinds paragraph three lines further down does
        # not. This gate exists because both modules cited the wrong one.
        lines = (ROOT / "specification" / "architecture.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("Offline graph of exact contract pins", lines[20])
        self.assertIn("Live deployment", lines[20])
        for module in ("composition_scopes.py", "composition_flows.py", "composition.py"):
            source = (ROOT / "oaif" / module).read_text(encoding="utf-8")
            self.assertNotIn("architecture.md:36", source,
                             f"oaif/{module} cites the interaction-kinds paragraph for a "
                             "review-graph claim")
        for module in ("composition_scopes.py", "composition_flows.py"):
            source = (ROOT / "oaif" / module).read_text(encoding="utf-8")
            self.assertIn("architecture.md:21", source,
                          f"oaif/{module} no longer cites the layer row that owns the claim")


if __name__ == "__main__":
    unittest.main()
