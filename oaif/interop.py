"""Offline provider offer and consumer requirement review records.

specification/interoperability.md:5 requires that "A provider offer identifies the
exact contract digest/version, binding, supported optional capability subset,
operating bounds, identity, qualification evidence and validity interval. A consumer
requirement identifies the expected contract, compatible mappings, mandatory
capabilities, security policy and target-specific performance/availability needs",
and states these "are engineering inputs, not automatically trusted advertisements".
specification/interoperability.md:7 adds that "For discovery, a separately authorized
implementation uses policy-constrained matching; it refuses unavailable or
incompatible mandatory capabilities."

This module is the offline review half of that sentence. It reads no clock, resolves
no URI, registers nothing and selects nothing: the caller supplies every document and
the evaluation instant. It is not a discovery wire protocol or runtime matchmaking
(specification/interoperability.md:5, specification/future-interoperability.md:14).
Requirement security is a matching policy here, not only a contract-coherence input
(specification/interoperability.md:67): when the pinned contract or the requirement declares a
profile the registry gives the trust facet, an offer with no qualification evidence recorded cannot
match at all and is REFUSED for QUALIFICATION_UNRECORDED
(specification/interoperability.md:73). Omitting security.profiles does not lift that condition;
only an explicit WAIVED trust posture in the requirement does, and the posture is reported.
Each requirement bound also declares a direction (covers, within or equal, defaulting to covers) so
an offer that falls short of the asked-for range cannot match, per
specification/interoperability.md:42. Every state and reason this module can emit is
a member of the closed vocabularies below, recorded in
specification/interoperability.md:91 and :100 and mirrored as $defs enums in both
record schemas.
Refusals are conservative because "a conservative false negative is preferable to a
false positive" (specification/interoperability.md:42). A match is an engineering
disposition, never connection permission (specification/interoperability.md:11) and
never proof that multiple candidates are redundant or failover-ready
(specification/interoperability.md:50).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from fractions import Fraction
from typing import Any

from .contract import (InvalidContract, check_tree, digest, exact, fail,
                       read_local_schema, structural, validate, validate_binding)
from .payload import pin as contract_pin

MAX_OFFERS = 128
MAX_BINDINGS = 128
# RFC 3339 permits any fractional precision; this gate caps it at six digits, which is the
# microsecond resolution the interval comparison below retains, and requires either a UTC
# designator or a numeric offset.
# A local time with no designator is ambiguous and stays refused; an offset-bearing instant is
# not, so it is normalized to the same UTC timeline the interval comparison uses.
INSTANT_RX = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt]([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9]|60)"
    r"(?:\.[0-9]{1,6})?(?:[Zz]|[+-]([01][0-9]|2[0-3]):[0-5][0-9])\Z")
DEGRADED = ("unsupported", "lossy")
# The trust facet is what makes a declared profile a qualification policy: an offer under such a
# policy must carry qualification evidence. Derived from the registry, never restated here.
TRUST_FACET = "trust"
# A requirement bound declares the DIRECTION of its need; an offer bound states only the interval
# the provider has. "covers" is the default because it is the only reading under which the
# consumer's range is a need rather than an envelope, and it is the reading every existing
# conformant requirement already meant: the consumer needs at least what it asks for.
BOUND_RELATIONS = ("covers", "within", "equal")
BOUND_COVERS, BOUND_WITHIN, BOUND_EQUAL = BOUND_RELATIONS
BOUND_DEFAULT_RELATION = BOUND_COVERS
# How the qualification policy was arrived at. DERIVED is the default: the condition follows the
# pinned contract's declared profiles combined with the requirement's own. WAIVED is admissible only
# as a positive declaration in the requirement, never as an absence, so leaving security.profiles
# out cannot defeat the contract's own trust posture.
TRUST_POSTURES = ("DERIVED", "WAIVED")
TRUST_DERIVED, TRUST_WAIVED = TRUST_POSTURES
TRUST_DEFAULT_POSTURE = TRUST_DERIVED
# Closed vocabularies. Every member is named in specification/interoperability.md, under "Declared
# matching vocabularies" and "Refusal reason codes", and in the $defs enums of both record schemas;
# tests/test_interop_matching_semantics.py fails if the three sources stop being one set. Section
# titles are cited rather than line numbers because the document grows. These constants are the only
# source of the emitted strings.
MATCHED = "MATCHED"
REFUSED = "REFUSED"
MATCH_REVIEW_REQUIRED = "MATCH_REVIEW_REQUIRED"
NO_OFFER_MATCHED = "NO_OFFER_MATCHED"
CANDIDATE_DISPOSITIONS = (MATCHED, REFUSED)
MATCH_STATUSES = (MATCH_REVIEW_REQUIRED, NO_OFFER_MATCHED)
MATCHING_STATES = tuple(sorted(set(CANDIDATE_DISPOSITIONS) | set(MATCH_STATUSES)))
REASONS = (
    "CONTRACT_ID_MISMATCH", "CONTRACT_VERSION_MISMATCH", "CONTRACT_DIGEST_MISMATCH",
    "CAPABILITY_UNSUPPORTED", "OPERATING_BOUNDS_EXCEEDED", "BOUND_UNIT_MISMATCH",
    "VALIDITY_PENDING", "VALIDITY_EXPIRED", "IDENTITY_MISMATCH", "BINDING_UNVERIFIED",
    "MAPPING_BLOCKED", "MAPPING_INCOMPATIBLE", "QUALIFICATION_UNRECORDED",
)


def _effect(member: dict) -> str:
    return member.get("effect", "read_only")


def _availability(contract: dict, name: str) -> str:
    return contract["members"][name].get("availability", "required")


def _instant(value: str, where: str) -> datetime:
    if not isinstance(value, str) or not INSTANT_RX.fullmatch(value):
        fail(where, "expected an instant of the form YYYY-MM-DDThh:mm:ss[.ffffff] carrying "
                    "a UTC designator or a numeric offset")
    try:
        moment = (datetime.fromisoformat(value[:-1] + "+00:00") if value[-1] in "Zz"
                  else datetime.fromisoformat(value))
    except ValueError:
        fail(where, "not a real instant")
    return moment.astimezone(timezone.utc)


def _interval(declared: dict, where: str) -> tuple[str, Fraction, Fraction]:
    """One bound's unit and ordered exact endpoints, shared by both record kinds."""
    low, high = (exact(v, f"{where}.range") for v in declared["range"])
    if low > high:
        fail(f"{where}.range", "bound endpoints reversed")
    return declared["unit"], low, high


def _bounds(bounds: dict[str, Any], where: str) -> dict[str, tuple[str, Fraction, Fraction]]:
    """Provider-side offered intervals: an offer states what it has and declares no direction."""
    return {key: _interval(bounds[key], f"{where}.{key}") for key in sorted(bounds)}


def _requirement_bounds(bounds: dict[str, Any],
                        where: str) -> dict[str, tuple[str, str, Fraction, Fraction]]:
    """Consumer-side needs as (relation, unit, low, high); relation defaults to covers."""
    result = {}
    for key in sorted(bounds):
        declared = bounds[key]
        unit, low, high = _interval(declared, f"{where}.{key}")
        relation = declared.get("relation", BOUND_DEFAULT_RELATION)
        if relation not in BOUND_RELATIONS:
            fail(f"{where}.{key}.relation", "bound relation must be one of "
                 + ", ".join(BOUND_RELATIONS))
        result[key] = (relation, unit, low, high)
    return result


def _bound_met(relation: str, offered: tuple[str, Fraction, Fraction],
               needed_low: Fraction, needed_high: Fraction) -> bool:
    """Measure the offered interval against the required interval in the required direction."""
    if relation == BOUND_WITHIN:
        return needed_low <= offered[1] and offered[2] <= needed_high
    if relation == BOUND_EQUAL:
        return offered[1] == needed_low and offered[2] == needed_high
    return offered[1] <= needed_low and needed_high <= offered[2]


def _offer_facts(offer: dict, contract: dict) -> dict:
    """Coherence of one structurally valid offer against its exact pinned contract."""
    optional = {n for n in contract["members"] if _availability(contract, n) == "optional"}
    advertised = set(offer["capabilities"])
    if not advertised <= optional:
        fail("offer.capabilities",
             "only an optional contract member can be advertised as a supported capability: "
             + ", ".join(sorted(advertised - optional)))
    bounds = _bounds(offer["bounds"], "offer.bounds")
    start = _instant(offer["valid_from"], "offer.valid_from")
    end = _instant(offer["valid_to"], "offer.valid_to")
    if end <= start:
        fail("offer.valid_to", "validity interval is empty or reversed")
    evidence = offer["qualification"]
    if evidence["state"] == "NOT_RECORDED":
        if evidence["report_sha256"] is not None or evidence["refs"]:
            fail("offer.qualification", "unrecorded evidence must not carry identifiers")
    elif evidence["report_sha256"] is None or not evidence["refs"]:
        fail("offer.qualification", "referenced evidence needs a report digest and at least one reference")
    return {
        "sha256": digest(offer),
        "capabilities": sorted(advertised),
        "advertised_unavailable": sorted(optional - advertised),
        "bounds": bounds,
        "start": start,
        "end": end,
    }


def _requirement_facts(requirement: dict, contract: dict) -> dict:
    """Coherence of one structurally valid requirement against its exact pinned contract."""
    pin = contract_pin(contract)
    if requirement["contract"] != pin:
        fail("requirement.contract", "contract reference does not match exact source")
    optional = {n for n in contract["members"] if _availability(contract, n) == "optional"}
    mandatory = set(requirement["capabilities"])
    if not mandatory <= optional:
        fail("requirement.capabilities",
             "mandatory capability must be an optional contract member; required members are already "
             "binding obligations: " + ", ".join(sorted(mandatory - optional)))
    registry = read_local_schema("profiles.json")["profiles"]
    declared = set(contract.get("profiles", []))
    registry_names = set(registry)
    security = requirement["security"]
    unknown = sorted(set(security["profiles"]) - registry_names)
    if unknown:
        fail("requirement.security.profiles", "unknown profile(s): " + ", ".join(unknown))
    absent = sorted(set(security["profiles"]) - declared)
    if absent:
        fail("requirement.security.profiles", "pinned contract does not declare profile(s): " + ", ".join(absent))
    permitted = set(security["effects"])
    relied = sorted(set(n for n in contract["members"] if _availability(contract, n) == "required") | mandatory)
    outside = sorted(n for n in relied if _effect(contract["members"][n]) not in permitted)
    if outside:
        fail("requirement.security.effects", "pinned contract declares effects outside the security policy: "
             + ", ".join(outside))
    # specification/interoperability.md:67: a profile the registry gives the trust facet turns the
    # offer's qualification evidence into a mandatory matching condition. The imposing set is the
    # pinned contract's declared profiles combined with the requirement's own, so a consumer cannot
    # defeat the contract's trust posture by omitting security.profiles; only a positive WAIVED
    # declaration in the requirement lifts the condition, and that waiver is reported, not inferred.
    posture = security.get("trust_posture", TRUST_DEFAULT_POSTURE)
    if posture not in TRUST_POSTURES:
        fail("requirement.security.trust_posture", "trust posture must be one of "
             + ", ".join(TRUST_POSTURES))
    imposing = sorted(declared | set(security["profiles"]))
    unregistered = [p for p in imposing if p not in registry]
    if unregistered:
        fail("contract.profiles", "pinned contract declares profile(s) the registry does not know: "
             + ", ".join(unregistered))
    trust_imposing = [p for p in imposing if TRUST_FACET in registry[p]["required_facets"]]
    trust_profiles = [] if posture == TRUST_WAIVED else trust_imposing
    return {
        "sha256": digest(requirement),
        "pin": pin,
        "capabilities": sorted(mandatory),
        "relied_members": relied,
        "mappings": set(requirement["mappings"]),
        "bounds": _requirement_bounds(requirement["bounds"], "requirement.bounds"),
        "providers": set(requirement["providers"]),
        "trust_profiles": trust_profiles,
        "trust_declared": trust_imposing,
        "trust_posture": posture,
    }


def validate_offer(offer: dict, contract: dict, *, as_of: str | None = None) -> dict:
    """Check one provider offer against the exact contract it pins. No evidence is resolved."""
    doc = validate(contract)
    check_tree(offer)
    structural(offer, "provider-offer.schema.json")
    if offer["contract"] != contract_pin(doc):
        fail("offer.contract", "contract reference does not match exact source")
    facts = _offer_facts(offer, doc)
    if as_of is not None:
        moment = _instant(as_of, "as_of")
        if not facts["start"] <= moment <= facts["end"]:
            fail("offer", "validity interval does not cover the supplied evaluation instant")
    return {
        "status": "VALID_REVIEW_RECORD",
        "sha256": facts["sha256"],
        "contract": offer["contract"],
        "binding": offer["binding"],
        "advertised_capabilities": facts["capabilities"],
        "advertised_unavailable": facts["advertised_unavailable"],
        "bounds": sorted(facts["bounds"]),
        "provider": offer["identity"]["provider"],
        "qualification_evidence": "NOT_VERIFIED",
        "runtime_conformance": "NOT_ASSESSED",
        "deployment_eligibility": "NOT_ASSESSED",
    }


def validate_requirement(requirement: dict, contract: dict) -> dict:
    """Check one consumer requirement against the exact contract it expects."""
    doc = validate(contract)
    check_tree(requirement)
    structural(requirement, "consumer-requirement.schema.json")
    facts = _requirement_facts(requirement, doc)
    return {
        "status": "VALID_REVIEW_RECORD",
        "sha256": facts["sha256"],
        "contract": requirement["contract"],
        "mandatory_capabilities": facts["capabilities"],
        "compatible_mappings": sorted(facts["mappings"]),
        "bounds": sorted(facts["bounds"]),
        "security_profiles": sorted(requirement["security"]["profiles"]),
        "trust_policy_profiles": facts["trust_profiles"],
        "trust_policy_posture": facts["trust_posture"],
        "trust_policy_declared": facts["trust_declared"],
        "identity_policy": "CONSTRAINED" if facts["providers"] else "NOT_RECORDED",
        "authorization": "NOT_IMPLIED",
        "deployment_eligibility": "NOT_ASSESSED",
    }


def _binding_pool(bindings: list[dict]) -> dict[tuple[Any, Any, Any], dict]:
    """Index the supplied binding records by the identity triple an offer pins, refusing duplicates.

    Depth is checked here and structural coherence later, per candidate: a malformed binding record
    must cost the one offer that names it its match, not the whole report.
    """
    pool: dict[tuple[Any, Any, Any], dict] = {}
    for record in bindings:
        check_tree(record)
        if not isinstance(record, dict):
            fail("bindings", "binding record must be an object")
        key = (record.get("id"), record.get("version"), digest(record))
        if key in pool:
            fail("bindings", "duplicate supplied binding record")
        pool[key] = record
    return pool


def _admissible_offers(offers: list[dict]) -> list[dict]:
    """Keep the offers whose record shape and ID/version uniqueness the review may act on."""
    checked: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for offer in offers:
        check_tree(offer)
        if not isinstance(offer, dict):
            fail("offers", "offer record must be an object")
        structural(offer, "provider-offer.schema.json")
        if (offer["id"], offer["version"]) in seen:
            fail("offers", "one offer record per ID and version")
        seen.add((offer["id"], offer["version"]))
        checked.append(offer)
    return checked


def _bound_refusals(needs: dict, facts: dict) -> tuple[list[str], list[str]]:
    """Keys whose need the offer does not reach, and keys whose unit the offer restates wrongly.

    The requirement states the direction of the need, so the offer is measured against it:
    an offer that falls short of a covers request is a refusal, never a match.
    """
    exceeded = []
    units = []
    for key, (relation, unit, low, high) in sorted(needs["bounds"].items()):
        offered = facts["bounds"].get(key)
        if offered is None:
            exceeded.append(key)
        elif offered[0] != unit:
            units.append(key)
        elif not _bound_met(relation, offered, low, high):
            exceeded.append(key)
    return exceeded, units


def _offer_candidate(offer: dict, needs: dict, pool: dict, moment: datetime, doc: dict) -> dict:
    """One offer's disposition for this requirement, with every reason that contributed to it.

    Reasons are collected, never short-circuited: the review record states all the ways an offer
    falls short, and the caller is expected to receive one entry per supplied offer.
    """
    reasons: list[str] = []
    detail: dict[str, list[str]] = {}
    pin = offer["contract"]
    for reason, field in (("CONTRACT_ID_MISMATCH", "id"), ("CONTRACT_VERSION_MISMATCH", "version"),
                          ("CONTRACT_DIGEST_MISMATCH", "sha256")):
        if pin[field] != needs["pin"][field]:
            reasons.append(reason)
    entry = {"offer_id": offer["id"], "offer_version": offer["version"], "offer_sha256": digest(offer),
             "contract": pin, "binding": offer["binding"]}
    if reasons:
        return {**entry, "disposition": REFUSED, "reasons": reasons, "detail": {}}
    facts = _offer_facts(offer, doc)
    if moment < facts["start"]:
        reasons.append("VALIDITY_PENDING")
    if moment > facts["end"]:
        reasons.append("VALIDITY_EXPIRED")
    if needs["providers"] and offer["identity"]["provider"] not in needs["providers"]:
        reasons.append("IDENTITY_MISMATCH")
        detail["IDENTITY_MISMATCH"] = [offer["identity"]["provider"]]
    # specification/interoperability.md:73: under a trust-bearing policy an offer with no
    # qualification evidence recorded has an unmet mandatory condition. The imposing profiles are
    # the pinned contract's declarations combined with the requirement's own, so an offer cannot
    # clear the gate because the requirement left security.profiles out. It is REFUSED rather
    # than reported as review-pending because there is no report digest and no reference for a
    # review to resolve, so a review-pending disposition would advertise a promotion path the
    # record does not have. A REFERENCED offer may still match: the identifiers exist, while this
    # module resolves none of them and reports qualification_evidence NOT_VERIFIED either way.
    if needs["trust_profiles"] and offer["qualification"]["state"] != "REFERENCED":
        reasons.append("QUALIFICATION_UNRECORDED")
        detail["QUALIFICATION_UNRECORDED"] = list(needs["trust_profiles"])
    unmet = sorted(set(needs["capabilities"]) - set(facts["capabilities"]))
    record = pool.get((offer["binding"]["id"], offer["binding"]["version"], offer["binding"]["sha256"]))
    if record is None:
        reasons.append("BINDING_UNVERIFIED")
    else:
        # Binding records are only depth-checked before they enter the pool, so a malformed one
        # reaches validate_binding. That refusal concerns this candidate's pin, not the whole
        # report: the caller supplied many offers and expects a disposition for each.
        try:
            outcome = validate_binding(doc, record)
        except InvalidContract:
            reasons.append("BINDING_UNVERIFIED")
        else:
            classes = {n: e["classification"] for n, e in record["members"].items()}
            if outcome["disposition"] == "REQUIRED_MAPPING_BLOCKED":
                reasons.append("MAPPING_BLOCKED")
                detail["MAPPING_BLOCKED"] = outcome["blocked_required_members"]
            blocked = sorted(n for n in needs["relied_members"] if classes[n] not in needs["mappings"])
            if blocked:
                reasons.append("MAPPING_INCOMPATIBLE")
                detail["MAPPING_INCOMPATIBLE"] = blocked
            unmet = sorted(set(unmet) | {c for c in facts["capabilities"] if classes[c] in DEGRADED})
    if unmet:
        reasons.append("CAPABILITY_UNSUPPORTED")
        detail["CAPABILITY_UNSUPPORTED"] = unmet
    exceeded, units = _bound_refusals(needs, facts)
    if exceeded:
        reasons.append("OPERATING_BOUNDS_EXCEEDED")
        detail["OPERATING_BOUNDS_EXCEEDED"] = exceeded
    if units:
        reasons.append("BOUND_UNIT_MISMATCH")
        detail["BOUND_UNIT_MISMATCH"] = units
    return {**entry, "disposition": MATCHED if not reasons else REFUSED,
            "reasons": reasons, "detail": detail}


def match_offers(requirement: dict, offers: list[dict], contract: dict,
                 bindings: list[dict], as_of: str) -> dict:
    """Report which supplied offers satisfy a supplied requirement at an explicit instant."""
    doc = validate(contract)
    check_tree(requirement)
    structural(requirement, "consumer-requirement.schema.json")
    needs = _requirement_facts(requirement, doc)
    if len(offers) > MAX_OFFERS:
        fail("offers", "too many supplied offers")
    if len(bindings) > MAX_BINDINGS:
        fail("bindings", "too many supplied binding records")
    moment = _instant(as_of, "as_of")
    pool = _binding_pool(bindings)
    checked = _admissible_offers(offers)
    candidates = []
    for offer in sorted(checked, key=lambda o: (o["id"], o["version"], digest(o))):
        candidates.append(_offer_candidate(offer, needs, pool, moment, doc))
    matched = sorted(c["offer_id"] for c in candidates if c["disposition"] == MATCHED)
    refused = sorted(c["offer_id"] for c in candidates if c["disposition"] == REFUSED)
    return {
        "status": MATCH_REVIEW_REQUIRED if matched else NO_OFFER_MATCHED,
        "as_of": as_of,
        "requirement_sha256": needs["sha256"],
        "contract": needs["pin"],
        "candidates": candidates,
        "matched": matched,
        "refused": refused,
        "identity_policy": "CONSTRAINED" if needs["providers"] else "NOT_RECORDED",
        "trust_policy_profiles": needs["trust_profiles"],
        "trust_policy_posture": needs["trust_posture"],
        "trust_policy_declared": needs["trust_declared"],
        "qualification_evidence": "NOT_VERIFIED",
        "selection": "NOT_PERFORMED",
        "runtime_conformance": "NOT_ASSESSED",
        "deployment_eligibility": "NOT_ASSESSED",
    }
