"""Granular composition compatibility assessment: eleven separately reported dimensions.

OAIF-004. ``oaif/composition.py`` answers whether pinned declarations contradict each other, and it
has always been able to say that about a handful of things: a timing class that cannot strengthen an
input, a freshness limit that cannot widen, a payload bound that cannot shrink, a state mode that
cannot flip, a clock identifier that cannot name two domains. That is not a compatibility assessment
of an assembled system: a reader could not say which question the review actually answered, and a
dimension nobody compared read as a dimension nobody worried about.

This module reports each of the eleven dimensions named in the finding separately, and it keeps four
states apart where a boolean would collapse them:

    COMPATIBLE      two declarations met and agreed, or the difference is explained by a
                    transformation the flow model cites, so the comparison actually ran;
    DECLARED_ONLY   one side of a subsystem states the policy and nothing met it, so the dimension
                    was never evaluated;
    UNRESOLVED      declarations met and differed in a way this reviewer has no ordering for, or
                    several pins state the policy and no component crossing compares them;
    NOT_ASSESSED    no declaration in the subsystem states anything the dimension can read.

Only ``COMPATIBLE`` is a passed dimension, and it requires a comparison that ran: a dimension is never
satisfied because nothing contradicted it. Every other status contributes an entry to
``unresolved_obligations``, which is the eleventh dimension and the roll-up of the other ten.

A difference may still be a contradiction, and a contradiction stops the review. Two classes are
refused unconditionally, because a specification sentence refuses them rather than a ranking this
module would be inventing: a state discipline that flips inside one component (profiles.md:48, which
``oaif.composition.check_seam`` already refuses at the same seam) and an overflow policy that destroys
data the input promised to admit (profiles.md:33 places the overflow response on the queue that holds
the data). Everything else is refused when the composition claims the facet for itself, which is the
reading ``check_seam_declarations`` already applies to a facet one side of a seam omits: a profile the
review names in its own document is the review's obligation, and a seam that changes that policy in
either direction leaves an obligation the review took on and cannot show. Where the schema declares no
order at all -- an ``overflow`` change from ``block_bounded`` to ``reject`` -- this module reports the
change instead of inventing a ladder.
"""
from __future__ import annotations

from .composition_scopes import facet_group, scope_members
from .contract import fail, read_local_schema

# The eleven dimensions, in the order the finding lists them. The report keeps this order so a reader
# compares one review to the next without re-learning a layout.
DIMENSIONS = ("reliability", "ordering", "overflow", "deduplication", "resource_constraints",
              "allocation", "timing", "failure_responses", "state_transitions", "clock_domains",
              "unresolved_obligations")
# Weakest evidence first: a roll-up takes the least-assessed subsystem, never the most.
DIMENSION_STATUSES = ("NOT_ASSESSED", "UNRESOLVED", "DECLARED_ONLY", "COMPATIBLE")
_DELIVERY = "delivery"
_RESOURCE = "resource"
_TIMING = "timing"
_STATE = "state"
_DISTRIBUTION = "distribution"
# What each dimension reads, as facet.field pairs the interface schema must still declare. A
# dimension whose facet disappears is refused by _field_spec(), not silently emptied.
DIMENSION_READS = {
    "reliability": ((_DELIVERY, "reliability"),),
    "ordering": ((_DELIVERY, "ordering"),),
    "overflow": ((_DELIVERY, "overflow"),),
    "deduplication": ((_DELIVERY, "deduplication"),),
    "resource_constraints": ((_RESOURCE, "max_payload_bytes"), (_RESOURCE, "max_memory_bytes"),
                             (_RESOURCE, "max_concurrency")),
    "allocation": ((_RESOURCE, "allocation"),),
    "timing": ((_TIMING, "class"), (_TIMING, "deadline_ns"), (_TIMING, "period_ns"),
               (_TIMING, "jitter_ns")),
    "failure_responses": ((_TIMING, "on_miss"), (_DISTRIBUTION, "partition")),
    "state_transitions": ((_STATE, "mode"), (_STATE, "persistence"), (_STATE, "recovery")),
    "clock_domains": ((_TIMING, "clock"),),
    "unresolved_obligations": (),
}
# The facet a claim raises the bar with, per dimension: a composition that claims a profile requiring
# this facet is refused where a seam of that facet changes without an explanation.
DIMENSION_FACET = {name: reads[0][0] if reads else None for name, reads in DIMENSION_READS.items()}
# Document-anchored enum members this module reasons about. Anchoring means a rename in the schema
# stops the review instead of silently matching nothing.
_LOSS_PREVENTING = ("reject", "block_bounded")
_LOSS_OCCURRING = ("drop_oldest", "drop_newest")
_UNBOUNDED_WAIT = "block_bounded"
_NO_DEDUPLICATION = "none"
_HARD_CLASS = "hard"
_DATA_BOUNDS = ("max_payload_bytes", "max_memory_bytes")
# Which way a policy enum gets weaker as its index grows. The interface schema orders reliability and
# ordering weakest obligation first (best_effort before reliable, none before per_source before total)
# and allocation tightest first (static before bounded before dynamic), so those two directions differ
# and are stated here rather than assumed. tests/test_composition_dimensions.py pins each direction to
# the schema list it reads, so a reordering stops the review instead of inverting a rule.
_WEAKER_AT_HIGHER_INDEX = ("allocation",)
_WEAKER_AT_LOWER_INDEX = ("reliability", "ordering")


def _facet_properties() -> dict:
    properties = read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]
    if not properties:
        fail("facets", "the interface schema declares no facet properties to assess")
    return properties


def _field_spec(facet: str, field: str) -> dict:
    """The schema declaration of one facet field, across a plain group or a variant group."""
    properties = _facet_properties()
    if facet not in properties:
        fail("facets." + facet, "this reviewer reads a facet the schema no longer declares: " + facet)
    spec = properties[facet]
    if field in (spec.get("properties") or {}):
        return spec["properties"][field]
    for variant in spec.get("oneOf") or ():
        if field in (variant.get("properties") or {}):
            return variant["properties"][field]
    fail("facets." + facet + "." + field,
         "this reviewer reads a field the schema no longer declares: " + field)


def _enum(facet: str, field: str, anchored: tuple[str, ...] = ()) -> tuple[str, ...]:
    """The values a policy field declares, in schema order, after confirming the anchors still exist.

    A reviewer that ranks an enum is relying on the declaration order, so the order is checked to be a
    usable one and the values the prose rules name are checked to be present. Otherwise a rename would
    turn a refusal into a silence.
    """
    spec = _field_spec(facet, field)
    enum = spec.get("enum")
    if not enum or len(set(enum)) != len(enum):
        fail("facets." + facet + "." + field, "declares no usable enum for this reviewer to rank")
    missing = [value for value in anchored if value not in enum]
    if missing:
        fail("facets." + facet + "." + field, "this reviewer reasons about " + ", ".join(missing)
             + " which the schema no longer declares")
    return tuple(enum)


def _reads(dimension: str) -> tuple[tuple[str, str], ...]:
    for facet, field in DIMENSION_READS[dimension]:
        _field_spec(facet, field)
    return DIMENSION_READS[dimension]


def _declared(pinned: dict, alias: str, facet: str, field: str):
    """The value one declaration states for a field, or ``None`` when it states nothing."""
    return facet_group(pinned[alias], facet).get(field)


def _direction(dimension: str, facet: str, field: str, in_value, out_value) -> str:
    """``weaker`` or ``stronger`` for a difference in a field the schema orders."""
    order = _enum(facet, field)
    grows_weaker = dimension in _WEAKER_AT_HIGHER_INDEX
    lower = order.index(out_value) < order.index(in_value)
    return "stronger" if lower == grows_weaker else "weaker"


def _rank_sentence(dimension: str) -> str:
    """The sentence stating which end of a ranked field is the weaker obligation."""
    if dimension in _WEAKER_AT_LOWER_INDEX:
        return "the schema declares this field weakest first, so a lower value is the weaker promise"
    return "the schema declares this field tightest first, so a higher value is the weaker promise"


def _classify(dimension: str, facet: str, field: str, in_value, out_value,
              claimable: bool) -> tuple[str, str]:
    """Classify one field difference across a seam as an agreement, a contradiction or a change.

    Returns ``(verdict, reason)`` with verdict in ``agree`` / ``violates`` / ``differs``. The two
    unconditional refusals are the ones a specification sentence carries; every other difference is a
    contradiction only where the composition has claimed the facet, and otherwise an open obligation.
    """
    if in_value == out_value:
        return "agree", ""
    if dimension in _WEAKER_AT_HIGHER_INDEX + _WEAKER_AT_LOWER_INDEX:
        direction = _direction(dimension, facet, field, in_value, out_value)
        if direction == "weaker":
            return ("violates" if claimable else "differs"), (
                "the incoming contract states " + str(in_value) + " and the outgoing contract states "
                + "only " + str(out_value) + "; " + _rank_sentence(dimension) + ", so the policy "
                "weakens across the component, and profiles.md:3 accumulates obligations that never "
                "weaken")
        return "differs", (_out_value_note(dimension, field, in_value, out_value) + ", which is "
                           + _STRENGTHENING_PHRASE)
    if dimension == "overflow":
        _enum(facet, field, _LOSS_PREVENTING + _LOSS_OCCURRING + (_UNBOUNDED_WAIT,))
        if in_value in _LOSS_PREVENTING and out_value in _LOSS_OCCURRING:
            return "violates", ("the input admits data under overflow policy " + str(in_value)
                                + " and the output destroys it under " + str(out_value) + "; a queue "
                                  "policy that loses data cannot be the answer to a policy that "
                                  "promised not to, and profiles.md:33 places the overflow response "
                                  "on the queue that holds the data")
        return ("violates" if claimable else "differs"), (
            "the overflow policy changes from " + str(in_value) + " to " + str(out_value) + " inside "
            "one component; the schema declares no order between these values, so this reviewer "
            "reports the change instead of ranking it")
    if dimension == "deduplication":
        _enum(facet, field, (_NO_DEDUPLICATION,))
        return ("violates" if claimable else "differs"), (
            "deduplication changes from " + str(in_value) + " to " + str(out_value) + " across the "
            "component; a repeat the input treats as meaningful can be swallowed by the output, and a "
            "repeat the input treats as a duplicate can be delivered twice, which no declaration here "
            "settles")
    if dimension == "failure_responses":
        return ("violates" if claimable else "differs"), (
            "the response to a missed obligation changes from " + str(in_value) + " to "
            + str(out_value) + " at the component; profiles.md:36 binds a failure response to the "
              "physical system it acts on, so the review cannot say which side of the seam answers "
              "for the crossing")
    if dimension == "state_transitions":
        if field == "mode":
            return "violates", ("the state discipline flips from " + str(in_value) + " to "
                                + str(out_value) + " across one component; profiles.md:48 rejects a "
                                  "state-mode contradiction rather than resolving it by precedence")
        return ("violates" if claimable else "differs"), (
            "state " + field + " is declared " + str(in_value) + " on the input and "
            + str(out_value) + " on the output; nothing in the pins says which declaration survives "
              "the crossing")
    if dimension == "resource_constraints":
        if field in _DATA_BOUNDS and isinstance(in_value, int) and isinstance(out_value, int):
            if out_value < in_value:
                return "violates", ("the outgoing contract bounds " + field + " at " + str(out_value)
                                    + " while the input permits " + str(in_value) + "; a component "
                                      "cannot hold the data its input is allowed to produce inside a "
                                      "smaller declared limit")
            return ("violates" if claimable else "differs"), (
                field + " grows from " + str(in_value) + " to " + str(out_value) + " at the component, "
                "so the assembled subject requires more than the input bounded")
        return ("violates" if claimable else "differs"), (
            "the " + field + " requirement changes from " + str(in_value) + " to " + str(out_value)
            + " at the component; concurrency is declared per contract and a composition joins "
              "contracts, never members, so no accumulated value follows from the two")
    if dimension == "timing":
        if field == "class":
            order = _enum(facet, field, (_HARD_CLASS,))
            if order.index(out_value) < order.index(in_value):
                return "violates", ("the incoming class " + str(in_value) + " leaves the component as "
                                    + str(out_value) + "; the schema orders the classes strictest "
                                    "first, and a component cannot strengthen a timing class it does "
                                    "not receive")
            return ("violates" if claimable else "differs"), (
                "the incoming class " + str(in_value) + " leaves the component as " + str(out_value)
                + "; the schema orders the classes strictest first, so the obligation is relaxed on "
                  "the way out")
        return ("violates" if claimable else "differs"), (
            field + " changes from " + str(in_value) + " to " + str(out_value) + "; profiles.md:32 "
            "measures a deadline from the entity that produces the data, so two different values "
            "across a component are not comparable without knowing each origin")
    if dimension == "clock_domains":
        return "violates", "the clock declaration changes across the component"
    return "differs", field + " differs between the two sides of the seam"


_STRENGTHENING_PHRASE = ("a promise the input never stated, which nothing in the pins shows the "
                         "component can hold")


def _out_value_note(dimension: str, field: str, in_value, out_value) -> str:
    """The sentence naming a strengthening, in the vocabulary the two declarations use."""
    del dimension
    return "the outgoing contract states " + str(out_value) + " where the input stated " + str(in_value)


def _clocks(pinned: dict, alias: str) -> dict:
    clock = facet_group(pinned[alias], _TIMING).get("clock")
    return clock if isinstance(clock, dict) else {}


def _compare_clock(seam: dict, pinned: dict, claimable: bool) -> tuple[str, str]:
    """Compare the clock domain two sides of a seam stamp their data with."""
    incoming, outgoing = _clocks(pinned, seam["from"]), _clocks(pinned, seam["to"])
    if not incoming or not outgoing:
        return "silent", ""
    if incoming.get("id") != outgoing.get("id"):
        return "violates", ("the incoming contract stamps its data from clock domain "
                            + repr(incoming.get("id")) + " and the outgoing contract reads "
                            + repr(outgoing.get("id")) + "; one identifier names one domain, and "
                              "timestamps from two of them are not comparable without a declared "
                              "remapping")
    if incoming.get("kind") != outgoing.get("kind"):
        return ("violates" if claimable else "differs"), (
            "both sides name clock " + repr(incoming.get("id")) + " but declare it as "
            + str(incoming.get("kind")) + " and " + str(outgoing.get("kind")) + "; a domain the "
            "composition carries an obligation about has to be one domain of one kind")
    return "agree", ""


def _verdicts(dimension: str, pinned: dict, seams: list[dict], claimed_facets: tuple[str, ...],
              transformations: dict) -> list[dict]:
    """Run every seam comparison a dimension can make, refusing the contradictions it finds."""
    facet = DIMENSION_FACET[dimension]
    claimable = bool(facet) and facet in claimed_facets
    rows = []
    for seam in seams:
        evidence = [seam["from"], seam["to"]]
        if dimension == "clock_domains":
            verdict, reason = _compare_clock(seam, pinned, claimable)
            where = seam["seam"] + ".facets.timing.clock"
            if verdict == "silent":
                continue
        else:
            where = seam["seam"]
            verdicts, reasons, compared = [], [], []
            for read_facet, field in _reads(dimension):
                in_value = _declared(pinned, seam["from"], read_facet, field)
                out_value = _declared(pinned, seam["to"], read_facet, field)
                if in_value is None or out_value is None:
                    continue
                verdict, reason = _classify(dimension, read_facet, field, in_value, out_value,
                                            read_facet in claimed_facets)
                compared.append((read_facet, field))
                if verdict == "differs":
                    covered = transformations.get((seam["from"], seam["to"])) or []
                    if covered:
                        verdict, reason = "explained", ("the flow model cites " + ", ".join(covered)
                                                        + " as the transformation across this seam, "
                                                          "which is where the model states the change "
                                                          "of " + field)
                        evidence = evidence + list(covered)
                if verdict != "agree":
                    verdicts.append(verdict)
                    reasons.append(reason)
                where = seam["seam"] + ".facets." + read_facet + "." + field
            if not compared:
                continue
            verdict = ("violates" if "violates" in verdicts
                       else "differs" if "differs" in verdicts
                       else "explained" if "explained" in verdicts else "agree")
            reason = " ".join(reasons)
        if verdict == "violates":
            fail(where, reason + (" The composition claims the " + str(facet) + " facet for itself, so "
                                  "a seam that changes it takes on an obligation the review has "
                                  "declared." if claimable else ""))
        rows.append({"seam": seam["seam"], "component": seam["component"], "from": seam["from"],
                     "to": seam["to"], "verdict": verdict, "reason": reason,
                     "decided_by": [where] + ["contracts." + alias for alias in evidence]})
    return rows


def _declared_aliases(dimension: str, pinned: dict, aliases: list[str]) -> list[str]:
    if dimension == "clock_domains":
        return sorted(alias for alias in aliases if _clocks(pinned, alias))
    return sorted(alias for alias in aliases
                  if any(_declared(pinned, alias, facet, field) is not None
                         for facet, field in _reads(dimension)))


def assess_compatibility(pinned: dict, scopes: dict[str, str], seams: list[dict],
                         *, claimed_facets: tuple[str, ...] = (),
                         transformations: dict | None = None) -> dict:
    """Assess all eleven dimensions over the seams and subsystems of one composition review.

    ``seams`` comes from ``oaif.composition_scopes.seam_inventory`` (the same pairs ``check_seam``
    walked, named the same way), ``claimed_facets`` is the facet set the composition's own profile
    list requires, and ``transformations`` maps a ``(from, to)`` contract pair to the flow-model
    transformation identifiers that state what changes there. Raises ``InvalidContract`` for a
    contradiction; otherwise returns one row per dimension with per-subsystem detail, the artifact
    that decided each status, and the roll-up of every obligation the assessment leaves open.
    """
    transformations = transformations or {}
    by_scope: dict[str, list[str]] = scope_members(scopes)
    rows = []
    unresolved: list[dict] = []
    for dimension in DIMENSIONS:
        if dimension == "unresolved_obligations":
            continue
        verdicts = _verdicts(dimension, pinned, seams, claimed_facets, transformations)
        detail = []
        statuses = []
        for scope, aliases in sorted(by_scope.items()):
            in_scope = [row for row in verdicts if scopes.get(row["from"]) == scope
                        or scopes.get(row["to"]) == scope]
            compared = [row for row in in_scope if row["verdict"] in ("agree", "explained")]
            changed = [row for row in in_scope if row["verdict"] == "differs"]
            stated = _declared_aliases(dimension, pinned, aliases)
            if compared and not changed:
                status = "COMPATIBLE"
            elif changed or len(stated) > 1:
                status = "UNRESOLVED"
            elif len(stated) == 1:
                status = "DECLARED_ONLY"
            else:
                status = "NOT_ASSESSED"
            reasons = [row["reason"] for row in changed]
            if status == "DECLARED_ONLY":
                reasons.append("only " + ", ".join(stated) + " states a "
                               + str(DIMENSION_FACET[dimension]) + " obligation in this subsystem and "
                                 "nothing meets it here, so the dimension was never evaluated")
            if status == "NOT_ASSESSED":
                reasons.append("no contract of this subsystem declares "
                               + (", ".join(".".join(pair) for pair in _reads(dimension)) or "anything "
                                  "this dimension reads") + "; the review cannot report it as held")
            if status == "UNRESOLVED" and not changed:
                reasons.append(", ".join(stated) + " each state the obligation and no component "
                               "crossing compares them, so the review has seen declarations and not a "
                               "comparison")
            detail.append({"scope": scope, "contracts": aliases, "status": status,
                           "declared_by": stated,
                           "compared_by": [row["seam"] for row in compared],
                           "changed_by": [row["seam"] for row in changed],
                           "reason": " ".join(reasons)})
            statuses.append(status)
            if status != "COMPATIBLE":
                unresolved.append({"dimension": dimension, "scope": scope, "status": status,
                                   "reads": [".".join(pair) for pair in _reads(dimension)],
                                   "reason": " ".join(reasons)})
        rollup = min(statuses, key=DIMENSION_STATUSES.index) if statuses else "NOT_ASSESSED"
        rows.append({"dimension": dimension, "status": rollup,
                     "reads": [".".join(pair) for pair in _reads(dimension)],
                     "facet": DIMENSION_FACET[dimension], "per_subsystem": detail,
                     "seams": verdicts,
                     "decided_by": sorted({artifact for row in detail
                                           for artifact in (row["compared_by"] + row["changed_by"])})
                                          or ([f"contracts.{alias}" for alias in
                                                _declared_aliases(dimension, pinned, sorted(pinned))]
                                              or ["composition.graph"])})
    rows.append({"dimension": "unresolved_obligations",
                 "status": "COMPATIBLE" if not unresolved else "UNRESOLVED",
                 "reads": [], "facet": None, "per_subsystem": [],
                 "decided_by": sorted({row["dimension"] for row in unresolved}) or ["dimensions"],
                 "open": unresolved})
    return {"dimensions": rows, "unresolved": unresolved}
