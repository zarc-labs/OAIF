"""Where a composition constraint binds: subsystem scopes, state discipline and attribution.

OAIF-001 made state persistence a scoped property instead of a review-wide one, and OAIF-003 made
an obligation's *attribution* explicit. Both need the same thing first: a determination of which
pinned contracts one behavioural constraint actually covers. That determination is this module.

The scope authority is the composition graph, because a component is the only place the model
declares two contracts to be handled together (``oaif/composition.py`` states this for the seam
rules, and ``specification/architecture.md:21`` keeps the review graph free of implicit topology).
Two pinned contracts are in one subsystem when a component names both among the roles it provides or
requires -- including two inputs of one component, because a component that consumes both has
declared one handler for both -- and subsystems are the connected groups of that relation. A contract
that never meets another is its own subsystem: ``specification/profiles.md:52`` attaches an
obligation to the entity that selects the profile requiring it, so nothing in the review may impose
one subsystem's discipline on another that it never joins.

Four scopes are where a composition constraint can bind, and this module keeps them apart:

    interface    one pinned contract's own declarations, read per contract (``subsystem_state``
                 names the declaration behind each value, and ``oaif.contract.validate`` has already
                 held the contract to its own selected profiles);
    service      the subsystem the graph assembles (``check_scoped_state`` refuses a contradiction
                 inside one subsystem and reports a difference across two as coexistence);
    component    the seam where two contracts exchange data (``oaif.composition.check_seam`` refuses
                 a discipline that flips across one component, and that refusal is unchanged);
    data-flow    one member-to-member dependency (``oaif.composition_flows.check_state_crossings``
                 refuses a crossing of two disciplines that states no boundary and no
                 transformation).

Attribution (OAIF-003) is the same discipline applied to positive obligations: an obligation the
composition claims is discharged by the contracts, members and outcomes *of the subsystem or path it
binds*, and evidence that lives only in an unrelated contract leaves the obligation undischarged
instead of being summed in. Nothing here measures a target: a discharged obligation is a declaration
found where the claim said it would be, not an observed behaviour.
"""
from __future__ import annotations

from .contract import fail, read_local_schema

# The facet group whose mode this module scopes, and the field that names it. Both are confirmed
# against the facet schema before use, so a rename stops the review instead of reading nothing.
_STATE_FACET = "state"
_MODE_KEY = "mode"
_ISOLATION_KEY = "isolation"
# A component boundary keeps two subsystems apart only at a level the interface schema ranks above a
# shared address space. The rank is the schema's own declaration order, weakest first, which
# tests/test_composition_scopes.py asserts rather than assumes.
_ISOLATING_MINIMUM = "process"


def facet_group(document: dict, name: str) -> dict:
    """One facet group of a declaration, or an empty mapping when the group is absent.

    This is the one facet reader for the composition reviewers: an empty mapping keeps every
    comparison presence-guarded, and the caller decides whether an absent group is an abstention or a
    dropped obligation (``oaif.composition.check_seam_declarations`` owns that decision).
    """
    facets = document.get("facets")
    value = facets.get(name) if isinstance(facets, dict) else None
    return value if isinstance(value, dict) else {}


def isolation_levels() -> tuple[str, ...]:
    """The component isolation levels, in the order the interface schema declares them."""
    adaptation = read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]
    if "adaptation" not in adaptation:
        fail("facets.adaptation", "the interface schema no longer declares the adaptation facet "
             "whose isolation levels scope a component boundary")
    enum = adaptation["adaptation"]["properties"][_ISOLATION_KEY]["enum"]
    if not enum or len(set(enum)) != len(enum):
        fail("facets.adaptation." + _ISOLATION_KEY,
             "the isolation vocabulary is empty or repeats a level")
    if _ISOLATING_MINIMUM not in enum:
        fail("facets.adaptation." + _ISOLATION_KEY, "this reviewer separates subsystems at isolation "
             "level " + repr(_ISOLATING_MINIMUM) + ", which the interface schema no longer declares: "
             + ", ".join(enum))
    return tuple(enum)


def isolates(level: str, where: str) -> bool:
    """Whether a declared isolation level is strong enough to keep two subsystems apart.

    The schema enumerates the levels from weakest to strongest and names no ordering, so the reading
    here is the one ``specification/architecture.md`` states: a shared address space is not a
    separation, a separate process or partition is. An unknown level stops the review.
    """
    levels = isolation_levels()
    if level not in levels:
        fail(where, f"isolation level {level!r} is not one the interface schema declares: "
             + ", ".join(levels))
    return levels.index(level) >= levels.index(_ISOLATING_MINIMUM)


def registry_state_profiles(registry: dict) -> dict[str, str]:
    """profile -> the state mode it pins, read from the profile registry rows.

    The registry is the only owner of which profile names pin a discipline; nothing here writes a
    profile name, and the modes are confirmed against the facet schema's own vocabulary.
    """
    return {name: entry["state_mode"] for name, entry in registry.items()
            if isinstance(entry, dict) and entry.get("state_mode")}


def registry_conflicts(registry: dict) -> dict[str, tuple[str, ...]]:
    """profile -> the profiles the registry says it conflicts with, in declaration order."""
    return {name: tuple(entry["conflicts_with"]) for name, entry in registry.items()
            if isinstance(entry, dict) and entry.get("conflicts_with")}


def component_roles(components: dict) -> dict[str, tuple[set[str], set[str]]]:
    """component -> (provided aliases, required aliases), exactly as the graph declares them."""
    return {name: (set(component.get("provides") or ()), set(component.get("requires") or ()))
            for name, component in components.items()}


def joined_pairs(components: dict, aliases: tuple[str, ...]) -> set[frozenset[str]]:
    """Contract-alias pairs that a component handles together, including two inputs of one component.

    A component joins every pair among the roles it names, not only an input/output pair. Two
    contracts consumed together are declared to be handled by one component, which is the shape the
    pre-OAIF-001 review-wide contradiction refused and this reviewer still refuses: the assembled
    behaviour at that component is one subject for the accumulated obligations. Directional
    obligations remain with ``oaif.composition.check_seam``, which walks only provider/consumer
    pairs; ``seam_inventory`` is that same set.
    """
    roles_by_component = component_roles(components).values()
    pairs: set[frozenset[str]] = set()
    for provided, required in roles_by_component:
        roles = sorted(alias for alias in aliases if alias in provided or alias in required)
        for index, first in enumerate(roles):
            for second in roles[index + 1:]:
                pairs.add(frozenset((first, second)))
    return pairs


def subsystem_scopes(components: dict, aliases: tuple[str, ...],
                     separated: set[frozenset[str]] | None = None) -> dict[str, str]:
    """alias -> subsystem identifier, from the component roles the graph declares.

    ``separated`` names the pairs the composition declares as joined only across an isolating
    component boundary (``oaif.composition_flows.separated_pairs`` derives it from the flow model);
    such a pair stays in the graph but does not merge its two state disciplines. The identifier is
    positional: groups are ordered by their sorted member list, so one graph yields one labelling.
    """
    separated = separated or set()
    parent = {alias: alias for alias in aliases}

    def find(alias: str) -> str:
        while parent[alias] != alias:
            parent[alias] = parent[parent[alias]]
            alias = parent[alias]
        return alias

    for pair in sorted(joined_pairs(components, aliases), key=lambda value: tuple(sorted(value))):
        if pair in separated:
            continue
        first, second = sorted(pair)
        left, right = find(first), find(second)
        if left != right:
            parent[max(left, right)] = min(left, right)
    groups: dict[str, list[str]] = {}
    for alias in sorted(aliases):
        groups.setdefault(find(alias), []).append(alias)
    scopes: dict[str, str] = {}
    for number, members in enumerate(sorted(groups.values(), key=lambda group: tuple(group)), 1):
        for alias in members:
            scopes[alias] = "subsystem_" + str(number)
    return scopes


def scope_members(scopes: dict[str, str]) -> dict[str, list[str]]:
    """subsystem identifier -> its pinned contract aliases, sorted."""
    members: dict[str, list[str]] = {}
    for alias, scope in scopes.items():
        members.setdefault(scope, []).append(alias)
    return {scope: sorted(aliases) for scope, aliases in sorted(members.items())}


def seam_inventory(components: dict, aliases: tuple[str, ...]) -> list[dict]:
    """The directional seams a component draws, named as ``check_seam`` names them.

    Returned in the order the seam pass uses (component, then outgoing alias, then incoming alias) so
    a dimension row and the refusal that preceded it point at one artifact.
    """
    seams = []
    for name in sorted(components):
        provided, required = component_roles(components)[name]
        incoming = sorted(alias for alias in aliases if alias in required)
        outgoing = sorted(alias for alias in aliases if alias in provided)
        if not incoming or not outgoing:
            continue
        for out_alias in outgoing:
            for in_alias in incoming:
                seams.append({"seam": "components." + name + "." + in_alias + ">" + out_alias,
                              "component": name, "from": in_alias, "to": out_alias})
    return seams


def subsystem_state(pinned: dict[str, dict], scopes: dict[str, str], modes: tuple[str, ...],
                    registry: dict, claimed: tuple[str, ...] = ()) -> list[dict]:
    """Per-subsystem state discipline: what each scope declares, accumulates and would contradict.

    ``modes`` is the facet schema's state-mode vocabulary; a declaration naming a mode outside it
    stops the review rather than being scoped as if it were a third discipline. Every row names the
    contracts it covers, so a coexistence verdict reads as "these pins, not all pins".
    """
    state_profiles = registry_state_profiles(registry)
    conflicting = registry_conflicts(registry)
    pins_by_scope: dict[str, list[str]] = {}
    for alias, scope in scopes.items():
        pins_by_scope.setdefault(scope, []).append(alias)
    claimed_modes = sorted({state_profiles[profile] for profile in set(claimed)
                            if profile in state_profiles})
    rows = []
    for scope in sorted(pins_by_scope):
        declared: dict[str, str] = {}
        for alias in sorted(pins_by_scope[scope]):
            mode = facet_group(pinned[alias], _STATE_FACET).get(_MODE_KEY)
            if mode is None:
                continue
            if mode not in modes:
                fail("facets.state.mode", "subsystem " + scope + " declares state mode " + repr(mode)
                     + "; this reviewer reads the modes from the facet schema, which declares "
                     + ", ".join(modes))
            declared[alias] = mode
        accumulated = sorted({profile for alias in sorted(pins_by_scope[scope])
                              for profile in (pinned[alias].get("profiles") or [])
                              if profile in state_profiles}
                             | {profile for profile in set(claimed) if profile in state_profiles})
        opposed = sorted(profile for profile in accumulated
                         if set(conflicting.get(profile, ())) & set(accumulated))
        pinned_modes = sorted({state_profiles[profile] for profile in accumulated})
        rows.append({"scope": scope, "contracts": sorted(pins_by_scope[scope]),
                     "declared_by": declared, "declared": sorted(set(declared.values())),
                     "profiles": accumulated, "conflicting": opposed,
                     "profile_modes": pinned_modes,
                     "claim_modes": claimed_modes,
                     "omitted_by": sorted(set(pins_by_scope[scope]) - set(declared))})
    return rows


def check_scoped_state(rows: list[dict]) -> None:
    """Refuse a state contradiction inside one subsystem, and a claim no subsystem can answer.

    The refusal classes are the ones the review-wide rule already refused -- a subsystem that
    accumulates two profiles the registry says cannot coexist, or that declares two mutually
    exclusive modes -- and each now names the subsystem it belongs to. Two subsystems that declare
    different modes are coexistence, which ``state_coexistence`` reports instead of refusing, and the
    composition's own claim is the exception: ``specification/profiles.md:52`` binds a claim to the
    entity that made it, and the entity here is the review, so a profile the composition names for
    itself binds every subsystem it draws.
    """
    for row in rows:
        if len(row["conflicting"]) > 1:
            fail("profiles", "subsystem " + row["scope"] + " accumulates the state profiles "
                 + ", ".join(row["conflicting"]) + "; profiles.md:48 says they cannot coexist and "
                   "contradictions are rejected rather than resolved by precedence, and a component "
                   "of this review joins the contracts that select them")
        elif len(row["profile_modes"]) > 1:
            fail("profiles", "subsystem " + row["scope"] + " accumulates the state profiles "
                 + ", ".join(row["profiles"]) + ", which pin the modes "
                 + ", ".join(row["profile_modes"]) + ", while the profile registry declares no "
                 "conflict between them; this reviewer refuses rather than accumulating two "
                 "disciplines whose incompatibility the registry stopped stating")
        if len(row["declared"]) > 1:
            fail("facets.state.mode", "subsystem " + row["scope"] + " declares the state modes "
                 + ", ".join(repr(mode) for mode in row["declared"])
                 + "; profiles.md:48 rejects a state-mode contradiction rather than resolving it by "
                   "precedence, and the contracts that carry the two modes are handled together "
                   "inside one subsystem")
        if row["claim_modes"] and row["declared"] and set(row["declared"]) != set(row["claim_modes"]):
            fail("facets.state.mode", "the composition claims the state profile(s) pinning mode "
                 + ", ".join(row["claim_modes"]) + " while subsystem " + row["scope"] + " declares "
                 + ", ".join(repr(mode) for mode in row["declared"]) + "; a profile the review names "
                   "for itself binds every subsystem, so a contract that states a different discipline "
                   "contradicts the claim inside its own subsystem")


def state_coexistence(rows: list[dict]) -> dict:
    """Report state disciplines that differ across subsystems instead of refusing them.

    ``review_wide`` is stated as False so a reader cannot mistake the report for the pre-OAIF-001
    single-discipline claim: the review carries more than one discipline, none of them review-wide,
    and every component seam that joins two contracts must still state one mode, which
    ``oaif.composition.check_seam`` refuses when it does not.
    """
    declared = sorted({mode for row in rows for mode in row["declared"]})
    return {"disciplines": declared,
            "coexisting": len(declared) > 1,
            "per_subsystem": [{"scope": row["scope"], "declared": row["declared"],
                               "contracts": row["contracts"], "abstaining": row["omitted_by"]}
                              for row in rows],
            "review_wide": False,
            "reason": "state persistence is scoped to the subsystem a component assembles; "
                      "specification/profiles.md:52 attaches an obligation to the entity that selects "
                      "the profile requiring it, so a discipline does not extend to a contract that "
                      "never meets it, and specification/profiles.md:48 still rejects the "
                      "contradiction inside any one subsystem"}


def attribute_obligations(claiming: list[str], scopes: dict[str, str], pinned: dict[str, dict],
                          outcomes: dict[str, dict[str, tuple[str, ...]]], registry: dict,
                          acceptance: tuple[str, ...], asserted_kinds: dict[str, str],
                          path_scopes: dict[str, str] | None = None) -> list[dict]:
    """Attribute each obligation a composition claims to the subsystem or path it belongs to.

    OAIF-003. One row per (claimed profile, obligation, subsystem): the evidence the reviewer
    accepted, and -- for each subsystem or named path the claim binds -- what was missing there. A
    review-wide union is not a row here, so a facet, an interaction kind or an outcome category
    stated solely in an unrelated contract leaves that subsystem's row undischarged. ``acceptance`` is
    ``oaif.outcome.ACCEPTANCE`` passed in by the caller: this module restates no vocabulary.
    """
    rows: list[dict] = []
    members_by_alias = {alias: (pinned[alias].get("members") or {}) for alias in scopes}
    facets_by_alias = {alias: set(pinned[alias].get("facets") or {}) for alias in scopes}
    for profile in sorted(set(claiming)):
        for facet in registry[profile]["required_facets"]:
            for scope, aliases in sorted(scope_members(scopes).items()):
                evidence = sorted(alias for alias in aliases if facet in facets_by_alias[alias])
                elsewhere = sorted(alias for alias in facets_by_alias
                                   if facet in facets_by_alias[alias] and alias not in aliases)
                rows.append({"profile": profile, "obligation": "facet:" + facet, "scope": scope,
                             "contracts": aliases, "discharged_by": evidence,
                             "status": "DISCHARGED" if evidence else "UNDISCHARGED",
                             "reason": (f"the {facet} facet the claim requires is declared by "
                                        + ", ".join(evidence) + " in this subsystem" if evidence else
                                        f"requires facet(s) {facet}; no contract of subsystem "
                                        f"{scope} declares one, and "
                                        + (", ".join(alias for alias in elsewhere) + " elsewhere in "
                                           "the review does" if elsewhere else "nothing in the "
                                           "review does")
                                        + "; specification/profiles.md:52 attaches the obligation to "
                                          "the entity that selects the profile requiring it, and an "
                                          "unrelated contract is not that entity")})
        named = asserted_kinds.get(profile)
        if named:
            for scope, aliases in sorted(scope_members(scopes).items()):
                evidence = sorted(f"{alias}.{member}" for alias in aliases for member, declaration
                                  in members_by_alias[alias].items()
                                  if declaration.get("kind") == named)
                rows.append({"profile": profile, "obligation": "member_kind:" + named,
                             "scope": scope, "contracts": aliases, "discharged_by": evidence,
                             "status": "DISCHARGED" if evidence else "UNDISCHARGED",
                             "reason": (f"the {named} interaction is declared by " + ", ".join(evidence)
                                        if evidence else
                                        f"asserts the {named} interaction kind; no member of subsystem "
                                        f"{scope} declares a {named} member, and a kind claimed for "
                                        f"the review is evidenced where the review binds it")})
        if "delivery" in registry[profile]["required_facets"]:
            for scope, aliases in sorted(scope_members(scopes).items()):
                reported = sorted({category for alias in aliases
                                   for declared in outcomes.get(alias, {}).values()
                                   for category in declared})
                admitted = sorted(set(reported) & set(acceptance))
                rows.append({"profile": profile, "obligation": "outcome_semantics", "scope": scope,
                             "contracts": aliases,
                             "discharged_by": sorted(f"{alias}.{member}" for alias in aliases
                                                     for member in outcomes.get(alias, {})),
                             "status": "DISCHARGED" if admitted else "UNDISCHARGED",
                             "reason": ("subsystem " + scope + " declares outcome categories "
                                        + ", ".join(reported) + ", of which " + ", ".join(admitted)
                                        + " are acceptance-phase" if admitted else
                                        "subsystem " + scope + " declares no acceptance-phase outcome "
                                        "category; profiles.md:13 makes outcome semantics an "
                                        "observable part of a delivery claim, and categories declared "
                                        "by a contract outside this subsystem do not reach it")})
    if path_scopes:
        for row in rows:
            for path, scope in sorted(path_scopes.items()):
                if row["scope"] == scope:
                    row.setdefault("paths", []).append(path)
    return rows


def check_attribution(rows: list[dict]) -> None:
    """Refuse an undischarged obligation at the subsystem it belongs to, naming that subsystem."""
    for row in rows:
        if row["status"] == "UNDISCHARGED":
            fail(f"profiles.{row['profile']}.{row['scope']}", row["profile"] + " " + row["reason"])
