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

Three layers sit under this one, and this module is the only caller they need:
  * ``oaif.composition_scopes`` decides which pinned contracts form a subsystem, refuses a state
    contradiction inside one and attributes a claimed obligation to the subsystem it binds;
  * ``oaif.composition_flows`` validates the optional member-level flow model -- dependencies,
    transformations, component isolation boundaries and end-to-end paths -- that a review supplies
    beside the composition document;
  * ``oaif.composition_dimensions`` reports the compatibility assessment dimension by dimension, so a
    dimension nobody compared is an open obligation instead of a silence.
"""
from __future__ import annotations

from . import GRAMMAR_IDENTITY as AUTHORITY_VERSION
from . import INTERFACE_GRAMMAR_IDENTITY
from .composition_dimensions import assess_compatibility
from .composition_flows import (boundary_rows, check_flow_claims, check_model,
                                check_state_crossings, flow_rows, path_rows, path_scopes,
                                separated_pairs, transformation_rows, unresolved_flow)
from .composition_scopes import (attribute_obligations, check_attribution, check_scoped_state,
                                 facet_group, seam_inventory, state_coexistence, subsystem_scopes,
                                 subsystem_state)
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
# A facet in this set states its obligations about the data crossing the seam, so a declaration
# that reaches the outgoing pin absent is a dropped obligation and the seam is refused.
CARRIED_FACETS = (_DELIVERY,)
# A facet in this set states an obligation the pinning contract takes on for itself. One side
# naming it while the other stays silent adds a constraint or declines one; neither is the
# contradiction the seam rule looks for, so the presence asymmetry is reported by the accumulation
# instead of refused. See check_seam_declarations for the per-facet reasoning.
NEUTRAL_OMISSION_FACETS = (_TIMING, _RESOURCE, _STATE, _DISTRIBUTION)
# The one bare grammar identity a composition may pin. Owner decision G-1 of 2026-12-23 made the bare
# ``oaif/<version>`` token a *grammar* identity and gave it to the compatibility grammar, while
# ``oaif.<kind>/<version>`` stayed a release-qualified satellite token. This lane reads its facet
# vocabulary out of ``schemas/interface.schema.json`` -- see the single-source list above -- and
# ``_supplied_documents`` runs ``validate()`` on every supplied contract, which is that same schema's
# ``format`` const. So a pinned contract can only ever be an interface-grammar record, and its
# identifier is derived from the compatibility figure and never from the registry identifier: reading
# ``oaif.profiles/4.0.0`` here would couple a grammar token to a release, the coupling G-1 exists to
# remove, and it made the rule unsatisfiable -- see check_dialect.
CONTRACT_GRAMMAR_IDENTITY = "oaif/" + INTERFACE_GRAMMAR_IDENTITY


def checked_facets() -> tuple[str, ...]:
    """Confirm the facet names this module compares still exist in the facet schema."""
    properties = _facet_properties()
    absent = sorted(f for f in COMPARED_FACETS if f not in properties)
    if absent:
        fail("facets", "this reviewer compares facet(s) the schema no longer declares: "
             + ", ".join(absent))
    if set(CARRIED_FACETS) & set(NEUTRAL_OMISSION_FACETS) or \
            set(CARRIED_FACETS) | set(NEUTRAL_OMISSION_FACETS) != set(COMPARED_FACETS):
        fail("facets", "the seam omission policy does not place every compared facet in exactly "
                        "one carried-or-neutral class")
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
    """One facet group of a declaration, or an empty mapping when the group is absent.

    The empty mapping is what makes every rule below presence-guarded: it cannot tell a facet the
    contract abstains from from one whose obligation the seam must carry. check_seam_declarations
    owns that decision; a monotonicity rule reads a value only where both sides state one.
    """
    return facet_group(document, name)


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

    specification/profiles.md:54 ties a profile to a registry ID and version, and a profile-name
    meaning is only stable inside one dialect. The registry identifier, the composition identifier
    and the reference tool's own declared version are all ``oaif[.<kind>]/<release>`` satellite tokens
    of one release, so they must agree on the major segment.

    Pinned contracts are not in that namespace. Since owner decision G-1 a contract's bare
    ``format`` is a *grammar* identity, and this reviewer validates every supplied contract through
    the interface grammar, so the contract half of the rule is: every pin declares one and the same
    admitted grammar identity, and any other token -- a mixing of grammars, a foreign family, an
    absent version -- is refused. Comparing a grammar token's major to a release token's major asked
    two independently governed figures to be equal, which is the coupling profiles.md:54 was written
    before; see the dated amendment in governance/change-control.md (CR-2026-12-007).

    The composition may not mix a contract authored under one grammar with a profile set resolved
    under another either way: the admitted identity is a single exact token, so two distinct contract
    tokens cannot both pass.
    """
    registry_major = _identity_major(registry_format, "profiles")
    if _identity_major(composition_format, "format") != registry_major:
        fail("format", f"composition dialect does not resolve in profile registry dialect "
                       f"{registry_format!r}")
    if _identity_major(authority, "version") != registry_major:
        fail("format", f"reference checker version {authority!r} does not match profile registry "
                       f"dialect {registry_format!r}")
    for alias, contract_format in sorted(contract_formats.items()):
        if contract_format != CONTRACT_GRAMMAR_IDENTITY:
            _reject_contract_identity(alias, contract_format, registry_format, registry_major)
    return registry_major


def _reject_contract_identity(alias: str, contract_format, registry_format: str,
                              registry_major: str) -> None:
    """Refuse one contract pin whose identifier is not the admitted grammar identity.

    The message names the mechanism, not just the mismatch: a pin at the normative grammar's token is
    a real G-1 split crossing, and a pin whose major happens to equal the registry's is the shape the
    rule used to accept and can no longer mean. Both are reported as the same refusal, with the reason
    this lane cannot read such a record, so a caller is never told to change a version that its own
    contract document does not declare.
    """
    where = f"contracts.{alias}.format"
    if not isinstance(contract_format, str) or "/" not in str(contract_format):
        fail(where, f"contract identifier {str(contract_format)[:80]!r} is not an OAIF identity; "
                    f"this reviewer admits {CONTRACT_GRAMMAR_IDENTITY!r} only")
    _identity_major(contract_format, where)  # still refuses an unreadable or foreign-family token
    if str(contract_format).rsplit("/", 1)[0] != "oaif":
        fail(where, f"contract identifier {contract_format[:80]!r} is a qualified satellite token, not "
                    f"a bare grammar identity; this reviewer admits {CONTRACT_GRAMMAR_IDENTITY!r} only")
    fail(where, f"contract grammar {contract_format!r} is not the grammar this reviewer validates "
                f"pins against ({CONTRACT_GRAMMAR_IDENTITY!r}); the profile registry dialect "
                f"{registry_format!r} is a release token of major {registry_major!r} and does not "
                "name a contract grammar")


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
    facet_field_spec(facet, field)
    return field


def _facet_spec(facet: str) -> dict:
    properties = _facet_properties()
    if facet not in properties:
        fail(f"facets.{facet}", "this reviewer reads a facet the schema no longer declares")
    return properties[facet]


def facet_required_fields(facet: str) -> tuple[str, ...]:
    """The fields a declared facet group must carry, read from the facet schema.

    The seam presence checks take their field list from here rather than from a list written in
    this module, so a facet field that becomes optional in the schema stops being an invisible
    omission: it is still refused at a seam that carries it. A group written as variants -- the
    state facet's stateless/stateful pair -- has no single ``required`` list, so the comparable
    fields are the ones every variant requires, which for state is exactly ``mode``.
    """
    spec = _facet_spec(facet)
    if "required" in spec:
        return tuple(field for field in spec["required"] if field in spec.get("properties", {}))
    variants = spec["oneOf"]
    shared = set(variants[0]["required"])
    for variant in variants[1:]:
        shared &= set(variant["required"])
    return tuple(sorted(shared))


def facet_field_spec(facet: str, field: str) -> dict:
    """The schema declaration of one facet field, across a plain group or a variant group."""
    spec = _facet_spec(facet)
    if "properties" in spec:
        if field not in spec["properties"]:
            fail(f"facets.{facet}.{field}", "this reviewer reads a field the schema no longer declares")
        return spec["properties"][field]
    for variant in spec["oneOf"]:
        if field in variant.get("properties", {}):
            return variant["properties"][field]
    fail(f"facets.{facet}.{field}", "this reviewer reads a field the schema no longer declares")


def merge_shape(facet: str, field: str) -> str:
    """How the accumulation may treat a facet field: a quantity, a policy, a flag or a reference."""
    spec = facet_field_spec(facet, field)
    if spec.get("type") == "integer":
        return "integer"
    if spec.get("type") == "string" and field.endswith("_ns"):
        return "nanoseconds"
    if spec.get("type") == "object":
        return "identifier"
    if "enum" in spec:
        return "policy"
    if spec.get("type") == "boolean":
        return "flag"
    return "reference"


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


def check_seam_declarations(seam: str, in_alias: str, in_document: dict, out_alias: str,
                            out_document: dict, claimed_facets: tuple[str, ...],
                            required_fields: dict[str, tuple[str, ...]]) -> None:
    """Refuse a seam whose declarations drop an obligation the other side states.

    Every monotonicity rule in ``check_seam`` is presence-guarded, because a facet the reviewer
    cannot see cannot be compared; ``_facet`` answers an absent facet with an empty mapping. That
    is safe only while absence means "no claim was made", so this pass decides, facet by facet,
    which asymmetry is a relaxation and refuses that one instead of skipping the comparison in
    silence. The field lists come from ``facet_required_fields``, which reads the facet schema.

    * ``delivery`` is carried (CARRIED_FACETS): the facet states the queue, ordering, history and
      reliability policy for the data crossing the seam, and specification/architecture.md:32 says
      accumulated obligations never weaken. A policy declared at the input that reaches no output
      is a dropped obligation, so the outgoing omission is refused. The reverse direction is
      neutral: an output that states a delivery policy its input never stated adds a constraint,
      and examples/compositions/mixed_system.json pins exactly that shape (Gateway consumes
      external_observation, which declares no facet at all, and offers fleet_events with a full
      delivery facet) as a review that passes.
    * ``timing``, ``resource``, ``state`` and ``distribution`` are neutral at the group level
      (NEUTRAL_OMISSION_FACETS): profiles.md binds a facet to the entity that selects the profile
      that requires it, so a pin that declares nothing has not contradicted the pin that does. The
      checked-in examples depend on both directions -- Compute consumes embedded_speed (which
      declares timing) and offers ai_perception (which declares no timing facet), and the same
      review's Gateway consumes ai_perception's resource facet while fleet_events states none --
      so refusing a whole-facet omission here would refuse the shipped example rather than a
      contradiction. A component also owns the timing of the samples it produces: deadline and
      freshness are measured from its own production origin (profiles.md), which is why deleting
      the outgoing timing facet abstains rather than widens. What the reviewer cannot see is
      nevertheless reported: the accumulation names these omissions in ``omitted_by``.
    * A facet the composition claims for itself is not neutral in either direction. A profile named
      in the composition is the review's own claim, so on a seam that carries the data every side
      must state the facets that claim requires; either side's omission leaves the claimed
      obligation unstated on the path the composition said it accumulates.

    A field-level pass runs where both sides declare the group: an asymmetry there relaxes the
    seam in exactly the same way a whole-group omission does, for the fields the schema requires.
    """
    facets_in = in_document.get("facets")
    facets_out = out_document.get("facets")
    facets_in = facets_in if isinstance(facets_in, dict) else {}
    facets_out = facets_out if isinstance(facets_out, dict) else {}
    for facet in COMPARED_FACETS:
        in_here, out_here = facet in facets_in, facet in facets_out
        where = f"{seam}.facets.{facet}"
        if in_here != out_here:
            silent = out_alias if in_here else in_alias
            stating = in_alias if in_here else out_alias
            if facet in CARRIED_FACETS and in_here:
                fail(where, f"{out_alias} carries data taken from {in_alias}, whose contract "
                           f"declares the {facet} facet, without declaring {facet} itself; "
                           f"profiles.md:3 accumulates obligations that never weaken, so the "
                           f"{facet} policy stated at the input does not reach the output")
            if facet in claimed_facets:
                fail(where, f"{stating} declares the {facet} facet while {silent} omits it on a "
                           f"seam of a composition that claims the obligation for itself; a facet "
                           f"the composition names must be stated on both sides of a path that "
                           f"carries it, not dropped where the two contracts meet")
            continue
        if not in_here:
            continue
        in_facet, out_facet = facets_in[facet], facets_out[facet]
        if not isinstance(in_facet, dict) or not isinstance(out_facet, dict):
            continue
        for field in required_fields[facet]:
            in_field, out_field = field in in_facet, field in out_facet
            if in_field == out_field:
                continue
            path = f"{seam}.facets.{facet}.{field}"
            silent = out_alias if in_field else in_alias
            stating = in_alias if in_field else out_alias
            if facet in CARRIED_FACETS and in_field:
                fail(path, f"{out_alias} carries data taken from {in_alias}, whose {facet} facet "
                           f"declares {field}, without declaring {field} itself; the seam cannot "
                           f"compare a {facet} obligation one side has stopped stating")
            if facet in claimed_facets:
                fail(path, f"{stating} declares {facet}.{field} while {silent} omits it on a seam "
                           f"of a composition that claims the {facet} obligation for itself; the "
                           f"comparison the claim requires is not decidable with one side silent")


def _seam_timing(seam: str, in_alias: str, out_alias: str, in_timing: dict, out_timing: dict,
                 out_class: str, classes: tuple[str, ...], freshness: str, limit: str) -> None:
    """The three timing obligations a seam carries: clock domain, class, and freshness bound.

    Each is presence-guarded, because ``_facet`` answers an absent facet with an empty mapping and a
    facet the reviewer cannot see cannot be contradicted; ``check_seam_declarations`` decides
    which absences are relaxations.
    """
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


def _seam_resource(seam: str, in_alias: str, out_alias: str, in_resource: dict, out_resource: dict,
                   payload: str, memory: str) -> None:
    """The two resource bounds a seam may not narrow on the way through the component."""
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


def _seam_state_mode(seam: str, in_alias: str, out_alias: str, in_state: dict,
                     out_mode: str) -> None:
    """A seam may not change the declared state mode of the data it carries."""
    if out_mode and in_state.get("mode") and in_state["mode"] != out_mode:
        fail(seam+".facets.state.mode",
             f"{out_alias} declares state mode {out_mode!r} while the input {in_alias} "
             f"declares {in_state['mode']!r}; profiles.md:48 rejects a state-mode "
             f"contradiction rather than resolving it by precedence")


def _seam_distribution(seam: str, in_alias: str, out_alias: str, out_class: str,
                       in_distribution: dict, hard: str, dynamic: str, unavailable: tuple[str, ...],
                       fallback: str, unconstrained: str) -> None:
    """The two distribution obligations a bounded real-time class imposes on its input."""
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


def check_seam(name: str, requires: list[str], provides: list[str], pinned: dict[str, dict],
               classes: tuple[str, ...], freshness: str,
               claimed_facets: tuple[str, ...] = ()) -> None:
    """Compare what a component consumes with what it offers on the same declarations.

    A component is the only place two pinned contracts are declared to exchange data, so the
    directional obligations are checked there: a component cannot offer a timing or resource
    obligation its own inputs do not support. Review-wide profile contradictions are not left to
    the seams; ``check_accumulated_profiles`` refuses those even when no component joins the pins,
    and ``accumulate_obligations`` reports the facet values the accumulated set carries.

    ``claimed_facets`` is the facet set the composition claims for itself through its own profile
    list; check_seam_declarations holds a seam to it on both sides.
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
    # Read once per component: the facet schema is the only owner of which fields a declared group
    # must carry, and the presence pass below compares against that list rather than a copied one.
    required_fields = {facet: facet_required_fields(facet) for facet in COMPARED_FACETS}
    for out_alias, out_document in outgoing:
        out_timing = _facet(out_document, _TIMING)
        out_resource = _facet(out_document, _RESOURCE)
        out_state = _facet(out_document, _STATE)
        out_class = out_timing.get("class")
        for in_alias, in_document in incoming:
            seam = f"{where}.{in_alias}>{out_alias}"
            in_timing = _facet(in_document, _TIMING)
            _seam_timing(seam, in_alias, out_alias, in_timing, out_timing, out_class,
                         classes, freshness, limit)
            in_resource = _facet(in_document, _RESOURCE)
            _seam_resource(seam, in_alias, out_alias, in_resource, out_resource, payload, memory)
            in_state, out_mode = _facet(in_document, _STATE), out_state.get("mode")
            _seam_state_mode(seam, in_alias, out_alias, in_state, out_mode)
            in_distribution = _facet(in_document, _DISTRIBUTION)
            _seam_distribution(seam, in_alias, out_alias, out_class, in_distribution,
                               hard, dynamic, unavailable, fallback, unconstrained)
            # Last, so a seam that already contradicts itself on a value reports the specific value
            # rather than the shape of the declaration that hid it.
            check_seam_declarations(seam, in_alias, in_document, out_alias, out_document,
                                    claimed_facets, required_fields)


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


# Numeric facet fields the accumulation merges, with the basis for each. The names are anchored
# against the facet schema by facet_field(), so a rename stops the review instead of silently
# merging nothing. A ceiling merges to the strictest declared value and a requirement to the
# largest; neither row claims that two pins bound one subject, because a composition joins
# contracts and never members, so no pair of declared bounds is jointly unsatisfiable and an empty
# numeric intersection is not reachable from these declarations.
CEILING_FIELDS = ((_TIMING, "freshness_ns"), (_TIMING, "deadline_ns"), (_TIMING, "jitter_ns"),
                  (_DELIVERY, "queue_depth"))
REQUIREMENT_FIELDS = ((_RESOURCE, "max_payload_bytes"), (_RESOURCE, "max_memory_bytes"),
                      (_RESOURCE, "max_concurrency"), (_DELIVERY, "history"))
CEILING_BASIS = "strictest declared ceiling across the pinned contracts"
REQUIREMENT_BASIS = "largest declared requirement across the pinned contracts"
# Why a field cannot be merged, keyed by the shape merge_shape() reads from the schema. A field
# with no entry here is a shape the reviewer does not recognise, which fails the accumulation
# rather than reporting an empty reason.
_NO_MERGE = {
    "policy": "the facet schema gives {facet}.{field} a closed list and no composition-level rule "
              "for two contracts' choices, so profiles.md binds it to the contract that selects "
              "the profile requiring it",
    "identifier": "{facet}.{field} is an identifier, not a bound; one identifier naming one clock "
                  "domain is refused by check_clock_domains and nothing else merges across pins",
    "flag": "two pins can each state {facet}.{field} without either value determining what the "
            "composition must do, so no merge is decidable",
    "reference": "{facet}.{field} names an artifact the review cannot resolve, so two declarations "
                 "cannot be compared as values",
    "integer": "the schema declares {facet}.{field} a count whose role at the composition level "
               "is not stated, so it is reported rather than merged",
    "nanoseconds": "the schema declares {facet}.{field} a duration whose role at the composition "
                   "level is not stated, so it is reported rather than merged",
}


def _quantity(facet: str, field: str, value, where: str) -> int:
    """A declared facet number, held to the exactness its own schema form declares."""
    shape = merge_shape(facet, field)
    if shape == "nanoseconds":
        return _ns(value, where)
    if shape == "integer":
        if facet_field_spec(facet, field).get("minimum", 1) == 0:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                fail(where, "a declared facet count must be a nonnegative integer")
            return value
        return _count(value, where)
    fail(where, f"the accumulation cannot merge {facet}.{field}, which the schema declares as "
                f"{shape}")


def _accumulated_bounds_rows(pinned: dict[str, dict], merged: list) -> list:
    """One row per compared quantity facet: who declared it, who omitted it, what accumulated."""
    rows = []
    for facet, field, basis in merged:
        values: dict[str, int] = {}
        silent: list[str] = []
        for alias, document in sorted(pinned.items()):
            value = _facet(document, facet).get(field)
            if value is None:
                silent.append(alias)
                continue
            where = f"contracts.{alias}.facets.{facet}.{field}"
            values[alias] = _quantity(facet, field, value, where)
        rows.append({"facet": facet, "field": field, "basis": basis, "declared_by": values,
                     "omitted_by": silent,
                     "accumulated": (min if basis == CEILING_BASIS else max)(values.values())
                     if values else None})
    return rows

def accumulate_obligations(pinned: dict[str, dict], classes: tuple[str, ...],
                           freshness: str, scopes: dict[str, str] | None = None) -> dict:
    """Merge the pinned facet declarations into the obligations the composition carries.

    specification/architecture.md:32 says profile obligations "accumulate and never weaken", which
    a set union of profile names cannot state: the union carries no facet value, so two pins that
    bound the same kind of quantity were never read together. This is the minimal algebra the
    declarations support, and it keeps the three dispositions distinct instead of unioning them:

      * a numeric ceiling or requirement merges to one reported value, and every pin that declares
        nothing is named in ``omitted_by`` rather than counted as agreement -- this is where the
        seam's presence-guarded omissions become visible even when refusing them is not licensed;
      * a state mode has mutually exclusive values *within one subsystem*: two pins that a component
        handles together and that declare different modes contradict and the review refuses, reusing
        the ``state_modes()`` vocabulary and the seam rule's disposition, while two pins in separate
        subsystems coexist and the accumulation says so (OAIF-001, and
        ``oaif.composition_scopes.subsystem_scopes`` owns the partition);
      * every other field is reported ``NOT_ASSESSED`` with the reason the schema's own shape gives
        for it (a closed policy list, a clock identifier, a reference). No merge is invented.

    ``scopes`` is the alias -> subsystem map the review derives from the graph. A caller that supplies
    none gets the conservative reading: every pin in one subsystem, which is exactly the scope the
    pre-OAIF-001 review-wide rule refused inside, so no caller can obtain coexistence by forgetting
    to say which contracts meet.

    Nothing here measures a target: an accumulated bound is the strictest thing the pins *declared*,
    which stays a requirement and not a conformance result.
    """
    modes: dict[str, str] = {}
    for alias, document in sorted(pinned.items()):
        mode = _facet(document, _STATE).get(facet_field(_STATE, "mode"))
        if mode is not None:
            modes[alias] = mode
    declared = set(modes.values())
    unknown = sorted(declared - set(state_modes()))
    if unknown:
        fail("facets.state.mode", "the pins declare state mode(s) " + ", ".join(unknown)
             + "; this reviewer reads the modes from the facet schema")
    distinct = sorted(declared)
    scoped = scopes or {alias: "subsystem_1" for alias in sorted(pinned)}
    # An empty registry here is deliberate, not an omission: the profile-name contradiction belongs
    # to check_accumulated_profiles, which is handed the registry, while this function owns the
    # declared-mode contradiction. check_scoped_state refuses the mode class per subsystem, so a
    # difference the graph does not join is reported by ``subsystems`` instead.
    state_rows = subsystem_state(pinned, scoped, state_modes(), {}, ())
    check_scoped_state(state_rows)

    declared_classes = {alias: value for alias, document in sorted(pinned.items())
                        if (value := _facet(document, _TIMING).get(facet_field(_TIMING, "class")))
                        is not None}
    merged = [(freshness, facet_field(freshness, "freshness_ns"), CEILING_BASIS)]
    merged += [(facet, field, CEILING_BASIS) for facet, field in CEILING_FIELDS
               if field != "freshness_ns"]
    merged += [(facet, field, REQUIREMENT_BASIS) for facet, field in REQUIREMENT_FIELDS]
    rows = _accumulated_bounds_rows(pinned, merged)

    # ``state.mode`` and ``timing.class`` keep their own rows above; every other field the compared
    # facets require is listed as not assessed, with the reason the schema's own shape gives.
    merged_pairs = {(facet, field) for facet, field, _ in merged} | {(_STATE, "mode")}
    others = []
    for facet in COMPARED_FACETS:
        for field in facet_required_fields(facet):
            if (facet, field) in merged_pairs:
                continue
            others.append({"facet": facet, "field": field, "status": "NOT_ASSESSED",
                           "reason": _NO_MERGE[merge_shape(facet, field)].format(facet=facet,
                                                                                 field=field)})
    return {"state_modes": {"declared_by": modes, "declared": distinct},
            "subsystems": state_rows,
            "timing_classes": {"declared_by": declared_classes,
                               "strictest": min(declared_classes.values(), key=classes.index)
                               if declared_classes else None,
                               "least_obligation": classes[-1],
                               "status": "NOT_ASSESSED",
                               "reason": "the class order is only compared where two contracts meet "
                                         "at a component; profiles.md attaches a timing obligation "
                                         "to the contract that selects the profile requiring it, so "
                                         "no class is imposed on a pin that declares none, and the "
                                         "composition's own claim is enforced by "
                                         "check_accumulated_profiles"},
            "bounds": rows,
            "not_assessed": others}


def check_accumulated_profiles(claimed: list[str], derived: set[str], registry: dict,
                               pinned: dict[str, dict], outcomes: dict[str, dict],
                               kinds: tuple[str, ...], classes: tuple[str, ...],
                               scopes: dict[str, str] | None = None) -> None:
    """Refuse a contradiction the pins accumulate, and a claim they cannot substantiate.

    Two scopes are deliberate, because the specification attaches the two kinds of obligation
    differently. ``specification/profiles.md:3`` says multiple profiles accumulate requirements and
    "contradictions are rejected, not resolved by precedence", so a contradiction belongs to the
    accumulated set -- the profiles the composition claims plus the ones the pins select -- and is
    refused whether or not the composition declares any profiles of its own. ``oaif.contract`` can
    never see that class: it validates one document at a time, so two pins that each name a
    mutually exclusive profile only contradict each other in the review.

    OAIF-001 scoped that accumulation. ``profiles.md:3`` speaks of the requirements one subject
    accumulates, and the subject a composition graph assembles is a subsystem, not the whole document
    set, so with ``scopes`` supplied the contradiction is refused inside the subsystem that
    accumulates both names -- which is what lets an independent stateful subsystem and an independent
    stateless one be reviewed in one composition. Without ``scopes`` every pin is one subsystem and
    the refusal is the review-wide one this function made before OAIF-001, so a caller cannot obtain
    coexistence by forgetting to say which contracts meet.

    A positive obligation (the facets a profile must have, the member kind it asserts, the outcome
    semantics a delivery claim needs) is what ``specification/profiles.md:12-13`` attaches to the
    entity that selects the profile, so those are checked against what the composition itself claims;
    ``oaif.contract.validate`` already holds each pin to them for its own selection.

    The name union this function makes is not the whole accumulation: ``accumulate_obligations``
    merges the facet values behind those names, because a set of profile names cannot show that the
    obligations they select reach the far side of the graph.
    """
    for profile in sorted(set(claimed) - set(registry)):
        fail(f"profiles.{profile}", f"{profile!r} is not in the profile registry; no unknown "
                                    f"profile may be composed")
    if scopes is None:
        conflicting = sorted((set(claimed) | derived) & set(state_modes()))
        if len(conflicting) > 1:
            fail("profiles", "the composition accumulates the state profiles " + ", ".join(conflicting)
                 + "; profiles.md:48 says they cannot coexist and contradictions are rejected rather "
                   "than resolved by precedence")
    else:
        check_scoped_state(subsystem_state(pinned, scopes, state_modes(), registry,
                                           tuple(sorted(set(claimed)))))
    declared_facets = {facet for document in pinned.values() for facet in _facets_of(document)}
    # This is the review-wide floor: it refuses a claim no pin anywhere substantiates. It is not the
    # last word. OAIF-003 attributes each obligation to the subsystem it binds, and
    # ``oaif.composition_scopes.attribute_obligations`` -- called by ``validate_composition`` after
    # this function returns -- refuses the subsystem where the claim has no evidence even though
    # another contract in the review supplies one.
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
    # A profile the composition claims for itself binds the review, so a timing claim needs a pin
    # whose declaration can carry it. profiles.md's cross-facet invariants refuse the least
    # obligation class under a real-time profile, and each pin stays valid on its own while every
    # class it names is that one; the accumulated set is where the claim becomes the review's. The
    # claims are read from the registry's required-facet sets, so no profile name is written here.
    timing_claims = sorted(p for p in set(claimed) if _TIMING in registry[p]["required_facets"])
    declared_classes = {value for document in pinned.values()
                        if (value := _facet(document, _TIMING).get(facet_field(_TIMING, "class")))}
    if timing_claims and declared_classes == {classes[-1]}:
        fail("profiles", "claims " + ", ".join(timing_claims) + ", which requires the timing facet, "
             "but every pinned contract that declares a timing class declares only "
             + classes[-1] + "; the review cannot accumulate a timing obligation no pinned contract "
               "states more strongly than the class the specification refuses under it")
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


def _supplied_documents(pins: dict, contracts: list) -> dict:
    """The supplied documents keyed by pin identity, refusing anything but an exact match."""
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
    return documents

def _component_roles(components: dict, pins) -> tuple[set, set]:
    """The roles every component declares, and the (component, contract) obligations it requires."""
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
    return used, required

def _resolved_connections(composition: dict, components: dict, pins) -> set:
    """The (consumer, contract) pairs every connection resolves, refusing unknown or mismatched ends."""
    resolved = set()
    for edge in composition["connections"]:
        p, c, a = edge["provider"], edge["consumer"], edge["contract"]
        if p not in components or c not in components or a not in pins:
            fail("connections", "unknown component or contract alias")
        if a not in components[p]["provides"] or a not in components[c]["requires"]:
            fail("connections", "connection must match provider and consumer roles")
        resolved.add((c, a))
    return resolved

def _check_component_seams(components, pinned, classes, freshness, claimed_facets):
    for name, component in sorted(components.items()):
        check_seam(name, component["requires"], component["provides"], pinned, classes, freshness,
                   claimed_facets)

def validate_composition(composition: dict, contracts: list[dict],
                         model: dict | None = None) -> dict:
    """Review a composition against its pinned contracts, and an optional member-level flow model.

    ``model`` is the flow document ``oaif.composition_flows`` validates: member-to-member
    dependencies, the transformations that cross them, the component boundaries that isolate them and
    the end-to-end paths they compose. It is optional because the composition schema closes the
    composition document, so the model arrives beside it rather than inside it, and the shipped
    reviews carry none. Its absence is reported, never assumed: the result names every component seam
    the model left unrelated in ``open_obligations``.
    """
    check_tree(composition)
    structural(composition, "composition.schema.json")
    pins = composition["contracts"]
    components = composition["components"]
    documents = _supplied_documents(pins, contracts)
    used, required = _component_roles(components, pins)
    resolved = _resolved_connections(composition, components, pins)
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
    # The flow model is validated before the subsystem partition is used, because an isolating
    # component boundary is what keeps two declared subsystems apart. With no model the partition is
    # the graph's alone, and separated_pairs() answers with the empty set.
    flow = check_model(model, pinned, components)
    scopes = subsystem_scopes(components, tuple(sorted(pinned)), separated_pairs(flow))
    # OAIF-002 at the data-flow scope: a component seam compares a provider to a consumer, and two
    # contracts a component consumes together have no seam between them, so the flow model is the only
    # place the author can say which member feeds which and what carries the state across.
    # Before the profile accumulation and the subsystem rule, so a review that declares a crossing
    # states the refusal the author can act on: which boundary and which transformation the model owes.
    # With no model at all there is no crossing to explain, and the subsystem rule in
    # accumulate_obligations remains the authority for a graph that declares no flow model.
    crossings = check_state_crossings(flow, pinned, state_modes())
    check_accumulated_profiles(claimed, derived, registry, pinned, outcomes, member_kinds(), classes,
                               scopes)
    # The facets the composition claims for itself bind every seam it draws: check_accumulated_profiles
    # has already refused a claimed profile outside the registry, so the lookup below is total.
    claimed_facets = tuple(sorted({facet for profile in set(claimed)
                                   for facet in registry[profile]["required_facets"]}
                                  & set(COMPARED_FACETS)))
    _check_component_seams(components, pinned, classes, freshness, claimed_facets)
    # After the seams, so a pair of pins that meet at a component reports the specific directional
    # refusal there rather than a review-wide one here.
    accumulation = accumulate_obligations(pinned, classes, freshness, scopes)
    attribution = attribute_obligations(claimed, scopes, pinned, outcomes, registry, ACCEPTANCE,
                                        {profile: kind_named_by(profile, member_kinds())
                                         for profile in sorted(set(claimed))},
                                        path_scopes(flow, scopes))
    check_attribution(attribution)
    seams = seam_inventory(components, tuple(sorted(pinned)))
    open_obligations = unresolved_flow(flow, pinned, scopes, seams)
    check_flow_claims(open_obligations, tuple(sorted(set(claimed))), registry)
    compatibility = assess_compatibility(
        pinned, scopes, seams, claimed_facets=claimed_facets,
        transformations={} if not flow else
        {(dependency["source"][0], dependency["sink"][0]): dependency["cited"]
         for dependency in flow["dependencies"].values()})
    missing = [{"consumer": c, "contract": a} for c, a in sorted(required - resolved)]
    return {"status": "REQUIRED_CONNECTION_BLOCKED" if missing else "VALID_REVIEW_GRAPH",
            "unresolved": missing, "sha256": digest(composition),
            "dialect": dialect, "profile_registry": registry_format,
            "profiles": sorted(set(claimed) | derived),
            "accumulation": accumulation,
            "subsystems": {"assignment": scopes, "state": accumulation["subsystems"],
                           "coexistence": state_coexistence(accumulation["subsystems"])},
            "flows": {"declared": bool(flow), "dependencies": flow_rows(flow, scopes, crossings),
                      "transformations": transformation_rows(flow),
                      "boundaries": boundary_rows(flow),
                      "paths": path_rows(flow, pinned, scopes)},
            "attribution": attribution,
            "compatibility": compatibility["dimensions"],
            "open_obligations": open_obligations + compatibility["unresolved"],
            "runtime_conformance": "NOT_ASSESSED",
            "deployment_eligibility": "NOT_ASSESSED"}
