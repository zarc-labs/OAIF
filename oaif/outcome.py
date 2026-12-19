"""The closed common outcome categories and their contract-side declaration checks.

No wire code, transport status, retry, correlation or deadline rule is defined here:
specification/core.md:77 assigns those to the relevant binding.
"""
from .contract import fail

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
ACCEPTANCE = ("accepted", "rejected")
COMPLETION = ("succeeded", "failed", "cancelled")
# core.md:71-75: a property read returns a value or error, an operation and an action have
# outcomes. An event is a fact notification with "no implied request/result" and a stream is
# a series of samples, so those two kinds declare no outcome set.
OUTCOME_KINDS = ("property", "operation", "action")

def check(category, where: str) -> str:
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
    if category in (ACCEPTANCE if phase == "acceptance" else COMPLETION):
        return True
    return category not in ACCEPTANCE and category not in COMPLETION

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
