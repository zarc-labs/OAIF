"""Decidable semantic core for the candidate description language.

Mission section 7 names thirty-five semantic obligations. This module states, per
obligation, what the OAIF description language can decide from a document alone and
what it must refuse or declare out of reach. It is runtime-independent: nothing here
imports a transport, executes target code or asks a vendor package a question. Every
check reads only declared text and exact arithmetic.

The common core is deliberately small. Rules whose semantics need a specialized
vocabulary (timing, delivery, state, robotics, resources, trust) are defined here as
*rulings over the facet documents that schema already admits*, not as new core
fields; an obligation no description language can decide from a declaration is placed
in ``OUT_OF_REACH`` with the reason, and the spec repeats that list. A pass here is a
declaration being decidable, never a runtime being correct.
"""
from fractions import Fraction
import re

from .contract import DEC_RX, INT_RX, MAX_TOKEN, RAT_RX, exact, fail
from .outcome import CATEGORIES, PHASES

# ---------------------------------------------------------------------------
# Namespace and identity (mission items: namespace and identity; interface and
# service identity; member identity; component identity; version and digest
# identity). One grammar authority: schemas/interface.schema.json states the same
# shapes; oaif/value.py pins; this module is where the shapes are defined once.
# ---------------------------------------------------------------------------

# Reverse-domain identity as core.md section 2 states it: at least three
# underscore-lowercase segments, each starting with a letter, bounded length.
NAMESPACE_RX = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2,}\Z")
NAMESPACE_MAX = 240
# The member/state token of schemas/interface.schema.json $defs/name, kept in one
# place so member addresses and frame lists cannot drift from each other.
MEMBER_NAME_RX = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
MEMBER_NAME_MAX = 80
# The pin triple every component-identity, provenance and binding reference uses.
PIN_FIELDS = ("id", "version", "sha256")
PIN_ID = NAMESPACE_RX
PIN_VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\Z")
PIN_SHA = re.compile(r"[0-9a-f]{64}\Z")
URN_PREFIX = "urn:oaif:"

# What the language can state as identity, and what each form never means.
IDENTITY_FORMS = {
    "interface": "contract id plus three-part version names one declared interface; "
                 "it names no process, host or deployment",
    "declaration": "the canonical SHA-256 digest pins the exact bytes of one declaration; "
                   "equal versions with unequal digests are distinct declarations",
    "member": "a member is addressed contract:id plus separator plus member token; "
              "no per-field runtime handle exists in the description language",
    "component": "a component, binding or provenance source is named by the exact pin triple "
                 "(id, version, sha256); partial pins are refused, never repaired",
}


def check_namespace(text, where):
    """core.md section 2 identity grammar for a reverse-domain namespace."""
    if not isinstance(text, str) or not NAMESPACE_RX.match(text) or len(text) > NAMESPACE_MAX:
        fail(where, "not a canonical reverse-domain identifier of at least three segments")
    return text


def urn_for(contract_id):
    """The one URN construction the reference tools emit for an interface identity."""
    return URN_PREFIX + check_namespace(contract_id, "contract.id")


def member_address(contract_id, member):
    """A member is addressable only as ``<contract-id>:<member-token>``; no other form exists."""
    check_namespace(contract_id, "contract.id")
    if (not isinstance(member, str) or not MEMBER_NAME_RX.match(member)
            or len(member) > MEMBER_NAME_MAX):
        fail("member", "member token is outside the declared name grammar")
    return contract_id + ":" + member


def check_pin(pin, where, absent=None, malformed=None):
    """The exact (id, version, sha256) triple, with caller-owned refusal wording.

    oaif/value.py supplies the binding-reference messages so existing refusals stay
    byte-stable; every other caller gets the generic wording and must not soften it.
    """
    if not isinstance(pin, dict) or set(pin) != set(PIN_FIELDS) \
            or not all(isinstance(pin[k], str) for k in PIN_FIELDS):
        fail(where, absent or "pin requires the exact fields id, version and sha256, all strings")
    if not (PIN_ID.fullmatch(pin["id"]) and PIN_VERSION.fullmatch(pin["version"])
            and PIN_SHA.fullmatch(pin["sha256"])):
        fail(where, malformed or "pin is not a canonical reverse-domain identifier, "
                                 "three-part version and lowercase SHA-256 digest")
    return pin


# ---------------------------------------------------------------------------
# Exceptional numeric values (mission item: exceptional numeric values). One
# admission policy; oaif/value.py delegates so the review profile has a single
# statement of what a numeric domain admits.
# ---------------------------------------------------------------------------

NUMERIC_ADMISSION = {
    "finite_only": "IEEE-style nonfinite patterns (exponent all ones) are refused, not mapped",
    "negative_zero": "refused: one zero per domain, so comparisons stay antisymmetric",
    "subnormal": "admitted and decoded to its exact rational value, never approximated",
    "infinity": "outside this review profile; a range bound already names the exact maximum",
    "nan": "outside this review profile; identity of a value is part of the claim",
}


def refuse_exceptional(sign, exponent, fraction, e, where):
    """Apply NUMERIC_ADMISSION to one decoded IEEE-style field triple.

    The two messages are the ones oaif/value.py has always emitted; tests pin them.
    """
    if exponent == (1 << e) - 1:
        fail(where, "nonfinite float is outside this review profile")
    if sign and exponent == 0 and fraction == 0:
        fail(where, "negative zero is not admitted in this review representation")
    return None


# ---------------------------------------------------------------------------
# Boolean and unit (mission item family: primitive value domains). Two-valued
# logic gets one admission statement; absence of a boolean is optionality, not
# a third value, and the unit type is the one type whose only value is null.
# oaif/value.py delegates both checks so the grammar has a single authority.
# ---------------------------------------------------------------------------

BOOLEAN_ADMISSION = {
    "domain": "exactly the two literals true and false, no third state",
    "coercion": "refused: integers, decimal strings and null never denote a boolean",
    "absence": "an absent boolean is declared optionality, not modelled as a value",
    "unit": "the unit type admits only null: presence carries no information",
}


def check_boolean(value, where):
    """Apply BOOLEAN_ADMISSION to one candidate boolean. The message is the one
    oaif/value.py has always emitted for this refusal; tests pin it."""
    if value is not True and value is not False:
        fail(where, "bool requires boolean")
    return value


def check_unit(value, where):
    """Apply the unit half of BOOLEAN_ADMISSION. The message is pinned by tests."""
    if value is not None:
        fail(where, "unit requires null")
    return value


# ---------------------------------------------------------------------------
# Fixed-point representation; scaling and offset (mission items). Exact rational
# arithmetic on a bounded word grid: the DBC slice of oaif/models.py is exactly a
# fixed-point declaration, so the grid rules live here and the projection cites them.
# ---------------------------------------------------------------------------

WORD_BITS = (8, 16, 32, 64)
ROUNDING_MODES = ("nearest_even", "toward_zero", "toward_negative", "toward_positive")
OVERFLOW_POLICIES = ("saturate", "wrap", "refuse")
# The affine pair the restricted model slices project: identity scaling. Any other
# pair needs an admitted mapping, which none of the slices declares.
IDENTITY_AFFINE = (Fraction(1), Fraction(0))


def exact_fraction(token, where):
    """Parse a declared numeric token (integer, decimal or rational) exactly, once."""
    value = exact(token, where)
    return value if isinstance(value, Fraction) else Fraction(value)


def fixed_grid(bits, signed, factor, offset, where="fixed"):
    """The raw-word and physical intervals of one fixed-point declaration.

    ``physical = offset + factor * raw`` over the two's-complement raw interval, computed
    in exact rationals so the grid endpoints never depend on host floats.
    """
    if bits not in WORD_BITS:
        fail(where + ".bits", f"fixed-point word must be one of {WORD_BITS}")
    if not isinstance(signed, bool):
        fail(where + ".signed", "signedness must be an explicit boolean")
    f = exact_fraction(factor, where + ".factor")
    o = exact_fraction(offset, where + ".offset")
    if f <= 0:
        fail(where + ".factor", "fixed-point scale must be a positive exact rational")
    raw_lo = -(1 << (bits - 1)) if signed else 0
    raw_hi = (1 << (bits - 1)) - 1 if signed else (1 << bits) - 1
    a, b = o + f * raw_lo, o + f * raw_hi
    return {"bits": bits, "signed": signed,
            "raw_lo": str(raw_lo), "raw_hi": str(raw_hi),
            "factor": str(f), "offset": str(o),
            "physical_lo": str(min(a, b)), "physical_hi": str(max(a, b)),
            "positions": str(raw_hi - raw_lo + 1)}


def _round_position(position, mode):
    """One grid position of an unrepresentable physical value, by declared rounding mode."""
    if mode == "nearest_even":
        floor = position.numerator // position.denominator
        rest = position - floor
        if rest > Fraction(1, 2) or (rest == Fraction(1, 2) and floor % 2):
            return floor + 1
        return floor
    if mode == "toward_zero":
        return int(position)
    if mode == "toward_negative":
        return position.numerator // position.denominator
    return -((-position).numerator // (-position).denominator)


def encode_fixed(value, factor, offset, bits, signed, rounding, overflow,
                 where="fixed.encode"):
    """Quantise one exact physical value onto the grid: returns (raw, flags).

    ``raw`` is the integer word; ``flags`` records ``"exact"`` or ``"rounded"``, plus
    ``"saturated"`` or ``"wrapped"`` when the declared overflow policy applies. This is
    the whole arithmetic a description language may state about a fixed-point encoding;
    which of these encodings a target actually produces is a binding question.
    """
    f = exact_fraction(factor, where + ".factor")
    o = exact_fraction(offset, where + ".offset")
    if f <= 0:
        fail(where + ".factor", "fixed-point scale must be a positive exact rational")
    if rounding not in ROUNDING_MODES:
        fail(where + ".rounding", f"rounding must be one of {ROUNDING_MODES}")
    if overflow not in OVERFLOW_POLICIES:
        fail(where + ".overflow", f"overflow policy must be one of {OVERFLOW_POLICIES}")
    grid = fixed_grid(bits, signed, factor, offset, where)
    raw_lo, raw_hi = int(grid["raw_lo"]), int(grid["raw_hi"])
    position = (exact_fraction(value, where + ".value") - o) / f
    flags = []
    if position.denominator == 1:
        raw = position.numerator
    else:
        raw = _round_position(position, rounding)
        flags.append("rounded")
    if not raw_lo <= raw <= raw_hi:
        if overflow == "refuse":
            fail(where, "physical value lies outside the fixed-point word")
        span = raw_hi - raw_lo + 1
        if overflow == "saturate":
            raw = raw_lo if raw < raw_lo else raw_hi
            flags.append("saturated")
        else:
            raw = raw_lo + (raw - raw_lo) % span
            flags.append("wrapped")
    return raw, (flags or ["exact"])


def decode_fixed(raw, factor, offset, bits, signed, where="fixed.decode"):
    """The exact physical value of one raw word; decode never approximates."""
    grid = fixed_grid(bits, signed, factor, offset, where)
    low, high = int(grid["raw_lo"]), int(grid["raw_hi"])
    if isinstance(raw, str):
        if not INT_RX.fullmatch(raw):
            fail(where + ".raw", "raw word must be a canonical integer token")
        raw = int(raw)
    if not isinstance(raw, int) or not low <= raw <= high:
        fail(where + ".raw", "raw word lies outside the declared grid")
    return exact_fraction(factor, where + ".factor") * raw + exact_fraction(offset, where + ".offset")


def affine_image(factor, offset, lo, hi, where="affine"):
    """Exact physical image of [lo, hi] under offset + factor*x, or a refusal.

    oaif/models.py calls this on every model projection: the slices declare the
    identity affine, so a projection whose range image is not the range itself is a
    mislabelled identity scaling and must not be exported.
    """
    f = exact_fraction(factor, where + ".factor")
    o = exact_fraction(offset, where + ".offset")
    a, b = o + f * exact(lo, where + ".lo"), o + f * exact(hi, where + ".hi")
    return (str(min(a, b)), str(max(a, b)))


def integer_span(bound_tokens, where, low=0, high=(1 << 32) - 1):
    """One inclusive integer bound pair, validated against the projection's word.

    Replaces a bare ``int()`` in the projection path: a non-canonical or inverted
    token is refused by name here instead of surfacing as a Python error later.
    """
    if not isinstance(bound_tokens, list) or len(bound_tokens) != 2 \
            or not all(isinstance(t, str) and INT_RX.fullmatch(t) for t in bound_tokens):
        fail(where, "bound pair must be two canonical integer tokens")
    lo, hi = int(bound_tokens[0]), int(bound_tokens[1])
    if lo > hi or lo < low or hi > high:
        fail(where, f"bound pair lies outside the inclusive [{low}, {high}] word")
    return lo, hi


# ---------------------------------------------------------------------------
# Quantities, dimensions and units (mission item). A unit code is lexical
# (contract.check_unit); what is decidable here is the pairing a quantity claims.
# ---------------------------------------------------------------------------

def check_quantity(declaration, where):
    """A declared quantity carries a unit and a bound, or neither, never a bare unit.

    A unit without an explicit range advertises a physical dimension whose limits the
    description never states, so it is refused at this layer; an unbounded plain number
    stays a number. (The interface validator admits both halves today; folding this
    into it is a proposal, not a silent behaviour change here.)
    """
    if not isinstance(declaration, dict):
        fail(where, "quantity declaration must be an object")
    unit, rng = declaration.get("unit"), declaration.get("range")
    if unit and not rng:
        fail(where + ".unit", "a declared unit must be paired with an explicit range bound")
    if rng and not isinstance(rng, list):
        fail(where + ".range", "range bound must be an inclusive token pair")
    if unit and rng:
        check_token(rng[0], where + ".range")
        check_token(rng[1], where + ".range")
    return declaration


def check_token(token, where):
    """One canonical numeric bound token of the range vocabulary (integer, decimal or rational)."""
    if not isinstance(token, str) or not (INT_RX.fullmatch(token) or DEC_RX.fullmatch(token)
                                          or RAT_RX.fullmatch(token)):
        fail(where, "bound token is not a canonical integer, decimal or rational string")
    return token


# ---------------------------------------------------------------------------
# Timestamps and clock uncertainty (mission item). The description language can
# name a UTC stamp and an uncertainty radius; it can never read a wall clock.
# ---------------------------------------------------------------------------

TIMESTAMP_RX = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(\.[0-9]{1,9})?Z\Z")
_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def check_timestamp(text, where="timestamp"):
    """One restricted RFC 3339 profile: UTC designator only, no local offsets, no leap second.

    Local-offset stamps are refused rather than normalised: normalising needs a
    timezone database, which is an external authority this checker does not hold.
    """
    if not isinstance(text, str) or len(text) > MAX_TOKEN:
        fail(where, "timestamp must be a bounded string")
    m = TIMESTAMP_RX.fullmatch(text)
    if not m:
        fail(where, "timestamp is not a UTC ('Z') RFC 3339 instant of the declared profile")
    year, month, day, hour, minute, second = (int(g) for g in m.groups()[:6])
    if month < 1 or month > 12:
        fail(where, "timestamp month is outside 1..12")
    days = _DAYS[month - 1] + (1 if month == 2 and (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 0)
    if day < 1 or day > days:
        fail(where, "timestamp day is outside the calendar month")
    if hour > 23 or minute > 59 or second > 59:
        fail(where, "timestamp time-of-day is outside the UTC day; leap seconds are outside this profile")
    return text


def clock_uncertainty(reading_ns, bound_ns, where="clock.uncertainty"):
    """The closed interval a clock reading names: [reading - bound, reading + bound], exact.

    A bound of zero is a claim of perfect knowledge and is refused: no declared clock
    kind supports it (core.md states the clock domain but never its accuracy).
    """
    if not isinstance(reading_ns, str) or not INT_RX.fullmatch(reading_ns):
        fail(where + ".reading", "clock reading must be a canonical integer nanosecond token")
    if not isinstance(bound_ns, str) or not INT_RX.fullmatch(bound_ns):
        fail(where + ".bound", "uncertainty bound must be a canonical integer nanosecond token")
    reading, bound = int(reading_ns), int(bound_ns)
    if bound <= 0:
        fail(where + ".bound", "a clock uncertainty bound must be a positive nanosecond radius")
    return (str(reading - bound), str(reading + bound))


# ---------------------------------------------------------------------------
# Coordinate systems and spatial transformations (mission items). Decidable on
# exact rationals only: floating tolerance rules belong to a binding, not the core.
# ---------------------------------------------------------------------------

def check_frames(frames, reference_frame, where="robotics"):
    """A declared frame set is non-empty, unique, and names its reference frame."""
    if not isinstance(frames, list) or not frames:
        fail(where + ".frames", "a coordinate declaration names at least one frame")
    for name in frames:
        if not isinstance(name, str) or not MEMBER_NAME_RX.match(name) or len(name) > MEMBER_NAME_MAX:
            fail(where + ".frames", "frame name is outside the declared token grammar")
    if len(set(frames)) != len(frames):
        fail(where + ".frames", "frame set repeats a name")
    if reference_frame not in frames:
        fail(where + ".reference_frame", "the reference frame must be one of the declared frames")
    return list(frames)


def _vector(components, n, where):
    if not isinstance(components, list) or len(components) != n:
        fail(where, f"spatial component list must hold exactly {n} exact numeric tokens")
    return [exact_fraction(c, where) for c in components]


def quaternion_norm_squared(components, where="quaternion"):
    """Exact squared norm of [x, y, z, w]; the unit check is equality with one, not a tolerance."""
    q = _vector(components, 4, where)
    return sum(c * c for c in q)


def check_quaternion(components, where="quaternion"):
    quaternion_norm_squared(components, where)
    if quaternion_norm_squared(components, where) != 1:
        fail(where, "rotation quaternion must have exact unit norm; tolerances are a binding question")
    return list(components)


def check_rotation_matrix(components, where="rotation_matrix"):
    """Exact orthonormality: R*R^T equals I and det(R) equals +1 over the declared rationals."""
    rows = [_vector(components[i * 3:(i + 1) * 3], 3, where) for i in range(3)]
    det = (rows[0][0] * (rows[1][1] * rows[2][2] - rows[1][2] * rows[2][1])
           - rows[0][1] * (rows[1][0] * rows[2][2] - rows[1][2] * rows[2][0])
           + rows[0][2] * (rows[1][0] * rows[2][1] - rows[1][1] * rows[2][0]))
    if det != 1:
        fail(where, "rotation matrix determinant must be exactly +1; reflections are a different declaration")
    for i in range(3):
        for j in range(3):
            dot = sum(rows[i][k] * rows[j][k] for k in range(3))
            if dot != (1 if i == j else 0):
                fail(where, "rotation matrix rows must be exactly orthonormal over the declared rationals")
    return [list(r) for r in rows]


# ---------------------------------------------------------------------------
# Quality and provenance (mission item). Quality is a closed ordinal; provenance
# is a pin. Neither claims an independent assessment happened.
# ---------------------------------------------------------------------------

QUALITY_ORDINALS = ("DECLARED", "CHECKED", "CORROBORATED_BY_IN_REPO_TESTS")


def check_quality(token, where="quality"):
    """One ordinal rung of declared quality; the ladder stops inside the repository."""
    if not isinstance(token, str) or token not in QUALITY_ORDINALS:
        fail(where, f"quality must be one of the closed ordinals {QUALITY_ORDINALS}")
    return token


def provenance_pin(pin, where="provenance"):
    """Provenance of a declared artifact is exactly its pin; a bare name is not provenance."""
    return check_pin(pin, where)


# ---------------------------------------------------------------------------
# Structured errors, acceptance and completion (mission items). The outcome
# vocabulary is owned by oaif/outcome.py; what is decidable here is the error
# catalog an interface declares beside it.
# ---------------------------------------------------------------------------

def outcome_phase(category):
    """The acceptance/completion phase of an outcome category, or None when unphased."""
    if category not in CATEGORIES:
        fail("outcome", f"{category} is not one of the outcome categories")
    return PHASES.get(category)


def check_error_catalog(contract, where="errors"):
    """Member error symbols are declared names and never shadow an outcome category.

    core.md:77 keeps the outcome vocabulary closed; an error symbol spelled like a
    category would make a report ambiguous between the two channels, so it is refused.
    """
    if not isinstance(contract, dict):
        fail(where, "error catalog requires a parsed contract")
    seen = set()
    for name, member in (contract.get("members") or {}).items():
        errors = member.get("errors")
        if errors is None:
            continue
        if not isinstance(errors, dict):
            fail(f"{where}.{name}.errors", "errors must be a closed name-to-type mapping")
        for symbol in errors:
            if not isinstance(symbol, str) or not MEMBER_NAME_RX.match(symbol) \
                    or len(symbol) > MEMBER_NAME_MAX:
                fail(f"{where}.{name}.errors.{symbol}", "error symbol is outside the name grammar")
            if symbol.lower() in CATEGORIES:
                fail(f"{where}.{name}.errors.{symbol}",
                     "error symbol shadows an outcome category; the two channels must stay distinct")
        seen.update(errors)
    return sorted(seen)


# ---------------------------------------------------------------------------
# Lifecycle rulings: stream continuity, subscription lifecycle, backpressure,
# resource ownership, memory lifecycle, state persistence, recovery (mission
# items). Each ruling reads the facet document that exists today and answers one
# question about it; nothing here invents a new core field.
# ---------------------------------------------------------------------------

def backpressure_ruling(delivery, where="delivery"):
    """What one delivery declaration commits a bounded consumer to, or a refusal."""
    if not isinstance(delivery, dict):
        fail(where, "backpressure is ruled over a declared delivery facet")
    depth = delivery.get("queue_depth")
    if depth is not None and (not isinstance(depth, int) or isinstance(depth, bool) or depth < 1):
        fail(where + ".queue_depth", "a declared queue depth must be a positive integer")
    overflow = delivery.get("overflow")
    if overflow == "reject":
        return "REFUSE_NEW"
    if overflow in ("drop_oldest", "drop_newest"):
        return "DISCLOSED_DROP_" + overflow.upper()
    if overflow == "block_bounded":
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 1:
            fail(where + ".queue_depth", "bounded blocking must declare a positive queue depth")
        return f"BOUNDED_BLOCK_{depth}"
    fail(where + ".overflow", "overflow policy must be one of the declared enumeration")


def continuity_ruling(delivery, where="delivery"):
    """The gap visibility one ordering/reliability/dedup pair commits to.

    A declared ordering is a wish until a binding implements it; this ruling states
    only what the pair means if implemented, and is the strongest claim a description
    alone supports for stream continuity.
    """
    if not isinstance(delivery, dict):
        fail(where, "continuity is ruled over a declared delivery facet")
    reliability = delivery.get("reliability")
    ordering = delivery.get("ordering")
    if reliability not in ("best_effort", "reliable") or ordering not in ("none", "per_source", "total"):
        fail(where, "continuity needs the declared reliability and ordering enumerations")
    if reliability == "reliable" and ordering == "none":
        return "GAPS_INVISIBLE_ORDER_UNSPECIFIED"
    if reliability == "reliable":
        return "NO_LOSS_" + ordering.upper()
    return "LOSS_VISIBLE_" + ordering.upper()


def persistence_ruling(state, where="state"):
    """How far one state facet's persistence and recovery claims reach, exactly."""
    if not isinstance(state, dict):
        fail(where, "persistence is ruled over a declared state facet")
    if state.get("mode") == "stateless":
        return "NONE"
    persistence = state.get("persistence")
    recovery = state.get("recovery")
    if persistence == "volatile":
        if recovery in ("restore", "reconcile"):
            fail(where + ".recovery", "a volatile store cannot promise restore or reconcile")
        return "VOLATILE_" + str(recovery).upper()
    if persistence != "durable":
        fail(where + ".persistence", "a stateful declaration must name volatile or durable persistence")
    if recovery not in ("reset", "restore", "reconcile"):
        fail(where + ".recovery", "a durable declaration must name its recovery class")
    return "DURABLE_" + recovery.upper()


# ---------------------------------------------------------------------------
# Dependency constraints and configuration variants (mission items).
# ---------------------------------------------------------------------------

def dependency_order(edges, where="dependencies"):
    """Topological order of declared dependency pairs, refusing a cycle by its leftovers.

    Edges are (from, on-which-it-depends) pairs of reverse-domain ids. A cycle means
    the configuration cannot be instantiated in any order; the description language is
    where that contradiction is cheap to catch, so it is caught here.
    """
    if not isinstance(edges, list):
        fail(where, "dependency edges must be a list of pairs")
    nodes, outgoing = set(), {}
    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 2:
            fail(where, "each dependency edge is a pair of reverse-domain identifiers")
        src, dst = (check_namespace(edge[0], where + ".from"),
                    check_namespace(edge[1], where + ".to"))
        if src == dst:
            fail(where, "a component may not depend on itself")
        nodes.update((src, dst))
        outgoing.setdefault(src, set()).add(dst)
    remaining = {n: set(outgoing.get(n, ())) for n in nodes}
    order = []
    while remaining:
        ready = sorted(n for n in remaining if not remaining[n])
        if not ready:
            fail(where, "dependency graph contains a cycle over " + ", ".join(sorted(remaining)))
        for n in ready:
            remaining.pop(n)
            order.append(n)
        for deps in remaining.values():
            for n in ready:
                deps.discard(n)
    return order


def variant_key(contract_id, version, profiles, where="variant"):
    """One canonical key for a configuration variant: identity, version, sorted profile set.

    Profile order in a declaration is authorial; variant identity is not, so the set is
    sorted here and duplicates are refused instead of silently collapsed.
    """
    check_namespace(contract_id, where + ".id")
    if not isinstance(version, str) or not PIN_VERSION.fullmatch(version):
        fail(where + ".version", "variant version must be the three-part declared form")
    if not isinstance(profiles, list) or len(set(profiles)) != len(profiles):
        fail(where + ".profiles", "variant profile list must be duplicate-free")
    for name in profiles:
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}\Z", name):
            fail(where + ".profiles", "profile token is outside the declared name form")
    suffix = "|" + "|".join(sorted(profiles)) if profiles else ""
    return f"{contract_id}@{version}{suffix}"


# ---------------------------------------------------------------------------
# Interface and type-system evolution (mission items). The tool can name every
# difference between two pinned declarations and classify the change; it can
# never rule a change compatible, which is a question for a consumer's runtime.
# ---------------------------------------------------------------------------

_DIFF_SECTIONS = (("members", "member_added", "member_removed", "member_changed"),
                  ("types", "type_added", "type_removed", "type_changed"),
                  ("facets", "facet_added", "facet_removed", "facet_changed"),
                  ("profiles", "profile_added", "profile_removed", "profile_changed"))


def declaration_diff(old, new, where="diff"):
    """The closed change list between two contract declarations of the same id."""
    if not (isinstance(old, dict) and isinstance(new, dict)):
        fail(where, "evolution compares two contract declarations")
    if old.get("id") != new.get("id"):
        fail(where + ".id", "different ids are not evolution but a different interface")
    changes = []
    if old.get("version") != new.get("version"):
        changes.append("version_changed")
    for section, added, removed, changed in _DIFF_SECTIONS:
        a, b = old.get(section) or {}, new.get(section) or {}
        if section == "profiles":
            a, b = {p: True for p in a}, {p: True for p in b}
        changes += [added for k in sorted(b) if k not in a]
        changes += [removed for k in sorted(a) if k not in b]
        changes += [changed for k in sorted(b) if k in a and b[k] != a[k]]
    rest = {k: v for k, v in old.items() if k not in {"id", "version"} and k not in
            {s for s, *_ in _DIFF_SECTIONS}}
    rest_new = {k: v for k, v in new.items() if k not in {"id", "version"} and k not in
                {s for s, *_ in _DIFF_SECTIONS}}
    if rest != rest_new:
        changes.append("other_changed")
    return changes


_EVOLUTION_PRECEDENCE = ("member_removed", "type_removed", "facet_removed", "profile_removed")


def evolution_class(changes):
    """The strongest claim a description diff supports, from a closed vocabulary.

    IDENTICAL: byte-equal apart from nothing. VERSION_ONLY: only the version moved.
    ADDITIVE: names appear, none vanish, none mutate. SUBTRACTIVE: at least one name
    disappeared. MUTATIVE: a shared name's declaration changed. A compatibility
    verdict is not in this vocabulary on purpose: it needs a consumer's runtime.
    """
    names = set(changes)
    if not names:
        return "IDENTICAL"
    if names == {"version_changed"}:
        return "VERSION_ONLY"
    if any(c in names for c in _EVOLUTION_PRECEDENCE):
        return "SUBTRACTIVE"
    if any(c.endswith("_changed") or c == "other_changed" for c in names):
        return "MUTATIVE"
    if all(c.endswith("_added") or c == "version_changed" for c in names):
        return "ADDITIVE"
    return "MUTATIVE"


# ---------------------------------------------------------------------------
# Data validity and uncertainty; optionality and nullability; explicit invalid
# and unavailable states (mission items). Declarative: these tables state which
# syntax carries each meaning, so no rule needs an invented field.
# ---------------------------------------------------------------------------

VALIDITY_FORMS = {
    "valid": "a review value that satisfies every declared bound",
    "absent": "the nullable type kind carries null; omission of an optional member is distinct",
    "unknown": "nullable null plus an availability of optional; no third null exists",
    "invalid": "refused at validation (fail closed); representable in data only through a "
               "declared union variant that a profile names, never as an implicit state",
    "unavailable": "the outcome category unavailable (oaif/outcome.py); a declaration cannot "
                   "assert a current runtime state, only that the category is offered",
    "stale": "requires the timing facet's freshness bound; without it staleness is not declarable",
}


def validity_forms():
    return dict(VALIDITY_FORMS)


def check_validity_token(token, where="validity"):
    if token not in VALIDITY_FORMS:
        fail(where, f"validity state must be one of {sorted(VALIDITY_FORMS)}")
    return token


# ---------------------------------------------------------------------------
# What OAIF 3.0.0 cannot state (mission items: service instance identity;
# vehicle, ECU and zone identity; hardware and software applicability evidence;
# memory lifecycle; subscription lifecycle; cancellation; and, within the
# asynchronous work item, the lifetime of a runtime handle). Named here so the
# specification and the tests cite one list instead of three overlapping essays.
# ---------------------------------------------------------------------------

OUT_OF_REACH = {
    "Service instance identity": "a running instance is not a document; the language can "
        "declare that instances exist (distribution facet) and pin their interface, never "
        "name or resolve one",
    "Vehicle, ECU and zone identity": "assignment is an operator or OEM authority; the "
        "language can pin a slot's grammar (check_namespace or a pin) and refuse a claim "
        "that the slot is filled",
    "Hardware and software applicability": "applicability is measured against a device, not "
        "a declaration; the language can state an applicability label and its exact pin, "
        "and every 'runs on X' claim must cite that pin, not this repository",
    "Cancellation": "the cancelled outcome category exists; whether cancellation "
        "is honoured within any bound is a runtime property no description can witness",
    "Subscription lifecycle": "a subscription is a transport relationship; the delivery and "
        "distribution facets state wishes about it, and matching (oaif/interop.py) stays a "
        "declaration comparison",
    "Memory lifecycle": "allocation, ownership transfer and destruction are runtime events; "
        "the resource and compute facets bound them and a conformance test would have to "
        "execute them, which this checker never does",
    "Resource ownership": "the same boundary as memory lifecycle: budget declarations are "
        "decidable (positive bounded integers), ownership of live buffers is not",
}


def out_of_reach():
    return dict(OUT_OF_REACH)


# ---------------------------------------------------------------------------
# Section 7 census: every mission item mapped to where its semantics lives. Keys
# are the exact mission bullet strings and tests/test_semantics.py compares them
# against the mission text itself through oaif.register.section_bullets, so this
# table cannot quietly drop an item.
# ---------------------------------------------------------------------------

CORE = "core_rule"
DECLARATIVE = "declarative_rule"
OUT = "declared_out_of_reach"
# Async work is ruled by oaif/outcome.py (an async member must declare both phases);
# the note keeps that owner visible from this census without importing a symbol.
OUTCOME_PHASE_NOTE = "oaif/outcome.py: an async operation or action declares both the " \
                     "acceptance and the completion phase; handle lifetimes are out of reach"

_SEMANTIC_ITEM_PLAN = (
    ("Namespace and identity", CORE, (check_namespace, urn_for)),
    ("Interface and service identity", CORE, (check_namespace, IDENTITY_FORMS)),
    ("Member identity", CORE, (member_address,)),
    ("Service instance identity", OUT, ()),
    ("Vehicle, ECU and zone identity", OUT, ()),
    ("Component identity", CORE, (check_pin,)),
    ("Version and digest identity", CORE, (check_pin, PIN_VERSION)),
    ("Hardware and software applicability", OUT, ()),
    ("Interface evolution", CORE, (declaration_diff, evolution_class)),
    ("Type-system evolution", CORE, (declaration_diff,)),
    ("Data validity and uncertainty", DECLARATIVE, (validity_forms, check_validity_token)),
    ("Quantities, dimensions and units", CORE, (check_quantity, check_token)),
    ("Fixed-point representation", CORE, (fixed_grid, encode_fixed, decode_fixed)),
    ("Scaling and offset", CORE, (affine_image, IDENTITY_AFFINE)),
    ("Rounding, saturation and overflow", CORE, (_round_position, ROUNDING_MODES, OVERFLOW_POLICIES)),
    ("Exceptional numeric values", CORE,
     (NUMERIC_ADMISSION, refuse_exceptional, BOOLEAN_ADMISSION, check_boolean, check_unit)),
    ("Timestamps and clock uncertainty", CORE, (check_timestamp, clock_uncertainty)),
    ("Coordinate systems", CORE, (check_frames,)),
    ("Spatial transformations", CORE, (check_quaternion, check_rotation_matrix)),
    ("Quality and provenance", CORE, (check_quality, provenance_pin)),
    ("Optionality and nullability", DECLARATIVE, (VALIDITY_FORMS,)),
    ("Explicit invalid and unavailable states", DECLARATIVE, (check_validity_token,)),
    ("Structured errors", CORE, (check_error_catalog,)),
    ("Acceptance and completion", CORE, (outcome_phase,)),
    ("Asynchronous work", DECLARATIVE, (OUTCOME_PHASE_NOTE,)),
    ("Cancellation", OUT, ()),
    ("Stream continuity", CORE, (continuity_ruling,)),
    ("Subscription lifecycle", OUT, ()),
    ("Backpressure", CORE, (backpressure_ruling,)),
    ("Resource ownership", OUT, ()),
    ("Memory lifecycle", OUT, ()),
    ("State persistence", CORE, (persistence_ruling,)),
    ("Recovery", CORE, (persistence_ruling,)),
    ("Dependency constraints", CORE, (dependency_order,)),
    ("Configuration and variants", CORE, (variant_key,)),
)

SEMANTIC_ITEMS = {name: {"home": home, "rules": rules} for name, home, rules in _SEMANTIC_ITEM_PLAN}


def item_census():
    """The section 7 items this module addresses, keyed by the mission's own bullet text."""
    return {name: row["home"] for name, row in SEMANTIC_ITEMS.items()}


def item_rule_names():
    """The published names of every rule object enumerated in the module registry."""
    return {getattr(rule, "__name__", None) for rule in _CORE_RULES} - {None}


# ---------------------------------------------------------------------------
# The capability matrix (mission section 6) structural gate. oaif/register.py
# consumes the matrix but does not own its shape; this is the shape gate, called
# by tests/test_capability_matrix.py on the committed bytes and, tamper-driven, on
# mutated copies. All authorities (test-name census, tree, domains, format) are
# passed in so this module reads no file and imports no governance module.
# ---------------------------------------------------------------------------

MATRIX_ENTRY_FIELDS = ("domain", "evidence", "families", "implementation_status",
                       "limitations", "locations", "next_action", "verification_status")
MATRIX_STATES = ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED", "IMPLEMENTED")
MATRIX_VERIFICATIONS = ("NOT_RUN", "PARTIALLY_VERIFIED")
MATRIX_FAMILIES = ("wire", "model", "native", "planned")
FAMILY_DISPOSITIONS = ("FAITHFUL", "CONDITIONAL", "LOSSY", "REFUSED", "UNEXERCISED")
_OUTSTANDING = ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED")
_EXECUTED = ("FAITHFUL", "CONDITIONAL", "LOSSY")
_TEST_TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
_MATRIX_ID = re.compile(r"CAP-[A-Z0-9]+(?:_[A-Z0-9]+)*\Z")


def check_matrix(matrix, expected_format, known_tests, tree_files, domains,
                 expected_ids=None):
    """Structural truth of the capability matrix. Returns the per-id state pairs.

    Refusals, each mirrored by a tamper test: non-object document; unexpected keys;
    ids outside the CAP grammar or the expected census; entry fields outside the
    closed set; states above the repository's self-claim ceiling; a family outside
    the four or a disposition outside the five; a NOT_IMPLEMENTED row whose families
    are in fact executed; an outstanding row with no next action; an evidence token
    no committed test defines or a path that is not in the tree; a location that is
    not a file; a domain the dashboard does not render.
    """
    if not isinstance(matrix, dict):
        fail("matrix", "the capability matrix must be a JSON object")
    if set(matrix) != {"format", "capabilities"}:
        fail("matrix", f"matrix top level must hold exactly format and capabilities, "
                       f"not {sorted(matrix)}")
    if matrix["format"] != expected_format:
        fail("matrix.format", "matrix format does not carry the candidate identity")
    rows = matrix["capabilities"]
    if not isinstance(rows, dict):
        fail("matrix.capabilities", "capabilities must be a keyed object")
    ids = sorted(rows)
    if not ids:
        fail("matrix.capabilities", "an empty capability matrix credits nothing and hides everything")
    if expected_ids is not None and ids != sorted(expected_ids):
        fail("matrix.capabilities", "matrix keys are not exactly the section 6 capability ids; "
                                    f"missing {sorted(set(expected_ids) - set(ids))}, "
                                    f"extra {sorted(set(ids) - set(expected_ids))}")
    for cid in ids:
        if not _MATRIX_ID.fullmatch(cid):
            fail(f"matrix.{cid}", "capability id is outside the CAP slug grammar")
        row = rows[cid]
        if not isinstance(row, dict) or set(row) != set(MATRIX_ENTRY_FIELDS):
            fail(f"matrix.{cid}", f"entry fields must be exactly {list(MATRIX_ENTRY_FIELDS)}")
        implementation = row["implementation_status"]
        verification = row["verification_status"]
        if implementation not in MATRIX_STATES:
            fail(f"matrix.{cid}.implementation_status",
                 f"matrix may only self-claim within {MATRIX_STATES}")
        if verification not in MATRIX_VERIFICATIONS:
            fail(f"matrix.{cid}.verification_status",
                 f"matrix may only self-claim within {MATRIX_VERIFICATIONS}")
        if row["domain"] not in domains:
            fail(f"matrix.{cid}.domain", f"{row['domain']!r} is outside the register domain vocabulary")
        families = row["families"]
        if not isinstance(families, dict) or set(families) != set(MATRIX_FAMILIES):
            fail(f"matrix.{cid}.families", f"family table must name exactly {list(MATRIX_FAMILIES)}")
        for family, disposition in families.items():
            if disposition not in FAMILY_DISPOSITIONS:
                fail(f"matrix.{cid}.families.{family}",
                     f"disposition must be one of {FAMILY_DISPOSITIONS}")
        executed = [f for f, d in families.items() if d in _EXECUTED]
        if implementation == "NOT_IMPLEMENTED" and executed:
            fail(f"matrix.{cid}", f"families {sorted(executed)} are executed, so the row "
                                  "is not NOT_IMPLEMENTED")
        if implementation in _OUTSTANDING and not str(row["next_action"]).strip():
            fail(f"matrix.{cid}.next_action", "outstanding work must name its next action")
        if implementation != "NOT_IMPLEMENTED" and not row["evidence"]:
            fail(f"matrix.{cid}.evidence", "a claimed capability with no evidence is an assertion")
        if verification != "NOT_RUN" and not row["evidence"]:
            fail(f"matrix.{cid}.evidence", "verification claims with no evidence are refusals")
        for field in ("limitations",):
            if not str(row[field]).strip():
                fail(f"matrix.{cid}.{field}", "a capability entry without a limitation sentence "
                                              "reads as finished work")
        for cited in row["evidence"]:
            if not isinstance(cited, str) or not cited:
                fail(f"matrix.{cid}.evidence", "evidence items are non-empty strings")
            if _TEST_TOKEN.fullmatch(cited) and cited not in known_tests:
                fail(f"matrix.{cid}.evidence", f"{cited} is cited but no committed test defines it")
            if "/" in cited and "#" not in cited and cited not in tree_files:
                fail(f"matrix.{cid}.evidence", f"{cited} is not a file in the tree")
        if not isinstance(row["locations"], list) or not row["locations"]:
            fail(f"matrix.{cid}.locations", "every capability points at where it lives, or it has no entry")
        for rel in row["locations"]:
            if rel not in tree_files:
                fail(f"matrix.{cid}.locations", f"{rel} is not a file in the tree")
    return {cid: (rows[cid]["implementation_status"], rows[cid]["verification_status"])
            for cid in ids}


# The registry every public name above appears in; oaif/semantics.py is in the CLI
# import closure (oaif/value.py imports it), and this tuple is the single place the
# module enumerates its own surface for the closure gate and for tests.
_CORE_RULES = (
    check_namespace, urn_for, member_address, check_pin, refuse_exceptional,
    check_boolean, check_unit,
    exact_fraction, fixed_grid, encode_fixed, decode_fixed, affine_image, integer_span,
    check_quantity, check_token, check_timestamp, clock_uncertainty, check_frames,
    quaternion_norm_squared, check_quaternion, check_rotation_matrix, check_quality,
    provenance_pin, outcome_phase, check_error_catalog, backpressure_ruling,
    continuity_ruling, persistence_ruling, dependency_order, variant_key,
    declaration_diff, evolution_class, check_validity_token, validity_forms,
    out_of_reach, item_census, check_matrix, item_rule_names,
)
