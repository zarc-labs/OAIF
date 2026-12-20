"""OAIF-002: the member-level flow model -- sections, endpoints, crossings, paths and the CLI route.

Every case is a declaration-only review; nothing here asserts runtime behaviour or deployment
authority, and the checker's own report keeps those NOT_ASSESSED. The unit cases drive the public
functions of ``oaif/composition_flows.py`` over synthetic pins so each refusal is asserted on its
reason tokens and vocabulary (identifiers, facet groups, isolation levels) is read from the schemas
at test time; the review cases drive ``validate_composition`` and the in-process CLI so the model is
shown to change real outcomes. One honest absence: the flow model has no cycle rule -- dependencies
may form a directed cycle and stay shape-valid (test_cf_dependency_cycles_are_beyond_this_models_rules);
ordering discipline exists only as path contiguity and the self-flow refusal.
"""
import copy
import contextlib
import io
import json
import os
import tempfile
import unittest

from oaif import __main__ as cli
from oaif.composition import profile_registry, state_modes, validate_composition
from oaif.composition_flows import (MODEL_SECTIONS, boundary_rows, check_flow_claims, check_model,
                                     check_state_crossings, facet_groups, flow_name_pattern, flow_rows,
                                     path_rows, path_scopes, separated_pairs, transformation_rows,
                                     unresolved_flow)
from oaif.composition_scopes import isolation_levels
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema
from oaif.outcome import ACCEPTANCE

EX = ROOT / "examples"
COMPOSITION_FORMAT = read_local_schema("composition.schema.json")["properties"]["format"]["const"]

# Synthetic pins for the unit calls: the member-level rules read ``members`` and ``facets`` only.
UP = {"Cfg": {"members": {"set_mode": {}, "current": {}},
              "facets": {"state": {"mode": "stateful"}}},
      "Null": {"members": {"observation": {}},
               "facets": {"state": {"mode": "stateless"}}}}
# Hub consumes both ends without providing either: the dependency is carried by the component that
# plays both ends, yet no contract seam is drawn -- exactly the shape the flow model adds on top of
# the review graph.
UP_COMPONENTS = {"Pub": {"provides": ["Cfg"], "requires": []},
                 "Hub": {"provides": [], "requires": ["Cfg", "Null"]}}
UP_SCOPES = {"Cfg": "subsystem_1", "Null": "subsystem_2"}
UP_SEAMS = [{"seam": "components.Hub.Cfg>Null", "component": "Hub", "from": "Cfg", "to": "Null"}]

MODEL = {
    "dependencies": [{"id": "Flow1", "from": {"contract": "Cfg", "member": "set_mode"},
                      "to": {"contract": "Null", "member": "observation"},
                      "via": "Hub", "boundary": "Sep1", "transformations": ["Carry1"]}],
    "transformations": [{"id": "Carry1", "contract": "Cfg", "member": "set_mode", "facet": "state",
                         "fields": ["mode"],
                         "effect": "Projects the applied configuration into read-only snapshots."}],
    "boundaries": [{"id": "Sep1", "component": "Hub", "isolation": "process",
                    "separates": ["Flow1"]}],
    "paths": [{"id": "Path1", "steps": ["Flow1"], "obligations": ["state", "delivery"]}],
}


def mutated(section, index, **changes):
    """The reference model with one entry edited, or (for deletes_) a key removed."""
    model = copy.deepcopy(MODEL)
    entry = model[section][index]
    for key, value in changes.items():
        if value is _DROP:
            del entry[key]
        else:
            entry[key] = value
    return model


class _Drop:
    pass


_DROP = _Drop()


def normalized(model=None, pinned=None, components=None):
    return check_model(copy.deepcopy(MODEL if model is None else model),
                       copy.deepcopy(UP if pinned is None else pinned),
                       copy.deepcopy(UP_COMPONENTS if components is None else components))


# The minimal shape-valid model: one dependency, no boundary stated.
PLAIN = {"dependencies": [{"id": "Flow1", "from": {"contract": "Cfg", "member": "set_mode"},
                           "to": {"contract": "Null", "member": "observation"},
                           "via": "Hub", "transformations": []}]}


def contract(name):
    return load(EX / (name + ".yaml"))


def stateless_twin():
    document = contract("external_observation")
    document["facets"] = {"state": {"mode": "stateless"}}
    return document


def review(alias_to_doc, components, connections):
    pins = {alias: {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}
            for alias, doc in alias_to_doc.items()}
    graph = {"format": COMPOSITION_FORMAT, "id": "org.example.composition_review",
             "version": "1.0.0",
             "description": "Synthetic review graph; no runtime or approval claim.",
             "contracts": pins, "components": components, "connections": connections}
    return graph, list(alias_to_doc.values())


def refused(label, model=None, pinned=None, components=None):
    """The refusal text for a flow-model mutation that must not pass the shape gate."""
    try:
        normalized(model, pinned, components)
    except InvalidContract as caught:
        return str(caught)
    raise AssertionError(label + ": expected an InvalidContract refusal, got none")


def state_refused(label, model):
    try:
        rows = check_state_crossings(normalized(model), UP, tuple(state_modes()))
    except InvalidContract as caught:
        return str(caught)
    raise AssertionError(label + ": expected a crossing refusal, got rows " + repr(rows))


class Shape(unittest.TestCase):
    """The closed sections, the entry key sets and the identifier production."""

    def test_cf_model_is_a_separate_document_by_schema(self):
        schema = read_local_schema("composition.schema.json")
        self.assertIs(schema["additionalProperties"], False)
        self.assertNotIn("model", schema["properties"])
        self.assertEqual(flow_name_pattern(), schema["$defs"]["name"]["pattern"])

    def test_cf_sections_and_entry_keys_are_closed(self):
        norm = normalized()
        self.assertEqual(sorted(norm), sorted(MODEL_SECTIONS))
        dependency = norm["dependencies"]["Flow1"]
        self.assertEqual(dependency["source"], ("Cfg", "set_mode"))
        self.assertEqual(dependency["sink"], ("Null", "observation"))
        self.assertEqual(dependency["cited"], ["Carry1"])
        self.assertEqual(dependency["boundary_id"], "Sep1")
        # ``boundary`` is the one optional key: an entry that omits it normalises to no boundary
        # instead of raising KeyError out of the reviewer.
        boundaryless = normalized(PLAIN)
        self.assertIsNone(boundaryless["dependencies"]["Flow1"]["boundary_id"])
        self.assertIn("model: declares section(s) 'aliases'; this reviewer reads "
                      + ", ".join(MODEL_SECTIONS), refused("unknown section",
                                                           dict(copy.deepcopy(MODEL), aliases=[])))
        self.assertIn("a flow model dependency states only id, from, to, via, boundary, "
                      "transformations",
                      refused("unknown key", mutated("dependencies", 0, alias="Cfg")))
        message = refused("missing key", mutated("dependencies", 0, via=_DROP))
        self.assertIn("omits key(s) 'via'; every flow model dependency states them, because an "
                      "absent field here reads as an obligation nobody declared", message)

    def test_cf_identifiers_are_the_compositions_own_production(self):
        self.assertIn("'Flow-1' is not an identifier the composition schema declares",
                      refused("bad id", mutated("dependencies", 0, id="Flow-1")))
        self.assertIn("'Sep 1' is not an identifier the composition schema declares",
                      refused("bad boundary id", mutated("boundaries", 0, id="Sep 1")))
        twin = copy.deepcopy(MODEL)
        twin["dependencies"].append(dict(twin["dependencies"][0]))
        self.assertIn("repeats the dependency identifier 'Flow1'",
                      refused("repeat id", twin))


class Resolution(unittest.TestCase):
    """Endpoints, carriers and references must resolve to the pins and the graph, never beyond."""

    def test_cf_endpoints_resolve_to_pinned_contracts_and_declared_members(self):
        self.assertIn("names contract 'Ghost', which the review pins under no such alias",
                      refused("ghost contract", mutated("dependencies", 0,
                                                        **{"from": {"contract": "Ghost",
                                                                     "member": "set_mode"}})))
        message = refused("ghost member",
                          mutated("dependencies", 0,
                                  **{"from": {"contract": "Cfg", "member": "no_such"}}))
        self.assertIn("names member 'no_such' of contract Cfg, which declares current, set_mode",
                      message)
        self.assertIn("a flow endpoint that resolves to nothing is how an obligation goes missing",
                      message)
        self.assertIn("must be an object naming exactly contract, member; a flow dependency is "
                      "between two declared members, never between two contracts",
                      refused("endpoint shape", mutated("dependencies", 0,
                                                        **{"from": {"contract": "Cfg"}})))
        self.assertIn("flows a member into itself; a dependency relates two declared members",
                      refused("self flow", mutated("dependencies", 0,
                                                   to=copy.deepcopy(MODEL["dependencies"][0]["from"]))))

    def test_cf_dependency_carrier_must_play_both_ends_in_the_drawn_graph(self):
        # The dependency is the flow model's claim; the component still has to be one the
        # composition draws with both contracts among its roles, so the model adds no topology.
        self.assertIn("names component 'Ghost', which the composition draws no such node",
                      refused("ghost via", mutated("dependencies", 0, via="Ghost")))
        message = refused("carrier without the sink", mutated("dependencies", 0, via="Pub"))
        self.assertIn("carries Flow1 through Pub, which names contract Null among none of its roles",
                      message)
        self.assertIn("the component that carries a dependency is the component that plays both "
                      "ends of it", message)

    def test_cf_references_between_sections_must_be_mutual(self):
        self.assertIn("names boundary 'GhostB', which the model declares no such boundary",
                      refused("ghost boundary", mutated("dependencies", 0, boundary="GhostB")))
        self.assertIn("declares transformation Carry1, which no dependency cites; a transformation "
                      "nobody crosses is a claim no path uses",
                      refused("uncited transformation", mutated("dependencies", 0,
                                                                transformations=[])))
        # Drop the boundary and everything citing into it: the boundary row survives, unused.
        uncrossed = copy.deepcopy(MODEL)
        del uncrossed["dependencies"][0]["boundary"]
        uncrossed["dependencies"][0]["transformations"] = []
        uncrossed["transformations"] = []
        self.assertIn("declares boundary Sep1, which no dependency crosses; an isolation claim "
                      "nothing passes through is unexercised, and a boundary listed only in "
                      "'separates' does not exercise it either",
                      refused("unexercised boundary", uncrossed))
        self.assertIn("separates dependency Flow1, which is carried by component Hub; a boundary "
                      "separates the dependencies that cross the component it names, and no others",
                      refused("boundary on the wrong carrier", mutated("boundaries", 0,
                                                                       component="Pub")))
        self.assertIn("must list at least one dependency identifier; an empty list states that "
                      "nothing relates here",
                      refused("empty separates", mutated("boundaries", 0, separates=[])))
        empty = copy.deepcopy(MODEL)
        empty["dependencies"] = []
        self.assertIn("declares no dependency; a flow model that relates no members leaves every "
                      "obligation of the assembly unresolved by construction",
                      refused("no dependencies", empty))

    def test_cf_transformations_act_only_on_declared_facet_fields(self):
        self.assertIn("names facet group 'mood'; the interface schema declares ",
                      refused("bad facet", mutated("transformations", 0, facet="mood")))
        self.assertIn("delivery", facet_groups())
        message = refused("undeclared field", mutated("transformations", 0, fields=["phase"]))
        self.assertIn("acts on state.phase of contract Cfg, which declares mode", message)
        self.assertIn("a transformation may not act on a field the pinned declaration does not "
                      "state", message)
        self.assertIn("must list the facet fields the transformation acts on; an unnamed field is "
                      "an obligation attributed to nothing",
                      refused("empty fields", mutated("transformations", 0, fields=[])))
        self.assertIn("must state in prose what the transformation does; this reviewer records "
                      "the sentence and never assesses it",
                      refused("blank effect", mutated("transformations", 0, effect="  ")))

    def test_cf_isolation_levels_come_from_the_interface_schema(self):
        message = refused("bad isolation", mutated("boundaries", 0, isolation="quantum"))
        self.assertIn("names isolation level 'quantum'; the interface schema enumerates "
                      + ", ".join(isolation_levels()), message)
        norm = normalized(mutated("boundaries", 0, isolation="shared"))
        self.assertFalse(norm["boundaries"]["Sep1"]["isolating"],
                         "a shared address space must not read as separation")
        self.assertTrue(normalized()["boundaries"]["Sep1"]["isolating"])


class Paths(unittest.TestCase):
    """Path steps must be a contiguous walk; obligations must be facet groups the schema states."""

    def test_cf_path_steps_must_chain_through_declared_members(self):
        model = copy.deepcopy(MODEL)
        model["dependencies"].append({"id": "Flow2",
                                      "from": {"contract": "Cfg", "member": "current"},
                                      "to": {"contract": "Null", "member": "observation"},
                                      "via": "Hub", "boundary": "Sep1",
                                      "transformations": ["Carry1"]})
        model["boundaries"][0]["separates"] = ["Flow1", "Flow2"]
        model["paths"] = [{"id": "Path1", "steps": ["Flow1", "Flow2"], "obligations": ["state"]}]
        message = refused("non-contiguous path", model)
        self.assertIn("joins Flow1 to Flow2, but the first ends at Null.observation and the second "
                      "starts at Cfg.current", message)
        self.assertIn("an end-to-end path is contiguous through declared members, not a list of "
                      "unrelated hops", message)

    def test_cf_path_obligations_are_facet_groups_and_never_empty(self):
        self.assertIn("must list the facet groups the path must discharge; a path that discharges "
                      "nothing is a drawing, not an obligation",
                      refused("empty obligations", mutated("paths", 0, obligations=[])))
        self.assertIn("names facet group 'mood'",
                      refused("bad obligation", mutated("paths", 0, obligations=["mood"])))
        self.assertIn("repeats an identifier; the model must say each thing once",
                      refused("repeat step", mutated("paths", 0, steps=["Flow1", "Flow1"])))
        norm = normalized()
        self.assertEqual(norm["paths"]["Path1"]["resolved"], ["Flow1"])
        self.assertEqual(norm["paths"]["Path1"]["facet_groups"], ["state", "delivery"])


class Crossings(unittest.TestCase):
    """OAIF-001's data-flow scope: a dependency between two disciplines states boundary and carrier."""

    def test_cf_crossing_without_boundary_is_refused(self):
        model = copy.deepcopy(MODEL)
        del model["dependencies"][0]["boundary"]
        model["boundaries"] = []
        message = state_refused("crossing without boundary", model)
        self.assertTrue(message.startswith("model.dependencies.Flow1:"), message)
        self.assertIn("flows Cfg (stateful) into Null (stateless) across two state disciplines and "
                      "names no component boundary", message)
        self.assertIn("must state the boundary that separates them, or the review asserts a "
                      "coexistence it has not drawn", message)

    def test_cf_crossing_needs_an_isolating_level_not_a_shared_one(self):
        message = state_refused("crossing at shared", mutated("boundaries", 0, isolation="shared"))
        self.assertIn("crosses boundary Sep1 at isolation level 'shared' between the stateful and "
                      "stateless disciplines", message)
        self.assertIn("keeps both contracts in one subsystem, where profiles.md:48 rejects the "
                      "contradiction rather than resolving it by precedence", message)

    def test_cf_crossing_must_cite_a_transformation_beyond_the_boundary(self):
        # A boundary alone is not enough: the crossing hop must cite what carries the state across.
        # Remove the transformation section too, so the shape gate passes and only the crossing rule
        # can refuse.
        model = copy.deepcopy(MODEL)
        model["dependencies"][0]["transformations"] = []
        model["transformations"] = []
        message = state_refused("crossing without cited transformation", model)
        self.assertIn("crosses from a stateful contract into a stateless contract with no "
                      "transformation cited", message)
        self.assertIn("an uncited boundary alone does not", message)

    def test_cf_clean_crossing_reports_and_separates_the_pair(self):
        norm = normalized()
        self.assertEqual(check_state_crossings(norm, UP, tuple(state_modes())),
                         [{"id": "Flow1", "crossing": True,
                           "disciplines": ["stateful", "stateless"], "boundary": "Sep1",
                           "isolation": "process", "transformations": ["Carry1"]}])
        self.assertEqual(separated_pairs(norm), {frozenset({"Cfg", "Null"})})
        # A same-discipline hop is reported as not crossing and separates nothing; it states no
        # boundary and cites no transformation, and stays shape-valid that way.
        both_stateful = {alias: {"members": doc["members"],
                                 "facets": {"state": {"mode": "stateful"}}}
                         for alias, doc in UP.items()}
        plain = {"dependencies": [{"id": "Flow1",
                                   "from": {"contract": "Cfg", "member": "set_mode"},
                                   "to": {"contract": "Null", "member": "observation"},
                                   "via": "Hub", "transformations": []}]}
        norm_plain = normalized(plain, pinned=both_stateful)
        self.assertEqual(check_state_crossings(norm_plain, both_stateful, tuple(state_modes())),
                         [{"id": "Flow1", "crossing": False, "disciplines": ["stateful"]}])
        self.assertEqual(separated_pairs(norm_plain), set())
        self.assertEqual(check_state_crossings(None, UP, tuple(state_modes())), [])
        self.assertEqual(separated_pairs(None), set())

    def test_cf_dependency_cycles_are_beyond_this_models_rules(self):
        # Honest absence: the model draws no cycle rule. Two dependencies that form a directed cycle
        # between two contracts, each properly separated and cited, stay shape-valid -- the model's
        # ordering discipline is only path contiguity and the self-flow refusal.
        model = copy.deepcopy(MODEL)
        model["dependencies"].append({"id": "Flow2",
                                      "from": {"contract": "Null", "member": "observation"},
                                      "to": {"contract": "Cfg", "member": "current"},
                                      "via": "Hub", "boundary": "Sep1",
                                      "transformations": ["Carry1"]})
        model["boundaries"][0]["separates"] = ["Flow1", "Flow2"]
        norm = normalized(model)
        self.assertEqual(sorted(norm["dependencies"]), ["Flow1", "Flow2"])


class Report(unittest.TestCase):
    """The per-section rows the review reports, and the obligations the model leaves open."""

    def test_cf_dependency_boundary_and_transformation_rows_name_their_evidence(self):
        norm = normalized()
        crossings = check_state_crossings(norm, UP, tuple(state_modes()))
        self.assertEqual(flow_rows(norm, UP_SCOPES, crossings),
                         [{"dependency": "Flow1", "from": "Cfg.set_mode",
                           "to": "Null.observation", "component": "Hub",
                           "from_subsystem": "subsystem_1", "to_subsystem": "subsystem_2",
                           "across_subsystems": True, "boundary": "Sep1",
                           "transformations": ["Carry1"],
                           "state_crossing": crossings[0]}])
        self.assertEqual(boundary_rows(norm),
                         [{"boundary": "Sep1", "component": "Hub", "isolation": "process",
                           "isolating": True, "crossed_by": ["Flow1"]}])
        self.assertEqual(transformation_rows(norm),
                         [{"transformation": "Carry1", "member": "Cfg.set_mode", "facet": "state",
                           "fields": ["mode"],
                           "effect": "Projects the applied configuration into read-only snapshots.",
                           "cited_by": ["Flow1"]}])
        self.assertEqual(path_rows(norm, UP, UP_SCOPES),
                         [{"path": "Path1", "dependencies": ["Flow1"],
                           "members": ["Cfg.set_mode", "Null.observation"],
                           "contracts": ["Cfg", "Null"],
                           "subsystems": ["subsystem_1", "subsystem_2"],
                           "obligations": ["state", "delivery"],
                           "discharged": ["state"], "undischarged": ["delivery"]}])
        self.assertEqual(path_scopes(norm, UP_SCOPES), {"Path1": "subsystem_1"})

    def test_cf_undischarged_path_obligation_is_open_and_named(self):
        norm = normalized()
        entries = unresolved_flow(norm, UP, UP_SCOPES, [])
        self.assertEqual([entry["kind"] for entry in entries], ["path_obligation"])
        entry = entries[0]
        self.assertEqual(entry["facet"], "delivery")
        self.assertIn("path Path1 carries data through Cfg.set_mode, Null.observation and states "
                      "the delivery obligation, but no contract on the path declares a delivery "
                      "facet; the review reports the obligation as open rather than reading it as "
                      "met", entry["reason"])

    def test_cf_unrelated_seams_are_reported_whether_or_not_a_model_exists(self):
        without_model = unresolved_flow(None, UP, UP_SCOPES, UP_SEAMS)
        self.assertEqual([entry["kind"] for entry in without_model], ["unrelated_seam"])
        self.assertIn("component Hub joins Cfg into Null and no member-level dependency relates "
                      "a member of one to a member of the other, so the review assesses the "
                      "contract seam and nothing above it", without_model[0]["reason"])
        # With a model, a seam no dependency relates is still open -- with the model-aware sentence.
        extra = UP_SEAMS + [{"seam": "components.Hub.Null>Cfg", "component": "Hub",
                             "from": "Null", "to": "Cfg"}]
        entries = unresolved_flow(normalized(), UP, UP_SCOPES, extra)
        unrelated = [entry for entry in entries if entry["kind"] == "unrelated_seam"]
        self.assertEqual([entry["seam"] for entry in unrelated], ["components.Hub.Null>Cfg"])
        self.assertIn("so the contract seam is assessed while the flow across it is not",
                      unrelated[0]["reason"])
        self.assertEqual(unresolved_flow(None, UP, UP_SCOPES, []), [])

    def test_cf_claimed_profile_binds_the_open_path_obligation(self):
        registry, _ = profile_registry()
        entry = {"kind": "path_obligation", "path": "Path1", "facet": "delivery",
                 "contracts": ["Cfg", "Null"], "reason": "x"}
        # secure requires trust, not delivery: the same open obligation stays merely open.
        self.assertIsNone(check_flow_claims([dict(entry)], ("secure",), registry))
        with self.assertRaises(InvalidContract) as caught:
            check_flow_claims([dict(entry)], ("cloud",), registry)
        message = str(caught.exception)
        self.assertTrue(message.startswith("model.paths.Path1: leaves the delivery facet "
                                           "undischarged"), message)
        self.assertIn("while the composition claims profiles.cloud", message)
        self.assertIn("a claim the review names for itself is discharged by the path it binds",
                      message)
        # Only path obligations bind: an unrelated seam is an abstention, not a contradicted claim.
        seam_entry = {"kind": "unrelated_seam", "seam": "s", "component": "Hub", "reason": "x"}
        self.assertIsNone(check_flow_claims([seam_entry], tuple(sorted(registry)), registry))
        self.assertIsNone(check_flow_claims([], ("cloud",), registry))


class Review(unittest.TestCase):
    """The whole review with a model: separation, the same-discipline positive and the refusals."""

    @staticmethod
    def gb_graph():
        components = {"Pub": {"provides": ["Cfg"], "requires": []},
                      "Pub2": {"provides": ["Null"], "requires": []},
                      "Hub": {"provides": [], "requires": ["Cfg", "Null"]}}
        connections = [{"provider": "Pub", "consumer": "Hub", "contract": "Cfg"},
                       {"provider": "Pub2", "consumer": "Hub", "contract": "Null"}]
        return review({"Cfg": contract("stateful_config"), "Null": stateless_twin()},
                      components, connections)

    def test_cf_model_separates_the_pair_it_carries_and_is_reported(self):
        graph, docs = self.gb_graph()
        result = validate_composition(graph, docs, copy.deepcopy(MODEL))
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(result["subsystems"]["assignment"],
                         {"Cfg": "subsystem_1", "Null": "subsystem_2"})
        self.assertTrue(result["subsystems"]["coexistence"]["coexisting"])
        self.assertTrue(result["flows"]["declared"])
        row = result["flows"]["dependencies"][0]
        self.assertEqual((row["dependency"], row["from"], row["to"], row["component"]),
                         ("Flow1", "Cfg.set_mode", "Null.observation", "Hub"))
        self.assertTrue(row["across_subsystems"])
        self.assertEqual(row["state_crossing"]["isolation"], "process")
        self.assertEqual([entry["boundary"] for entry in result["flows"]["boundaries"]], ["Sep1"])
        self.assertEqual(result["flows"]["paths"][0]["undischarged"], ["delivery"])
        self.assertIn("delivery", [entry.get("facet") for entry in result["open_obligations"]
                                   if entry.get("kind") == "path_obligation"])
        # Without the model the same graph is a joined contradiction: the separation is the model's,
        # and the review refuses to assume it.
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(*self.gb_graph())
        self.assertIn("subsystem subsystem_1 declares the state modes 'stateful', 'stateless'",
                      str(caught.exception))

    def test_cf_same_discipline_dependency_states_no_boundary(self):
        second = contract("stateful_config")
        second["version"] = "1.0.1"
        components = {"Pub": {"provides": ["Cfg"], "requires": []},
                      "Bridge": {"provides": ["Cfg2"], "requires": ["Cfg"]},
                      "Sink": {"provides": [], "requires": ["Cfg2"]}}
        connections = [{"provider": "Pub", "consumer": "Bridge", "contract": "Cfg"},
                       {"provider": "Bridge", "consumer": "Sink", "contract": "Cfg2"}]
        model = {"dependencies": [{"id": "Flow1",
                                   "from": {"contract": "Cfg", "member": "set_mode"},
                                   "to": {"contract": "Cfg2", "member": "current"},
                                   "via": "Bridge", "transformations": []}]}
        graph, docs = review({"Cfg": contract("stateful_config"), "Cfg2": second},
                             components, connections)
        result = validate_composition(graph, docs, model)
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        row = result["flows"]["dependencies"][0]
        self.assertIsNone(row["boundary"])
        self.assertFalse(row["across_subsystems"])
        self.assertNotIn("state_crossing", row)
        self.assertFalse([entry for entry in result["open_obligations"]
                          if entry.get("kind") == "unrelated_seam"],
                         "the Bridge seam is related by Flow1 and must not read as unrelated")
        # The same graph without the model reports that seam as unrelated instead.
        result = validate_composition(*review({"Cfg": contract("stateful_config"), "Cfg2": second},
                                              components, connections))
        self.assertFalse(result["flows"]["declared"])
        seams = [entry for entry in result["open_obligations"]
                 if entry.get("kind") == "unrelated_seam"]
        self.assertEqual([entry["seam"] for entry in seams], ["components.Bridge.Cfg>Cfg2"])

    def test_cf_broken_model_refuses_the_review_with_the_models_own_locations(self):
        graph, docs = self.gb_graph()
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs, mutated("dependencies", 0, via=_DROP))
        self.assertIn("model.dependencies[0]: omits key(s) 'via'; every flow model dependency "
                      "states them", str(caught.exception))
        graph, docs = self.gb_graph()
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs,
                                 mutated("dependencies", 0,
                                         to={"contract": "Ghost", "member": "observation"}))
        self.assertIn("names contract 'Ghost', which the review pins under no such alias",
                      str(caught.exception))


class Command(unittest.TestCase):
    """``python -m oaif composition --flow-model`` is the only route the model has into a review."""

    @staticmethod
    def drive(argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(argv)
            except SystemExit as exit_request:  # argparse owns --help and --version exits.
                code = exit_request.code
        return code, out.getvalue(), err.getvalue()

    def test_cf_cli_forwards_the_model_and_the_outcome_changes(self):
        graph, _ = Review.gb_graph()
        with tempfile.TemporaryDirectory() as workdir:
            paths = {}
            paths["graph"] = os.path.join(workdir, "graph.json")
            with open(paths["graph"], "w", encoding="utf-8") as handle:
                json.dump(graph, handle)
            paths["model"] = os.path.join(workdir, "model.json")
            with open(paths["model"], "w", encoding="utf-8") as handle:
                json.dump(MODEL, handle)
            paths["cfg"] = os.path.join(workdir, "cfg.yaml")
            paths["null"] = os.path.join(workdir, "null.yaml")
            import yaml
            with open(paths["cfg"], "w", encoding="utf-8") as handle:
                yaml.safe_dump(contract("stateful_config"), handle, sort_keys=False)
            with open(paths["null"], "w", encoding="utf-8") as handle:
                yaml.safe_dump(stateless_twin(), handle, sort_keys=False)
            args = ["composition", paths["graph"], paths["cfg"], paths["null"]]
            # The same review exits 2 without the model (a joined contradiction the graph alone
            # cannot separate) and exits 0 with it: the flag is load-bearing, not decorative.
            code, out, err = self.drive(args)
            self.assertEqual(code, 2, err[:200])
            self.assertEqual(out, "")
            self.assertIn("subsystem subsystem_1 declares the state modes 'stateful', 'stateless'",
                          err)
            code, out, err = self.drive(args + ["--flow-model", paths["model"]])
            self.assertEqual(code, 0, err[:200])
            self.assertEqual(json.loads(out)["flows"]["declared"], True)
            self.assertEqual(json.loads(out)["status"], "VALID_REVIEW_GRAPH")

    def test_cf_cli_reports_a_broken_model_as_a_refusal_not_a_crash(self):
        graph, _ = Review.gb_graph()
        with tempfile.TemporaryDirectory() as workdir:
            path = os.path.join(workdir, "graph.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(graph, handle)
            bad_path = os.path.join(workdir, "model.json")
            with open(bad_path, "w", encoding="utf-8") as handle:
                json.dump(mutated("dependencies", 0,
                                  to={"contract": "Ghost", "member": "observation"}), handle)
            cfg = os.path.join(workdir, "cfg.yaml")
            ext = os.path.join(workdir, "null.yaml")
            import yaml
            with open(cfg, "w", encoding="utf-8") as handle:
                yaml.safe_dump(contract("stateful_config"), handle, sort_keys=False)
            with open(ext, "w", encoding="utf-8") as handle:
                yaml.safe_dump(stateless_twin(), handle, sort_keys=False)
            code, out, err = self.drive(["composition", path, cfg, ext,
                                       "--flow-model", bad_path])
            self.assertEqual(code, 2)
            self.assertIn("OAIF validation refused: model.dependencies[0].to: names contract "
                          "'Ghost'", err)
            self.assertNotIn("Traceback", err)
            self.assertEqual(out, "")

    def test_cf_parser_and_guide_advertise_the_same_flag(self):
        code, out, _ = self.drive(["composition", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("--flow-model", out)
        guide = (ROOT / "specification" / "engineering-guide.md").read_text(encoding="utf-8")
        lines = [line for line in guide.splitlines()
                 if line.startswith("- `python -m oaif composition")]
        self.assertEqual(len(lines), 1, "the composition command is documented more than once")
        self.assertIn("[--flow-model FLOW]", lines[0])
        self.assertIn("member-level flow model", lines[0])
        self.assertIn("its absence is reported, never assumed", lines[0])


if __name__ == "__main__":
    unittest.main()
