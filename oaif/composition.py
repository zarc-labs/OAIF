"""Offline composition review. No discovery, allocation, or runtime admission.

A composition review answers one question: do the declarations pinned together contradict
each other? specification/profiles.md:3 says multiple profiles accumulate requirements and
"contradictions are rejected, not resolved by precedence", so this module refuses the
incompatibility classes that document states instead of reporting a graph whose pins, roles
and connections merely line up.

Nothing here measures a target, admits a runtime or qualifies an implementation: a passing
review still reports runtime_conformance and deployment_eligibility as NOT_ASSESSED.

Single sources are read, never restated:
  * profile names, required-facet sets and the registry dialect -- schemas/profiles.json;
  * facet field names, the timing class order, the state modes and the member kinds --
    schemas/interface.schema.json;
  * the closed outcome vocabulary and its phase membership -- oaif/outcome.py;
  * the pinned-contract cap -- schemas/composition.schema.json.
"""
from __future__ import annotations

from . import __version__ as AUTHORITY_VERSION
from .contract import check_tree, digest, fail, read_local_schema, structural, validate
from .outcome import ACCEPTANCE, CATEGORIES, check_member

# Facet names this module compares. They are looked up in the facet schema before use, so a
# rename is reported by freshness_facet() rather than silently reading an absent key.
_DELIVERY = "delivery"
_DISTRIBUTION = "distribution"
_RESOURCE = "resource"
_STATE = "state"
_TIMING = "timing"
# Every facet this reviewer compares. They are looked up in the facet schema before use, so a
# rename is refused by checked_facets() rather than silently reading an absent key.
COMPARED_FACETS = (_TIMING, _RESOURCE, _DELIVERY, _STATE, _DISTRIBUTION)


def checked_facets() -> tuple[str, ...]:
    """Confirm the facet names this module compares still exist in the facet schema."""
    properties = _facet_properties()
    absent = sorted(f for f in COMPARED_FACETS if f not in properties)
    if absent:
        fail("facets", "this reviewer compares facet(s) the schema no longer declares: "
             + ", ".join(absent))
    return COMPARED_FACETS


def profile_registry() -> tuple[dict, str]:
    """The profile -> required-facet map and the registry's own dialect identifier."""
    document = read_local_schema("profiles.json")
    return document["profiles"], document["format"]


def _facet_properties() -> dict:
    return read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]


def timing_class_order() -> tuple[str, ...]:
    """Timing classes in the order the schema declares them: strictest obligation first."""
    return tuple(_facet_properties()[_TIMING]["properties"]["class"]["enum"])


def state_modes() -> tuple[str, ...]:
    """The state facet modes, read from the facet variants rather than written out here."""
    variants = _facet_properties()[_STATE]["oneOf"]
    return tuple(sorted(v["properties"]["mode"]["const"] for v in variants))


def member_kinds() -> tuple[str, ...]:
    """The interaction kinds a contract can declare, read from the member variants."""
    variants = read_local_schema("interface.schema.json")["$defs"]["member"]["oneOf"]
    return tuple(v["properties"]["kind"]["const"] for v in variants)


def freshness_facet() -> str:
    """Which facet owns the freshness limit, taken from the schema rather than asserted.

    specification/profiles.md:32 places freshness in the timing facet, and the interface schema
    declares ``freshness_ns`` only there; the delivery facet carries reliability, ordering,
    queue depth, history, overflow and deduplication. specification/core.md:75 still names
    freshness in its stream/delivery row, which is a document defect: this checker reads the
    schema, so a move of the field is refused instead of quietly reading nothing.
    """
    properties = _facet_properties()
    owners = sorted(name for name, spec in properties.items()
                    if "freshness_ns" in spec.get("properties", {}))
    # A single equality test covers both failure shapes: no owner, an owner other than timing, or
    # timing sharing the field with any other facet.
    if owners != [_TIMING]:
        fail("facets", "the freshness limit is declared by "
             + (", ".join(owners) if owners else "no facet")
             + "; this reviewer reads it from the timing facet only")
    return _TIMING


def pinned_contract_limit() -> int:
    """The supplied-contract cap, derived from the composition schema's own bound."""
    limit = read_local_schema("composition.schema.json")["properties"]["contracts"]["maxProperties"]
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        fail("contracts", "the composition schema declares no usable contracts maxProperties bound")
    return int(limit)


def _facet(document: dict, name: str) -> dict:
    facets = document.get("facets")
    value = facets.get(name) if isinstance(facets, dict) else None
    return value if isinstance(value, dict) else {}


def _declared(facet: dict, facet_name: str, field: str, where: str):
    """A value the seam comparison needs from a declaration the contract actually makes."""
    if field not in facet:
        fail(where, f"the {facet_name} comparison reads {field}, which this declaration omits")
    return facet[field]


def _ns(value, where: str) -> int:
    """A declared nanosecond quantity: the schema's exact nonnegative canonical digit string.

    The structural pass already pins that pattern; the reviewer repeats it because a widening of
    the schema pattern (for example "0900000") would otherwise make an ordinal comparison of the
    two seam operands depend on how each side happened to be written.
    """
    if not isinstance(value, str) or not value.isdigit() or (len(value) > 1 and value[0] == "0"):
        fail(where, "a declared nanosecond limit must be a canonical digit string")
    return int(value)


def _count(value, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        fail(where, "a declared resource bound must be a positive integer")
    return value


def _identity_major(token, where: str) -> str:
    """The dialect major segment of an ``oaif[.<kind>]/<version>`` identity or a bare version."""
    if not isinstance(token, str):
        fail(where, f"{str(token)[:80]!r} is not an OAIF identity")
    if "/" in token:
        # The namespace is exactly ``oaif`` or ``oaif.<kind>``. A token that only starts with
        # those letters names a different dialect family and must not resolve as this one.
        head = token.split("/", 1)[0]
        family = head[len("oaif."):] if head.startswith("oaif.") else ""
        letters = "abcdefghijklmnopqrstuvwxyz"
        shaped = bool(family) and family[0] in letters and all(
            c in letters + "0123456789-" for c in family)
        if head != "oaif" and not shaped:
            fail(where, f"{token[:80]!r} is not an OAIF identity")
    major = token.rsplit("/", 1)[-1].split(".", 1)[0]
    if not major.isdigit():
        fail(where, f"cannot read a dialect major version from {token[:80]!r}")
    return major


def check_dialect(registry_format: str, composition_format: str,
                  contract_formats: dict[str, str], authority: str) -> str:
    """Refuse a composition whose pins do not resolve in one profile-registry dialect.

    specification/profiles.md:62 ties a profile to a registry ID and version, and a
    profile-name meaning is only stable inside one dialect. The registry identifier, the
    composition identifier, every pinned contract identifier and the reference tool's own
    declared version must therefore agree on the major segment; a composition may not mix a
    contract authored under one dialect with a profile set resolved under another.
    """
    registry_major = _identity_major(registry_format, "profiles")
    if _identity_major(composition_format, "format") != registry_major:
        fail("format", f"composition dialect does not resolve in profile registry dialect "
                       f"{registry_format!r}")
    if _identity_major(authority, "version") != registry_major:
        fail("format", f"reference checker version {authority!r} does not match profile registry "
                       f"dialect {registry_format!r}")
    for alias, contract_format in sorted(contract_formats.items()):
        if _identity_major(contract_format, f"contracts.{alias}.format") != registry_major:
            fail(f"contracts.{alias}.format", f"contract dialect {contract_format!r} is not the "
                                              f"profile registry dialect {registry_format!r}")
    return registry_major


def check_registry_membership(pinned: dict[str, dict], registry: dict) -> None:
    """Cross-check every selected profile against the registry this reviewer reads.

    The interface schema repeats the profile vocabulary as an enum and
    ``oaif.contract.validate`` resolves required facets through the same registry. This is the
    composition-side half of that chain: if the schema enum and schemas/profiles.json ever
    disagree, a contract can reach a review naming a profile the reviewer has no required-facet
    set for, and the review must stop rather than treat the profile as selecting nothing.
    """
    unknown = sorted({p for document in pinned.values() for p in document.get("profiles", [])}
                     - set(registry))
    if unknown:
        fail("profiles", "a pinned contract selects profile(s) outside the registry: "
             + ", ".join(unknown))


def check_clock_domains(pinned: dict[str, dict]) -> None:
    """One clock identifier names one domain: profiles.md:29, and a clock kind alone is not enough."""
    seen: dict[str, tuple[str, str]] = {}
    for alias, document in sorted(pinned.items()):
        timing = _facet(document, _TIMING)
        clock = timing.get("clock")
        if not isinstance(clock, dict):
            continue
        domain, kind = clock["id"], clock["kind"]
        if domain in seen and seen[domain][0] != kind:
            prior_kind, prior_alias = seen[domain]
            fail(f"contracts.{alias}.facets.timing.clock",
                 f"clock domain {domain!r} is declared as {prior_kind} by {prior_alias} and as "
                 f"{kind} by {alias}; one identifier names one clock domain")
        seen.setdefault(domain, (kind, alias))


def facet_field(facet: str, field: str) -> str:
    """Confirm a field this reviewer reads is still declared by the facet schema."""
    properties = _facet_properties()
    if facet not in properties or field not in properties[facet].get("properties", {}):
        fail(f"facets.{facet}.{field}", "this reviewer reads a field the schema no longer declares")
    return field


def enum_values(facet: str, field: str, anchored: tuple[str, ...]) -> tuple[str, ...]:
    """Return prose-anchored enum values after confirming the schema still declares them.

    Some rules quote a document sentence that names values (profiles.md:37 "intermittent
    connectivity ... approved local fallback"). Those names are anchored here against the facet
    schema so a rename makes this reviewer refuse rather than silently never match.
    """
    declared = _facet_properties()[facet]["properties"][field]["enum"]
    missing = [value for value in anchored if value not in declared]
    if missing:
        fail(f"facets.{facet}.{field}", "this reviewer reasons about " + ", ".join(missing)
             + " which the schema no longer declares")
    return tuple(anchored)


def check_seam(name: str, requires: list[str], provides: list[str], pinned: dict[str, dict],
               classes: tuple[str, ...], freshness: str) -> None:
    """Compare what a component consumes with what it offers on the same declarations.

    A component is the only place two pinned contracts are declared to exchange data, so the
    directional obligations are checked there: a component cannot offer a timing or resource
    obligation its own inputs do not support. Review-wide profile contradictions are not left to
    the seams; ``check_accumulated_profiles`` refuses those even when no component joins the pins.
    """
    incoming = [(alias, pinned[alias]) for alias in sorted(requires)]
    outgoing = [(alias, pinned[alias]) for alias in sorted(provides)]
    if not incoming or not outgoing:
        return
    where = f"components.{name}"
    payload = facet_field(_RESOURCE, "max_payload_bytes")
    memory = facet_field(_RESOURCE, "max_memory_bytes")
    limit = facet_field(freshness, "freshness_ns")
    unavailable = enum_values(_DISTRIBUTION, "connectivity", ("intermittent", "offline"))
    dynamic = enum_values(_DISTRIBUTION, "discovery", ("dynamic",))[0]
    hard = enum_values(_TIMING, "class", ("hard",))[0]
    fallback = enum_values(_DISTRIBUTION, "partition", ("local_fallback",))[0]
    unconstrained = classes[-1]
    for out_alias, out_document in outgoing:
        out_timing = _facet(out_document, _TIMING)
        out_resource = _facet(out_document, _RESOURCE)
        out_state = _facet(out_document, _STATE)
        out_class = out_timing.get("class")
        for in_alias, in_document in incoming:
            seam = f"{where}.{in_alias}>{out_alias}"
            in_timing = _facet(in_document, _TIMING)
            in_clock, out_clock = in_timing.get("clock"), out_timing.get("clock")
            if in_clock and out_clock and in_clock["id"] != out_clock["id"]:
                fail(seam+".facets.timing.clock",
                     f"the incoming contract declares clock domain {in_clock['id']!r} and the "
                     f"outgoing contract declares {out_clock['id']!r}; timestamps from distinct "
                     f"domains are not comparable without a declared remapping")
            if out_class and in_timing.get("class"):
                if classes.index(out_class) < classes.index(in_timing["class"]):
                    fail(seam+".facets.timing.class",
                         f"{out_alias} promises {out_class} timing while its input {in_alias} "
                         f"declares only {in_timing['class']}; a component cannot strengthen a "
                         f"timing class it does not receive")
            if out_timing and in_timing:
                path = seam+".facets."+freshness+"."+limit
                in_fresh = _ns(_declared(in_timing, freshness, limit, path), path)
                out_fresh = _ns(_declared(out_timing, freshness, limit, path), path)
                if out_fresh > in_fresh:
                    fail(path,
                         f"{out_alias} declares a freshness limit of {out_fresh} ns on data taken "
                         f"from {in_alias}, whose own freshness limit is {in_fresh} ns; the "
                         f"freshness limit belongs to the {freshness} facet, so a wider outgoing "
                         f"value would report an already stale sample as fresh")
            in_resource = _facet(in_document, _RESOURCE)
            if payload in in_resource and payload in out_resource:
                path = seam+".facets.resource."+payload
                in_bytes = _count(in_resource[payload], path)
                out_bytes = _count(out_resource[payload], path)
                if out_bytes < in_bytes:
                    fail(path,
                         f"{out_alias} bounds payloads at {out_bytes} bytes while the input "
                         f"{in_alias} permits {in_bytes}; the component cannot bound incoming data "
                         f"to a smaller declared maximum")
            if memory in in_resource and memory in out_resource:
                path = seam+".facets.resource."+memory
                in_budget = _count(in_resource[memory], path)
                out_budget = _count(out_resource[memory], path)
                if out_budget < in_budget:
                    fail(path,
                         f"{out_alias} budgets {out_budget} bytes of working memory while the input "
                         f"{in_alias} budgets {in_budget}; profiles.md:31 makes the resource fields "
                         f"the declared requirement of the contract, so the component cannot hold the "
                         f"data its input is allowed to occupy inside a smaller declared budget")
            in_state, out_mode = _facet(in_document, _STATE), out_state.get("mode")
            if out_mode and in_state.get("mode") and in_state["mode"] != out_mode:
                fail(seam+".facets.state.mode",
                     f"{out_alias} declares state mode {out_mode!r} while the input {in_alias} "
                     f"declares {in_state['mode']!r}; profiles.md:48 rejects a state-mode "
                     f"contradiction rather than resolving it by precedence")
            in_distribution = _facet(in_document, _DISTRIBUTION)
            if out_class == hard and in_distribution.get("discovery") == dynamic:
                fail(seam+".facets.distribution.discovery",
                     f"{out_alias} declares {out_class} timing while the input {in_alias} declares "
                     f"{dynamic} discovery; profiles.md:48 rejects {dynamic} discovery on a "
                     f"{out_class} real-time path unless it is expressed outside that path in a "
                     f"separate contract, and this seam places it inside one")
            connectivity = in_distribution.get("connectivity")
            if out_class and out_class != unconstrained and connectivity in unavailable \
                    and in_distribution.get("partition") != fallback:
                fail(seam+".facets.distribution.partition",
                     f"{out_alias} promises {out_class} timing over an input whose connectivity is "
                     f"{connectivity!r} and whose partition response is "
                     f"{in_distribution.get('partition')!r}; profiles.md:37 requires the provider to "
                     f"refuse or enter an approved {fallback}")


def check_contract_outcomes(alias: str, document: dict) -> dict[str, tuple[str, ...]]:
    """Return member -> declared outcome categories for one pinned contract.

    The closed set is oaif/outcome.CATEGORIES; nothing in this module repeats an outcome name.
    Every refusal carries a composition-scoped field path so a reviewer can locate the pin and
    the member, and each class of bad declaration gets its own reason. ``oaif.contract.validate``
    already refuses an unlisted category structurally; this is the composition-side path that
    reports which pin is unusable in the review.
    """
    declared: dict[str, tuple[str, ...]] = {}
    members = document.get("members")
    if not isinstance(members, dict):
        fail(f"contracts.{alias}.members", "a pinned contract must declare members before its outcomes are reviewed")
    for member_name, member in sorted(members.items()):
        if not isinstance(member, dict):
            fail(f"contracts.{alias}.members.{member_name}", "member declaration must be a mapping")
        if "outcomes" not in member:
            continue
        values = member["outcomes"]
        if isinstance(values, list) and not values:
            fail(f"contracts.{alias}.members.{member_name}.outcomes",
                 "an empty outcome declaration states no observable result; the closed set is "
                 + ", ".join(CATEGORIES))
        declared[member_name] = check_member(member, f"contracts.{alias}.members.{member_name}")
    return declared


def kind_named_by(profile: str, kinds: tuple[str, ...]) -> str | None:
    """The interaction kind a profile name asserts, derived from the schema's kind vocabulary."""
    matches = [kind for kind in kinds if kind != "property" and profile.startswith(kind)]
    return matches[0] if len(matches) == 1 else None


def check_accumulated_profiles(claimed: list[str], derived: set[str], registry: dict,
                               pinned: dict[str, dict], outcomes: dict[str, dict],
                               kinds: tuple[str, ...]) -> None:
    """Refuse a contradiction the pins accumulate, and a claim they cannot substantiate.

    Two scopes are deliberate, because the specification attaches the two kinds of obligation
    differently. ``specification/profiles.md:3`` says multiple profiles accumulate requirements and
    "contradictions are rejected, not resolved by precedence", so a contradiction belongs to the
    accumulated set -- the profiles the composition claims plus the ones the pins select -- and is
    refused whether or not the composition declares any profiles of its own. ``oaif.contract`` can
    never see that class: it validates one document at a time, so two pins that each name a
    mutually exclusive profile only contradict each other in the review.

    A positive obligation (the facets a profile must have, the member kind it asserts, the outcome
    semantics a delivery claim needs) is what ``specification/profiles.md:12-13`` attaches to the
    entity that selects the profile, so those are checked against what the composition itself
    claims; ``oaif.contract.validate`` already holds each pin to them for its own selection.
    """
    for profile in sorted(set(claimed) - set(registry)):
        fail(f"profiles.{profile}", f"{profile!r} is not in the profile registry; no unknown "
                                    f"profile may be composed")
    accumulated = set(claimed) | derived
    conflicting = sorted(accumulated & set(state_modes()))
    if len(conflicting) > 1:
        fail("profiles", "the composition accumulates the state profiles " + ", ".join(conflicting)
             + "; profiles.md:48 says they cannot coexist and contradictions are rejected rather "
               "than resolved by precedence")
    declared_facets = {facet for document in pinned.values() for facet in _facets_of(document)}
    for profile in sorted(set(claimed)):
        missing = sorted(set(registry[profile]["required_facets"]) - declared_facets)
        if missing:
            fail(f"profiles.{profile}", "requires facet(s) " + ", ".join(missing)
                 + "; no pinned contract declares them")
        named = kind_named_by(profile, kinds)
        if named and not any(named in {m.get("kind") for m in (document.get("members") or {}).values()}
                             for document in pinned.values()):
            fail(f"profiles.{profile}", f"asserts the {named} interaction kind; no pinned contract "
                                        f"declares a {named} member")
    delivery_claims = sorted(p for p in set(claimed) if _DELIVERY in registry[p]["required_facets"])
    if delivery_claims:
        reported = {category for per_member in outcomes.values() for declared in per_member.values()
                    for category in declared}
        label = "claims " + ", ".join(delivery_claims) + ", which require the delivery facet"
        if not reported:
            fail("profiles", label + ", but no pinned contract declares an outcome category; "
                 "profiles.md:13 makes outcome semantics an observable part of a delivery claim")
        if not reported & set(ACCEPTANCE):
            fail("profiles", label + ", but no pinned contract declares an acceptance-phase outcome "
                 "category (" + ", ".join(ACCEPTANCE) + "); a delivery claim with only terminal "
                 "categories cannot show that work was admitted")


def _facets_of(document: dict) -> list[str]:
    facets = document.get("facets")
    return sorted(facets) if isinstance(facets, dict) else []


def validate_composition(composition: dict, contracts: list[dict]) -> dict:
    check_tree(composition)
    structural(composition, "composition.schema.json")
    pins = composition["contracts"]
    components = composition["components"]
    identities = [(p["id"], p["version"], p["sha256"]) for p in pins.values()]
    if len(set(identities)) != len(identities):
        fail("contracts", "exact contract may have only one alias")
    if len({(i, v) for i, v, _ in identities}) != len(identities):
        fail("contracts", "same ID and version cannot identify conflicting digests")
    limit = pinned_contract_limit()
    if len(contracts) > limit:
        fail("contracts", f"too many supplied contracts; the composition schema allows {limit}")
    supplied = set()
    documents: dict[tuple, dict] = {}
    for doc in contracts:
        validate(doc)
        identity = doc["id"], doc["version"], digest(doc)
        if identity in supplied:
            fail("contracts", "duplicate supplied contract")
        supplied.add(identity)
        documents[identity] = doc
    if supplied != set(identities):
        fail("contracts", "supply exactly the documents matching all pinned contracts")
    used = set()
    required = set()
    for name, component in components.items():
        roles = set(component["provides"]) | set(component["requires"])
        if not roles or not roles <= pins.keys():
            fail(f"components.{name}", "component needs at least one known contract role")
        used.update(roles)
        required.update((name, alias) for alias in component["requires"])
    if used != pins.keys():
        fail("contracts", "every pinned contract must have a component role")
    resolved = set()
    for edge in composition["connections"]:
        p, c, a = edge["provider"], edge["consumer"], edge["contract"]
        if p not in components or c not in components or a not in pins:
            fail("connections", "unknown component or contract alias")
        if a not in components[p]["provides"] or a not in components[c]["requires"]:
            fail("connections", "connection must match provider and consumer roles")
        resolved.add((c, a))
    # From here the review compares declarations, not identifiers. Every pinned contract is
    # already structurally and semantically valid on its own; these checks refuse the
    # incompatibilities that only appear when several declarations are composed.
    pinned = {alias: documents[(p["id"], p["version"], p["sha256"])] for alias, p in pins.items()}
    registry, registry_format = profile_registry()
    claimed = [p for p in composition.get("profiles", [])]
    derived = {p for document in pinned.values() for p in document.get("profiles", [])}
    dialect = check_dialect(registry_format, composition["format"],
                           {alias: document["format"] for alias, document in pinned.items()},
                           AUTHORITY_VERSION)
    classes = timing_class_order()
    if not classes or len(classes) != len(set(classes)):
        fail("facets.timing.class", "the timing class vocabulary is empty or repeats a class")
    freshness = freshness_facet()
    checked_facets()
    check_registry_membership(pinned, registry)
    check_clock_domains(pinned)
    outcomes = {alias: check_contract_outcomes(alias, document) for alias, document in sorted(pinned.items())}
    check_accumulated_profiles(claimed, derived, registry, pinned, outcomes, member_kinds())
    for name, component in sorted(components.items()):
        check_seam(name, component["requires"], component["provides"], pinned, classes, freshness)
    missing = [{"consumer": c, "contract": a} for c, a in sorted(required - resolved)]
    return {"status": "REQUIRED_CONNECTION_BLOCKED" if missing else "VALID_REVIEW_GRAPH",
            "unresolved": missing, "sha256": digest(composition),
            "dialect": dialect, "profile_registry": registry_format,
            "profiles": sorted(set(claimed) | derived),
            "runtime_conformance": "NOT_ASSESSED",
            "deployment_eligibility": "NOT_ASSESSED"}
