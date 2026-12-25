"""The closed common outcome categories and their contract-side declaration checks.

No wire code, transport status, retry, correlation or deadline rule is defined here:
specification/core.md:77 assigns those to the relevant binding.
"""
from .contract import fail, read_local_schema

# specification/core.md:77 enumerates the common outcome categories, in the order below.
# This dictionary is the single authority for that vocabulary in the reference tool:
# schemas/interface.schema.json repeats the same list in `$defs.outcome.enum` and
# tests/test_outcome.py refuses any drift between the specification sentence, this code and
# that schema. Meanings are derived from the cited sentences; they state what an author
# declares, never that an implementation produced anything, and they are not a conformance,
# qualification or approval claim.
OUTCOMES = {
    # core.md:72 gives the acceptance/terminal split for an operation; core.md:73 gives
    # "terminal success/failure/cancellation; distinct acceptance/rejection and completion"
    # for an action. Those are the only categories the specification assigns a phase to.
    "accepted": "the request was admitted; an asynchronous member returns acceptance or handle semantics before its later terminal outcome",
    "succeeded": "the interaction completed successfully",
    "rejected": "the request was refused; distinct from the completion of an accepted request",
    "failed": "the interaction completed unsuccessfully",
    "cancelled": "the interaction terminated by cancellation; best effort unless a binding guarantees stronger behavior and never a guarantee of undo",
    # The remaining categories report why no result was obtained. core.md:77 leaves their
    # wire code, retries, correlation, cancellation races, deadline handling and result
    # retrieval to the relevant binding, so no phase is assigned to them here.
    "timeout": "the declared deadline elapsed before the required observable result",
    "unavailable": "the member or its data cannot be served now; an omitted optional member is advertised unavailable, never offered as partially conforming",
    "invalid": "the request or value does not satisfy the declared model; no conversion by coercion is applied",
    "unauthorized": "the independently enforced boundary refused the request; allowed access does not imply authorization",
    "stale": "the observation exceeds the declared freshness limit; reliable delivery does not override stale-data refusal",
    "unsupported": "the target does not provide the declared semantics, so it must not be activated as a conforming member",
    "conflict": "the declarations cannot all be satisfied; contradictions are rejected rather than resolved by precedence",
}
CATEGORIES = tuple(OUTCOMES)
# The acceptance/terminal split, assigned once per category instead of listed as two tuples:
# core.md:72 gives the acceptance/terminal split for an operation and core.md:73 gives "terminal
# success/failure/cancellation; distinct acceptance/rejection and completion" for an action, while
# core.md:77 leaves the remaining categories unphased. Every phase tuple below is a projection of
# this one map, so the phase of a category cannot be stated twice and then disagree.
PHASES = {"accepted": "acceptance", "rejected": "acceptance",
          "succeeded": "completion", "failed": "completion", "cancelled": "completion"}
PHASE_NAMES = ("acceptance", "completion")
ACCEPTANCE = tuple(c for c in CATEGORIES if PHASES.get(c) == "acceptance")
COMPLETION = tuple(c for c in CATEGORIES if PHASES.get(c) == "completion")
UNPHASED = tuple(c for c in CATEGORIES if c not in PHASES)


def _check_partition() -> None:
    """Refuse a phase map that no longer partitions the closed set the vocabulary owns."""
    phased = set(ACCEPTANCE) | set(COMPLETION)
    if len(ACCEPTANCE) + len(COMPLETION) != len(phased):
        fail("outcome", "the phase map assigns a category to two phases")
    if set(PHASES) - set(CATEGORIES):
        fail("outcome", "the phase map names a category the closed outcome set does not declare: "
             + ", ".join(sorted(set(PHASES) - set(CATEGORIES))))
    if not UNPHASED:
        fail("outcome", "the phase map leaves no unphased category, so core.md:77 no longer "
                        "describes this vocabulary")


_check_partition()


def member_kinds() -> tuple[str, ...]:
    """The member kinds that may declare outcomes, read from the interface schema.

    schemas/interface.schema.json declares an ``outcomes`` field inside the property, operation
    and action variants of ``$defs.member`` and not inside the event and stream variants, which
    is the same split core.md:71-75 states in prose: a property read returns a value or error, an
    operation and an action have outcomes, an event is a fact notification with no implied
    request/result and a stream is a series of samples. The tuple is a projection of that shape,
    so a schema edit that moves the field is reported here rather than left to drift from the
    prose.
    """
    variants = read_local_schema("interface.schema.json")["$defs"]["member"]["oneOf"]
    kinds = tuple(sorted(v["properties"]["kind"]["const"] for v in variants
                         if "outcomes" in v.get("properties", {})))
    if not kinds:
        fail("$defs.member", "no member variant declares an outcomes field")
    if len(kinds) == len(variants):
        fail("$defs.member", "every member variant declares outcomes, so no kind is left without "
                             "an outcome declaration")
    return kinds


OUTCOME_KINDS = member_kinds()

def check(category: object, where: str) -> str:
    """Return one outcome category, refusing a missing or unlisted one."""
    if category is None or category == "":
        fail(where, "an outcome category is required; the common set is "+", ".join(CATEGORIES))
    if not isinstance(category, str):
        fail(where, "outcome category must be a string")
    if category not in OUTCOMES:
        fail(where, f"unknown outcome category {category[:80]!r}; the closed set is "+", ".join(CATEGORIES))
    return category

def reported_at(category: str, phase: str) -> bool:
    """True when a category can be observed in the acceptance or completion phase."""
    if not isinstance(category, str):
        fail("outcome", "outcome category must be a string")
    if category not in OUTCOMES:
        fail("outcome", f"unknown outcome category {category[:80]!r}")
    if phase not in PHASE_NAMES:
        fail("outcome", "an outcome phase is "+", ".join(PHASE_NAMES)
             + f", not {str(phase)[:40]!r}")
    # A category the specification leaves unphased is reportable in either phase; core.md:77
    # assigns no phase to it, so no rule here may claim one.
    return PHASES.get(category) in (None, phase)

def check_member(member: dict, where: str) -> tuple[str, ...] | None:
    """Check an optional member outcome declaration; return it in declaration order."""
    if "outcomes" not in member:
        return None
    values = member["outcomes"]
    if not isinstance(values, list) or not values:
        fail(where+".outcomes", "an outcome declaration must be a non-empty list of categories")
    for v in values:
        check(v, where+".outcomes")
    if len(set(values)) != len(values):
        fail(where+".outcomes", "duplicate outcome category")
    if member["kind"] not in OUTCOME_KINDS:
        fail(where+".outcomes", f"{member['kind']} members declare no outcome categories")
    # core.md:71-73: a property read "returns a value or error", a synchronous operation's
    # "caller awaits terminal outcome" and an action has "terminal success/failure/
    # cancellation", so every declaration must be able to report a terminal result.
    if not any(reported_at(v, "completion") for v in values):
        fail(where+".outcomes", "an outcome declaration must include a terminal category ("+", ".join(COMPLETION)+") or a category the specification leaves unphased")
    # core.md:72-73: an asynchronous operation "returns acceptance/handle semantics and later
    # terminal outcome" and an action has "distinct acceptance/rejection and completion".
    if member["kind"] == "action" or member.get("execution") == "async":
        if not any(reported_at(v, "acceptance") for v in values):
            fail(where+".outcomes", "an asynchronous member must also declare an acceptance-phase category ("+", ".join(ACCEPTANCE)+") or an unphased category")
    return tuple(values)
