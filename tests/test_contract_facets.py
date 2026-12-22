"""Pin the facet-guard extraction in oaif/contract.py as a refactor, not a behaviour change.

OAIF-QA-008 asked for the facet-validation block inside ``validate()`` to be broken into named
guards. Splitting a validator is only ever a clarification if it moves no verdict, so this module
pins the three properties that make the split checkable rather than merely plausible:

* every guard that is **defined** is also **called** - the silent-failure mode of an extraction is
  a helper that exists, reads correctly, and never runs;
* the extracted body actually **shrank** - measured against the pre-extraction shape, so the
  extraction cannot quietly stop halfway;
* each named rule still refuses for **its own** cause - one document per guard that trips exactly
  that guard, so a reordering that lets another guard answer first is caught.

The refusal is compared as the full ``str(InvalidContract)``, which is ``"where: message"``. That
single string carries both the failure location and the published wording, so a guard that keeps
the verdict but re-words the refusal is as red here as one that changes it.
"""
import ast
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from oaif import contract  # noqa: E402
from oaif.contract import InvalidContract, load, validate  # noqa: E402

CONTRACT_SRC = pathlib.Path(contract.__file__).read_text(encoding="utf-8")
TREE = pathlib.Path(contract.__file__).resolve().parent.parent
EX = TREE / "examples"


def _module_ast():
    return ast.parse(CONTRACT_SRC)


def _named_function(name):
    for node in _module_ast().body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError(f"{name} is not defined at module level in oaif/contract.py")


def _guard_names(tree):
    return sorted(n.name for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name.startswith("_check"))


def _refusal(doc, allow_unadmitted=False):
    """The whole refusal as one comparable string, or 'ACCEPT' if nothing refused."""
    try:
        validate(copy.deepcopy(doc), allow_unadmitted=allow_unadmitted)
        return "ACCEPT"
    except InvalidContract as exc:
        return str(exc)


def _example(name):
    return load(EX / name)


class GuardWiring(unittest.TestCase):
    def test_every_defined_facet_guard_is_called_from_validate(self):
        """A guard that is defined and never called validates nothing at all.

        This is the failure mode the extraction actually risks: the helper survives review, its
        docstring reads like a rule, and no caller ever reaches it. The assertion is a name-set
        equality, so an orphan guard is red and so is a call to a guard that no longer exists.
        """
        tree = _module_ast()
        defined = _guard_names(tree)
        self.assertGreaterEqual(len(defined), 14,
                                "the facet guards were expected to be extracted into named helpers")
        validate_fn = _named_function("validate")
        called = {n.func.id for n in ast.walk(validate_fn)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                  and n.func.id.startswith("_check")}
        self.assertEqual(set(defined), called,
                         f"defined but never called from validate(): "
                         f"{sorted(set(defined) - called)}; called but undefined: "
                         f"{sorted(called - set(defined))}")

    def test_validate_body_shrank_to_measured_shape(self):
        """validate() is measured at 132 body lines and 18 fail() sites; both are pinned.

        Every number here is measured from this tree, not chosen. Before the extraction the same
        two figures were 281 body lines and 60 fail() sites at oaif/contract.py:620-901, so the
        ceiling is a third of the original span and the site count is what remains of the rules
        that stayed inline (the type graph and the per-member block). A guard that stops being
        called and whose rule is re-inlined pushes both figures up, which is the point.

        Re-measured on 2026-12-23 under owner fork F-7. The figures stood at 133 and 19 until the
        grammar narrowed property access to `const "read"`, which made the inline refusal
        `writable property requires logical_write or physical effect` unreachable; deleting that
        branch is what took the site count to 18, and the ceiling moved with the measurement.
        """
        fn = _named_function("validate")
        first_body_line = fn.body[0].lineno
        body_lines = fn.end_lineno - first_body_line + 1
        self.assertLessEqual(body_lines, 132,
                             "validate()'s own body grew past the measured ceiling; facet rules "
                             "belong in the named _check_* guards, which validate() must call")
        fail_sites = sum(1 for n in ast.walk(fn)
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                         and n.func.id == "fail")
        raise_sites = sum(1 for n in ast.walk(fn) if isinstance(n, ast.Raise))
        self.assertEqual(fail_sites, 18,
                         "the inline fail() sites inside validate() moved without this test being "
                         "updated; 18 is what this tree measures after owner fork F-7")
        self.assertEqual(raise_sites, 0,
                         "validate() must refuse through fail(), not by raising directly")
        self.assertLess(fail_sites, 60, "the extraction was meant to move refusal sites out of "
                                        "validate(); 60 was the measured pre-extraction count")
        guards = sum(1 for n in ast.walk(fn)
                     if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                     and n.func.id.startswith("_check"))
        self.assertEqual(guards, 14, "validate() is measured to dispatch 14 facet guards")

    def test_guard_calls_run_in_source_order_inside_validate(self):
        """Order is the extraction's only remaining behavioural variable.

        Each guard is called once, and the call order matches the module-level definition order,
        which is the order the original block executed in. A reordering can let a later rule
        answer for a document an earlier rule owned, changing the published refusal.
        """
        fn = _named_function("validate")
        calls = [n for n in ast.walk(fn)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id.startswith("_check")]
        # ast.walk is breadth-first, so read the calls off the statement list instead.
        ordered = []

        def visit(node):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name) \
                        and child.func.id.startswith("_check"):
                    ordered.append((child.lineno, child.func.id))
                visit(child)
        visit(fn)
        ordered.sort()
        names = [n for _, n in ordered]
        self.assertEqual(len(names), len(set(names)),
                         "a facet guard is called more than once from validate(); a rule cannot be "
                         "evaluated twice and keep one published refusal location")
        defined = [n.name for n in _module_ast().body
                   if isinstance(n, ast.FunctionDef) and n.name.startswith("_check")]
        self.assertEqual(names, sorted(names, key=defined.index),
                          "the facet guards are not called in the order they are defined, so the "
                          "extraction did not preserve the original evaluation sequence")


class GuardBehaviour(unittest.TestCase):
    """One exclusive trip per guard.

    Each document below was selected by neutering every guard in turn and keeping only a mutation
    where disabling its own guard changes the verdict while disabling any of the other thirteen
    leaves the identical refusal. The assertion is therefore per-guard, not per-validator.
    """

    def assert_trips(self, guard, doc, expected, allow_unadmitted=False):
        got = _refusal(doc, allow_unadmitted)
        self.assertEqual(got, expected,
                         f"{guard} was expected to own this refusal")

    def test_required_facets_guard_refuses_for_missing_facet(self):
        doc = _example("adaptive_provider.yaml")
        del doc["facets"]["adaptation"]
        self.assert_trips("_check_required_facets", doc,
                          "profiles.adaptive: missing facet(s): adaptation")

    def test_profile_conflict_guard_refuses_for_conflicting_pair(self):
        doc = _example("agent_catalog.yaml")
        doc["profiles"] = sorted(set(doc["profiles"]) | {"stateful"})
        self.assert_trips("_check_profile_conflicts", doc,
                          "profiles: stateful and stateless conflict")

    def test_profile_member_kind_guard_refuses_for_absent_kind(self):
        doc = _example("adaptive_provider.yaml")
        doc["profiles"] = sorted(set(doc["profiles"]) | {"streaming"})
        self.assert_trips("_check_profile_member_kinds", doc,
                          "profiles.streaming: requires a stream member")

    def test_embedded_allocation_guard_refuses_dynamic_allocation(self):
        doc = _example("embedded_speed.yaml")
        doc["facets"]["resource"]["allocation"] = "dynamic"
        self.assert_trips("_check_embedded_allocation", doc,
                          "facets.resource.allocation: embedded requires static or bounded allocation")

    def test_timing_distribution_guard_refuses_jitter_over_period(self):
        doc = _example("safety_observation.yaml")
        doc["facets"]["timing"]["jitter_ns"] = str(int(doc["facets"]["timing"]["period_ns"]) + 1)
        self.assert_trips("_check_timing_and_distribution", doc,
                          "facets.timing.jitter_ns: cannot exceed period")

    def test_trust_authority_guard_refuses_unpinned_secure_trust(self):
        doc = _example("safety_observation.yaml")
        doc["facets"]["trust"]["integrity"] = False
        self.assert_trips("_check_trust_authority", doc,
                          "facets.trust: secure profile requires integrity and revocation")

    def test_delivery_depth_guard_refuses_history_beyond_queue(self):
        doc = _example("fleet_events.yaml")
        doc["facets"]["delivery"]["history"] = int(doc["facets"]["delivery"]["queue_depth"]) + 5
        self.assert_trips("_check_delivery_depth", doc,
                          "facets.delivery.history: cannot exceed queue_depth")

    def test_state_machine_guard_refuses_unknown_initial_state(self):
        doc = _example("stateful_config.yaml")
        doc["facets"]["state"]["initial"] = "no_such_state"
        self.assert_trips("_check_state_machine", doc,
                          "facets.state.initial: unknown initial state")

    def test_adaptation_guard_refuses_mode_change_mismatch(self):
        doc = _example("adaptive_provider.yaml")
        doc["facets"]["adaptation"]["allowed_changes"] = []
        self.assert_trips("_check_adaptation_policy", doc,
                          "facets.adaptation: static must have no changes; approved_only requires a permitted change")

    def test_ai_independence_guard_refuses_critical_contract_without_safety(self):
        doc = _example("ai_perception.yaml")
        doc["profiles"] = sorted(set(doc["profiles"]) | {"realtime"})
        doc["facets"]["timing"] = copy.deepcopy(_example("safety_observation.yaml")["facets"]["timing"])
        self.assert_trips("_check_ai_independence", doc,
                          "facets.ai: an AI facet on a real-time or physically effectful contract requires a safety facet")

    def test_agent_authority_guard_refuses_unknown_exposed_member(self):
        doc = _example("agent_catalog.yaml")
        doc["facets"]["agent"]["exposed_members"] = ["ghost_member"]
        self.assert_trips("_check_agent_authority", doc,
                          "facets.agent.exposed_members: unknown member ghost_member")

    def test_compute_buffer_guard_refuses_borrowed_buffer_without_fence(self):
        doc = _example("ai_perception.yaml")
        doc["facets"]["compute"]["transfer"] = "borrowed"
        doc["facets"]["compute"]["synchronization"] = "none"
        self.assert_trips("_check_compute_buffers", doc,
                          "facets.compute: borrowed/shared buffer requires explicit synchronization and lifetime")

    def test_robotics_frame_guard_refuses_undeclared_reference_frame(self):
        doc = _example("robot_observation.yaml")
        doc["facets"]["robotics"]["reference_frame"] = "not_a_frame"
        self.assert_trips("_check_robotics_frame", doc,
                          "facets.robotics.reference_frame: reference frame undeclared")

    def test_simulation_clock_guard_refuses_disagreeing_time_mode(self):
        doc = _example("simulator.yaml")
        mode = doc["facets"]["simulation"]["time_mode"]
        doc["facets"]["simulation"]["time_mode"] = "real" if mode == "virtual" else "virtual"
        self.assert_trips("_check_simulation_clock", doc,
                          "facets.simulation.time_mode: simulation time mode and timing clock must agree")


if __name__ == "__main__":
    unittest.main()
