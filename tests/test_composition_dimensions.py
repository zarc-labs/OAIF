"""OAIF-004: the eleven composition compatibility dimensions, each with its own evidence trail.

Every case is a declaration-only review; nothing here asserts runtime behaviour, deployment
eligibility or qualification, and the checker's own report keeps those NOT_ASSESSED. The unit cases
drive ``assess_compatibility`` over synthetic pins so each dimension's verdict, reason sentence and
status boundary are pinned individually; the end-to-end cases drive ``validate_composition`` so the
claimed-facet route (composition profiles -> required facets -> seam refusals) is shown to be real.
Every refusal is asserted on its reason tokens, not on the exception type alone, and every enum
direction is checked against the interface schema's own declaration order so a reordering stops the
tests instead of inverting a rule.
"""
import copy
import unittest

from oaif.composition import validate_composition
from oaif.composition_dimensions import (DIMENSIONS, DIMENSION_FACET, DIMENSION_READS,
                                         DIMENSION_STATUSES, assess_compatibility)
from oaif.contract import ROOT, InvalidContract, digest, load, read_local_schema

EX = ROOT / "examples"
COMPOSITION_FORMAT = read_local_schema("composition.schema.json")["properties"]["format"]["const"]
SEAM = [{"seam": "components.X.A>B", "component": "X", "from": "A", "to": "B"}]
OTHER_SEAM = {"seam": "components.Y.C>D", "component": "Y", "from": "C", "to": "D"}
WEAKEN_CLAIM = ("The composition claims the delivery facet for itself, so a seam that changes it "
                "takes on an obligation the review has declared.")


def decl(**facets):
    """One synthetic pinned declaration; no contract validation is involved in a unit assessment."""
    return {"facets": copy.deepcopy(facets)}


def contract(name):
    return load(EX / (name + ".yaml"))


def assess(pinned, claimed=(), seams=None, scopes=None, transformations=None):
    result = assess_compatibility(pinned, scopes or dict.fromkeys(pinned, "subsystem_1"),
                                  SEAM if seams is None else seams,
                                  claimed_facets=tuple(claimed), transformations=transformations)
    return {row["dimension"]: row for row in result["dimensions"]}, result


def subsys(row, scope="subsystem_1"):
    return next(entry for entry in row["per_subsystem"] if entry["scope"] == scope)


def opens(res, dimension):
    return [entry for entry in res["unresolved"] if entry["dimension"] == dimension]


def schema_facets():
    return read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]


def seam_row(row):
    return row["seams"][0]


class Surface(unittest.TestCase):
    """The report's shape: eleven rows, in order, each naming what it read."""

    def test_cd_rows_are_the_eleven_dimensions_in_the_declared_order(self):
        rows, res = assess({"A": decl(), "B": decl()})
        self.assertEqual([row["dimension"] for row in res["dimensions"]], list(DIMENSIONS))
        self.assertEqual(DIMENSIONS[-1], "unresolved_obligations")
        for name, row in rows.items():
            with self.subTest(dimension=name):
                self.assertEqual(row["reads"], [".".join(pair) for pair in DIMENSION_READS[name]])
                self.assertEqual(row["facet"], DIMENSION_FACET[name])
                self.assertTrue(set(row) >= {"status", "per_subsystem", "decided_by"})
        self.assertEqual(rows["unresolved_obligations"]["reads"], [])
        self.assertIsNone(rows["unresolved_obligations"]["facet"])
        self.assertIs(rows["unresolved_obligations"]["open"], res["unresolved"])

    def test_cd_every_read_is_a_field_the_interface_schema_still_declares(self):
        properties = schema_facets()
        for name, reads in DIMENSION_READS.items():
            for facet, field in reads:
                with self.subTest(dimension=name, field=facet + "." + field):
                    spec = properties[facet]
                    present = field in (spec.get("properties") or {}) or any(
                        field in (variant.get("properties") or {}) for variant in spec.get("oneOf") or ())
                    self.assertTrue(present, "the dimension reads a field the schema moved")
            if reads:
                self.assertEqual(DIMENSION_FACET[name], reads[0][0])


class Delivery(unittest.TestCase):
    """reliability, ordering, overflow and deduplication across one component."""

    def test_cd_agreement_across_the_seam_is_the_only_way_delivery_dimensions_pass(self):
        shared = decl(delivery={"reliability": "reliable", "ordering": "total",
                                "overflow": "reject", "deduplication": "idempotent"})
        rows, res = assess({"A": copy.deepcopy(shared), "B": copy.deepcopy(shared)})
        for dimension in ("reliability", "ordering", "overflow", "deduplication"):
            with self.subTest(dimension=dimension):
                self.assertEqual(rows[dimension]["status"], "COMPATIBLE")
                self.assertEqual(seam_row(rows[dimension])["verdict"], "agree")
                self.assertEqual(subsys(rows[dimension])["compared_by"], ["components.X.A>B"])
                self.assertEqual(opens(res, dimension), [])

    def test_cd_reliability_weakening_is_open_until_the_review_claims_delivery(self):
        rows, res = assess({"A": decl(delivery={"reliability": "reliable"}),
                            "B": decl(delivery={"reliability": "best_effort"})})
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")
        reason = subsys(rows["reliability"])["reason"]
        self.assertIn("the incoming contract states reliable and the outgoing contract states "
                      "only best_effort", reason)
        self.assertIn("weakest first, so a lower value is the weaker promise", reason)
        self.assertIn("the policy weakens across the component", reason)
        self.assertIn("profiles.md:3 accumulates obligations that never weaken", reason)
        self.assertEqual([(entry["scope"], entry["status"]) for entry in opens(res, "reliability")],
                         [("subsystem_1", "UNRESOLVED")])
        self.assertIn("delivery.reliability", opens(res, "reliability")[0]["reads"])
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(delivery={"reliability": "reliable"}),
                    "B": decl(delivery={"reliability": "best_effort"})}, claimed=("delivery",))
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.delivery.reliability:"), message)
        self.assertIn("weakest first, so a lower value is the weaker promise", message)
        self.assertIn(WEAKEN_CLAIM, message)

    def test_cd_reliability_strengthening_is_reported_and_never_refused_as_agreement(self):
        # A promise the input never stated is not a contradiction; it is an obligation nobody showed.
        rows, res = assess({"A": decl(delivery={"reliability": "best_effort"}),
                            "B": decl(delivery={"reliability": "reliable"})})
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")
        self.assertIn("a promise the input never stated, which nothing in the pins shows the "
                      "component can hold", subsys(rows["reliability"])["reason"])
        # The strengthening direction is not silenced by a claim either: it stays an open obligation.
        rows, res = assess({"A": decl(delivery={"reliability": "best_effort"}),
                            "B": decl(delivery={"reliability": "reliable"})}, claimed=("delivery",))
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")

    def test_cd_ordering_downgrade_follows_the_delivery_ladder(self):
        enum = tuple(schema_facets()["delivery"]["properties"]["ordering"]["enum"])
        self.assertLess(enum.index("none"), enum.index("per_source"))
        self.assertLess(enum.index("per_source"), enum.index("total"))
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(delivery={"ordering": "total"}),
                    "B": decl(delivery={"ordering": "per_source"})}, claimed=("delivery",))
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.delivery.ordering:"), message)
        self.assertIn("the incoming contract states total and the outgoing contract states only "
                      "per_source", message)
        rows, res = assess({"A": decl(delivery={"ordering": "total"}),
                            "B": decl(delivery={"ordering": "per_source"})})
        self.assertEqual(rows["ordering"]["status"], "UNRESOLVED")
        self.assertEqual(seam_row(rows["ordering"])["verdict"], "differs")

    def test_cd_overflow_that_destroys_admitted_data_is_refused_without_any_claim(self):
        for in_value, out_value in (("reject", "drop_oldest"), ("block_bounded", "drop_newest")):
            with self.subTest(overflow=in_value + "->" + out_value), \
                    self.assertRaises(InvalidContract) as caught:
                assess({"A": decl(delivery={"overflow": in_value}),
                        "B": decl(delivery={"overflow": out_value})})
            message = str(caught.exception)
            self.assertTrue(message.startswith("components.X.A>B.facets.delivery.overflow:"), message)
            self.assertIn("the input admits data under overflow policy " + in_value
                          + " and the output destroys it under " + out_value, message)
            self.assertIn("a queue policy that loses data cannot be the answer to a policy that "
                          "promised not to", message)
            self.assertIn("profiles.md:33 places the overflow response on the queue that holds "
                          "the data", message)

    def test_cd_overflow_change_without_a_declared_order_is_reported_not_ranked(self):
        rows, res = assess({"A": decl(delivery={"overflow": "block_bounded"}),
                            "B": decl(delivery={"overflow": "reject"})})
        self.assertEqual(rows["overflow"]["status"], "UNRESOLVED")
        self.assertIn("the overflow policy changes from block_bounded to reject inside one component; "
                      "the schema declares no order between these values, so this reviewer reports "
                      "the change instead of ranking it", subsys(rows["overflow"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(delivery={"overflow": "block_bounded"}),
                    "B": decl(delivery={"overflow": "reject"})}, claimed=("delivery",))
        self.assertIn("reports the change instead of ranking it", str(caught.exception))
        self.assertIn(WEAKEN_CLAIM, str(caught.exception))

    def test_cd_deduplication_change_is_open_until_claimed_and_names_both_hazards(self):
        rows, res = assess({"A": decl(delivery={"deduplication": "idempotent"}),
                            "B": decl(delivery={"deduplication": "none"})})
        self.assertEqual(rows["deduplication"]["status"], "UNRESOLVED")
        reason = subsys(rows["deduplication"])["reason"]
        self.assertIn("deduplication changes from idempotent to none across the component", reason)
        self.assertIn("a repeat the input treats as meaningful can be swallowed by the output", reason)
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(delivery={"deduplication": "idempotent"}),
                    "B": decl(delivery={"deduplication": "none"})}, claimed=("delivery",))
        self.assertTrue(str(caught.exception)
                        .startswith("components.X.A>B.facets.delivery.deduplication:"),
                        str(caught.exception))
        self.assertIn(WEAKEN_CLAIM, str(caught.exception))


class Resource(unittest.TestCase):
    """resource_constraints and allocation: the bound rules and the ladder that runs the other way."""

    def test_cd_data_bound_shrink_is_refused_without_a_claim_and_agreement_passes(self):
        for field, in_value, out_value in (("max_payload_bytes", 1000, 500),
                                           ("max_memory_bytes", 2000, 100)):
            with self.subTest(field=field), self.assertRaises(InvalidContract) as caught:
                assess({"A": decl(resource={field: in_value}), "B": decl(resource={field: out_value})})
            message = str(caught.exception)
            self.assertTrue(message.startswith("components.X.A>B.facets.resource." + field + ":"),
                            message)
            self.assertIn("the outgoing contract bounds " + field + " at " + str(out_value)
                          + " while the input permits " + str(in_value), message)
            self.assertIn("a component cannot hold the data its input is allowed to produce inside "
                          "a smaller declared limit", message)
        bound = decl(resource={"max_payload_bytes": 1000, "max_memory_bytes": 2000,
                               "max_concurrency": 4})
        rows, _ = assess({"A": copy.deepcopy(bound), "B": copy.deepcopy(bound)})
        self.assertEqual(rows["resource_constraints"]["status"], "COMPATIBLE")

    def test_cd_resource_growth_and_concurrency_change_bind_the_resource_claim(self):
        grow = {"A": decl(resource={"max_payload_bytes": 500}),
                "B": decl(resource={"max_payload_bytes": 1000})}
        rows, res = assess(copy.deepcopy(grow))
        self.assertEqual(rows["resource_constraints"]["status"], "UNRESOLVED")
        self.assertIn("max_payload_bytes grows from 500 to 1000 at the component, so the assembled "
                      "subject requires more than the input bounded",
                      subsys(rows["resource_constraints"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(grow), claimed=("resource",))
        self.assertIn("The composition claims the resource facet for itself", str(caught.exception))
        concurrent = {"A": decl(resource={"max_concurrency": 4}),
                      "B": decl(resource={"max_concurrency": 8})}
        rows, res = assess(copy.deepcopy(concurrent))
        self.assertIn("concurrency is declared per contract and a composition joins contracts, "
                      "never members, so no accumulated value follows from the two",
                      subsys(rows["resource_constraints"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(concurrent), claimed=("resource",))
        self.assertTrue(str(caught.exception)
                        .startswith("components.X.A>B.facets.resource.max_concurrency:"),
                        str(caught.exception))

    def test_cd_allocation_ladder_runs_opposite_to_the_delivery_ladders(self):
        enum = tuple(schema_facets()["resource"]["properties"]["allocation"]["enum"])
        self.assertLess(enum.index("static"), enum.index("dynamic"))
        weakening = {"A": decl(resource={"allocation": "static"}),
                     "B": decl(resource={"allocation": "dynamic"})}
        rows, res = assess(copy.deepcopy(weakening))
        self.assertEqual(rows["allocation"]["status"], "UNRESOLVED")
        self.assertIn("the schema declares this field tightest first, so a higher value is the "
                      "weaker promise", subsys(rows["allocation"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(weakening), claimed=("resource",))
        message = str(caught.exception)
        self.assertIn("the incoming contract states static and the outgoing contract states only "
                      "dynamic", message)
        self.assertIn("The composition claims the resource facet for itself", message)
        # The opposite direction is a strengthening: reported, never refused as agreement.
        rows, res = assess({"A": decl(resource={"allocation": "dynamic"}),
                            "B": decl(resource={"allocation": "static"})})
        self.assertEqual(rows["allocation"]["status"], "UNRESOLVED")
        self.assertIn("a promise the input never stated", subsys(rows["allocation"])["reason"])


class TimingAndFailure(unittest.TestCase):
    """timing, failure_responses and clock-free timing fields."""

    def test_cd_timing_can_be_relaxed_only_unclaimed_and_never_strengthened(self):
        enum = tuple(schema_facets()["timing"]["properties"]["class"]["enum"])
        self.assertLess(enum.index("hard"), enum.index("soft"),
                        "the schema stopped ordering timing classes strictest first")
        relax = {"A": decl(timing={"class": "hard"}), "B": decl(timing={"class": "soft"})}
        rows, res = assess(copy.deepcopy(relax))
        self.assertEqual(rows["timing"]["status"], "UNRESOLVED")
        self.assertIn("the incoming class hard leaves the component as soft",
                      subsys(rows["timing"])["reason"])
        self.assertIn("so the obligation is relaxed on the way out", subsys(rows["timing"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(relax), claimed=("timing",))
        self.assertIn("The composition claims the timing facet for itself", str(caught.exception))
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(timing={"class": "soft"}), "B": decl(timing={"class": "hard"})})
        self.assertIn("a component cannot strengthen a timing class it does not receive",
                      str(caught.exception))

    def test_cd_numeric_timing_changes_are_not_comparable_without_their_origin(self):
        pair = {"A": decl(timing={"deadline_ns": 100}), "B": decl(timing={"deadline_ns": 200})}
        rows, res = assess(copy.deepcopy(pair))
        self.assertEqual(rows["timing"]["status"], "UNRESOLVED")
        self.assertIn("deadline_ns changes from 100 to 200", subsys(rows["timing"])["reason"])
        self.assertIn("profiles.md:32 measures a deadline from the entity that produces the data",
                      subsys(rows["timing"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(pair), claimed=("timing",))
        self.assertTrue(str(caught.exception)
                        .startswith("components.X.A>B.facets.timing.deadline_ns:"),
                        str(caught.exception))

    def test_cd_failure_responses_are_claimed_per_field_not_per_dimension(self):
        missed = {"A": decl(timing={"on_miss": "reject"}), "B": decl(timing={"on_miss": "degrade"})}
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(missed), claimed=("timing",))
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.timing.on_miss:"), message)
        self.assertIn("the response to a missed obligation changes from reject to degrade at the "
                      "component", message)
        self.assertIn("profiles.md:36 binds a failure response to the physical system it acts on",
                      message)
        self.assertIn("The composition claims the timing facet for itself", message)
        # A partition-only change is claimed by the distribution facet, not by the dimension's own
        # timing facet: claiming timing leaves it an open obligation, and the refusal it does trigger
        # carries no timing-claim sentence.
        partition = {"A": decl(timing={"on_miss": "reject"}, distribution={"partition": "reject"}),
                     "B": decl(timing={"on_miss": "reject"}, distribution={"partition": "local_fallback"})}
        rows, res = assess(copy.deepcopy(partition), claimed=("timing",))
        self.assertEqual(rows["failure_responses"]["status"], "UNRESOLVED")
        self.assertEqual(seam_row(rows["failure_responses"])["verdict"], "differs")
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(partition), claimed=("distribution",))
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.distribution.partition:"),
                        message)
        self.assertIn("profiles.md:36 binds a failure response", message)
        self.assertNotIn("The composition claims the timing facet for itself", message)
        agreed = {"A": decl(timing={"on_miss": "reject"}, distribution={"partition": "reject"}),
                  "B": decl(timing={"on_miss": "reject"}, distribution={"partition": "reject"})}
        rows, res = assess(copy.deepcopy(agreed))
        self.assertEqual(rows["failure_responses"]["status"], "COMPATIBLE")


class StateAndClock(unittest.TestCase):
    """state_transitions and clock_domains: the unconditional flips and the domain rules."""

    def test_cd_state_mode_flip_is_refused_before_any_claim_is_considered(self):
        with self.assertRaises(InvalidContract) as caught:
            assess({"A": decl(state={"mode": "stateful"}), "B": decl(state={"mode": "stateless"})})
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.state.mode:"), message)
        self.assertIn("the state discipline flips from stateful to stateless across one component",
                      message)
        self.assertIn("profiles.md:48 rejects a state-mode contradiction rather than resolving it "
                      "by precedence", message)
        rows, res = assess({"A": decl(state={"mode": "stateful"}), "B": decl(state={"mode": "stateful"})})
        self.assertEqual(rows["state_transitions"]["status"], "COMPATIBLE")

    def test_cd_state_policy_changes_are_open_until_the_state_claim(self):
        state = schema_facets()["state"]
        properties = [dict(spec.get("properties") or {}) for spec in [state] + list(state.get("oneOf") or ())]
        merged = {}
        for entry in properties:
            merged.update(entry)
        self.assertEqual(tuple(merged["persistence"]["enum"]), ("volatile", "durable"))
        self.assertEqual(tuple(merged["recovery"]["enum"]), ("reset", "restore", "reconcile"))
        pair = {"A": decl(state={"persistence": "volatile"}),
                "B": decl(state={"persistence": "durable"})}
        rows, res = assess(copy.deepcopy(pair))
        self.assertEqual(rows["state_transitions"]["status"], "UNRESOLVED")
        self.assertIn("state persistence is declared volatile on the input and durable on the output; "
                      "nothing in the pins says which declaration survives the crossing",
                      subsys(rows["state_transitions"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(pair), claimed=("state",))
        self.assertTrue(str(caught.exception)
                        .startswith("components.X.A>B.facets.state.persistence:"),
                        str(caught.exception))
        self.assertIn("The composition claims the state facet for itself", str(caught.exception))
        rows, res = assess({"A": decl(state={"recovery": "reset"}),
                            "B": decl(state={"recovery": "reconcile"})})
        self.assertIn("state recovery is declared reset on the input and reconcile on the output",
                      subsys(rows["state_transitions"])["reason"])

    def test_cd_clock_domains_refuse_two_identities_and_bind_the_kind_to_the_claim(self):
        clocks = {"A": decl(timing={"clock": {"id": "a", "kind": "monotonic"}}),
                  "B": decl(timing={"clock": {"id": "b", "kind": "monotonic"}})}
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(clocks))
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.X.A>B.facets.timing.clock:"), message)
        self.assertIn("the incoming contract stamps its data from clock domain 'a' and the outgoing "
                      "contract reads 'b'; one identifier names one domain", message)
        kinded = {"A": decl(timing={"clock": {"id": "a", "kind": "monotonic"}}),
                  "B": decl(timing={"clock": {"id": "a", "kind": "system"}})}
        rows, res = assess(copy.deepcopy(kinded))
        self.assertEqual(rows["clock_domains"]["status"], "UNRESOLVED")
        self.assertIn("a domain the composition carries an obligation about has to be one domain "
                      "of one kind", subsys(rows["clock_domains"])["reason"])
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(kinded), claimed=("timing",))
        self.assertIn("The composition claims the timing facet for itself", str(caught.exception))


class Statuses(unittest.TestCase):
    """The four report states stay four: nothing met, one side stated, several unmet, compared."""

    def test_cd_declared_only_unresolved_and_not_assessed_are_three_different_findings(self):
        self.assertEqual(DIMENSION_STATUSES[0], "NOT_ASSESSED",
                         "the roll-up reads the weakest status first; reordering inverts it")
        rows, res = assess({"A": decl(delivery={"reliability": "reliable"}), "B": decl()})
        self.assertEqual(rows["reliability"]["status"], "DECLARED_ONLY")
        self.assertIn("only A states a delivery obligation in this subsystem and nothing meets it "
                      "here, so the dimension was never evaluated",
                      subsys(rows["reliability"])["reason"])
        self.assertEqual(opens(res, "reliability")[0]["status"], "DECLARED_ONLY")
        rows, res = assess({"A": decl(delivery={"reliability": "reliable"}),
                            "B": decl(delivery={"reliability": "best_effort"})}, seams=[])
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")
        self.assertIn("A, B each state the obligation and no component crossing compares them, so "
                      "the review has seen declarations and not a comparison",
                      subsys(rows["reliability"])["reason"])
        rows, res = assess({"A": decl(), "B": decl()})
        self.assertEqual(rows["reliability"]["status"], "NOT_ASSESSED")
        self.assertIn("no contract of this subsystem declares delivery.reliability; the review "
                      "cannot report it as held", subsys(rows["reliability"])["reason"])
        clocked = {"A": decl(timing={"clock": {"id": "a"}}), "B": decl(timing={})}
        rows, res = assess(clocked)
        self.assertEqual(rows["clock_domains"]["status"], "DECLARED_ONLY")

    def test_cd_the_rollup_takes_the_weakest_subsystem_not_the_strongest(self):
        rows, res = assess({"A": decl(delivery={"reliability": "reliable"}),
                            "B": decl(delivery={"reliability": "reliable"}),
                            "C": decl(), "D": decl()},
                           seams=SEAM + [OTHER_SEAM],
                           scopes={"A": "subsystem_1", "B": "subsystem_1",
                                   "C": "subsystem_2", "D": "subsystem_2"})
        self.assertEqual(rows["reliability"]["status"], "NOT_ASSESSED")
        self.assertEqual([(entry["scope"], entry["status"]) for entry in rows["reliability"]["per_subsystem"]],
                         [("subsystem_1", "COMPATIBLE"), ("subsystem_2", "NOT_ASSESSED")])
        self.assertEqual([(entry["scope"], entry["status"]) for entry in opens(res, "reliability")],
                         [("subsystem_2", "NOT_ASSESSED")],
                         "a compatible subsystem must not silence the open one")

    def test_cd_full_agreement_across_the_report_leaves_the_rollup_empty(self):
        both = decl(delivery={"reliability": "reliable", "ordering": "total", "overflow": "reject",
                              "deduplication": "idempotent"},
                    resource={"max_payload_bytes": 1000, "max_memory_bytes": 2000,
                              "max_concurrency": 4, "allocation": "static"},
                    timing={"class": "hard", "deadline_ns": 100, "period_ns": 10, "jitter_ns": 1,
                            "clock": {"id": "clk", "kind": "monotonic"}},
                    distribution={"partition": "reject"}, state={"mode": "stateful"})
        rows, res = assess({"A": copy.deepcopy(both), "B": copy.deepcopy(both)})
        self.assertEqual(res["unresolved"], [])
        for name in DIMENSIONS:
            with self.subTest(dimension=name):
                self.assertEqual(rows[name]["status"], "COMPATIBLE")
        self.assertEqual(rows["unresolved_obligations"]["decided_by"], ["dimensions"])

    def test_cd_a_cited_transformation_explains_a_change_but_never_a_claimed_contradiction(self):
        pair = {"A": decl(delivery={"reliability": "reliable"}),
                "B": decl(delivery={"reliability": "best_effort"})}
        rows, res = assess(copy.deepcopy(pair), transformations={("A", "B"): ["Carry1"]})
        self.assertEqual(rows["reliability"]["status"], "COMPATIBLE")
        seam = seam_row(rows["reliability"])
        self.assertEqual(seam["verdict"], "explained")
        self.assertIn("the flow model cites Carry1 as the transformation across this seam, which is "
                      "where the model states the change of reliability", seam["reason"])
        self.assertIn("contracts.Carry1", seam["decided_by"])
        self.assertEqual(opens(res, "reliability"), [])
        # A contradicts-class change (weakening under a claim) is refused even with a citation: an
        # explanation states what changed, it does not retire the obligation the review took on.
        with self.assertRaises(InvalidContract) as caught:
            assess(copy.deepcopy(pair), claimed=("delivery",),
                   transformations={("A", "B"): ["Carry1"]})
        self.assertIn(WEAKEN_CLAIM, str(caught.exception))


class EndToEnd(unittest.TestCase):
    """The assessment is wired into the real review: checked-in examples and claimed profiles."""

    def test_cd_mixed_system_reports_every_dimension_with_derived_statuses(self):
        graph = load(EX / "compositions" / "mixed_system.json")
        docs = [contract(name) for name in ("embedded_speed", "ai_perception", "fleet_events",
                                            "external_observation")]
        result = validate_composition(graph, docs)
        rows = {row["dimension"]: row for row in result["compatibility"]}
        self.assertEqual(list(rows), list(DIMENSIONS))
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        for name, row in rows.items():
            with self.subTest(dimension=name):
                self.assertIn(row["status"], DIMENSION_STATUSES)
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")
        for name in ("ordering", "overflow", "deduplication"):
            self.assertEqual(rows[name]["status"], "COMPATIBLE")
        self.assertEqual(rows["unresolved_obligations"]["status"], "UNRESOLVED")
        open_entries = rows["unresolved_obligations"]["open"]
        self.assertTrue(open_entries)
        self.assertEqual({entry["status"] for entry in open_entries} - {"COMPATIBLE"},
                         {entry["status"] for entry in open_entries},
                         "the roll-up reports a passed dimension as open")
        self.assertTrue([entry for entry in rows["reliability"]["per_subsystem"]
                         if entry["status"] == "UNRESOLVED"],
                        "the dimension status must be carried by a named subsystem row")
        self.assertEqual({entry["scope"] for entry in rows["reliability"]["per_subsystem"]},
                         set(result["subsystems"]["assignment"].values()))
        self.assertIn("components.Compute.Speed>Perception", rows["reliability"]["seams"][0]["seam"])
        # runtime and deployment authority stay where the review said they stay.
        self.assertEqual(result["runtime_conformance"], "NOT_ASSESSED")
        self.assertEqual(result["deployment_eligibility"], "NOT_ASSESSED")

    def test_cd_a_claimed_profile_raises_the_assessment_bar_through_the_whole_review(self):
        fleet_delivery = contract("fleet_events")["facets"]["delivery"]

        def twin(reliability, version):
            document = contract("stateful_config")
            document["version"] = version
            document["facets"]["delivery"] = dict(fleet_delivery, reliability=reliability)
            document["members"]["set_mode"]["outcomes"] = ["accepted", "succeeded"]
            return document

        def review(profiles):
            documents = {"A": twin("reliable", "1.0.1"), "B": twin("best_effort", "1.0.2")}
            pins = {alias: {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}
                    for alias, doc in documents.items()}
            graph = {"format": COMPOSITION_FORMAT, "id": "org.example.composition_review",
                     "version": "1.0.0",
                     "description": "Synthetic review graph; no runtime or approval claim.",
                     "contracts": pins,
                     "components": {"Pub": {"provides": ["A"], "requires": []},
                                    "Bridge": {"provides": ["B"], "requires": ["A"]},
                                    "Sink": {"provides": [], "requires": ["B"]}},
                     "connections": [{"provider": "Pub", "consumer": "Bridge", "contract": "A"},
                                     {"provider": "Bridge", "consumer": "Sink", "contract": "B"}]}
            if profiles:
                graph["profiles"] = profiles
            return graph, list(documents.values())

        graph, docs = review(None)
        result = validate_composition(graph, docs)
        rows = {row["dimension"]: row for row in result["compatibility"]}
        self.assertEqual(result["status"], "VALID_REVIEW_GRAPH")
        self.assertEqual(rows["reliability"]["status"], "UNRESOLVED")
        # asynchronous requires the delivery facet, so the review now claims it for itself and the
        # same weakening crosses from open obligation to refusal inside the real review.
        graph, docs = review(["asynchronous"])
        with self.assertRaises(InvalidContract) as caught:
            validate_composition(graph, docs)
        message = str(caught.exception)
        self.assertTrue(message.startswith("components.Bridge.A>B.facets.delivery.reliability:"),
                        message)
        self.assertIn(WEAKEN_CLAIM, message)


if __name__ == "__main__":
    unittest.main()
