"""Portable, bounded review-value representation. Not a runtime wire encoding."""
from fractions import Fraction
from functools import lru_cache
import math
import re
from typing import Any
from .contract import (PRIMITIVES, NUMERIC, INT_RX, DEC_RX, MAX_TOKEN, exact, check_range,
                       check_tree, fail, structural, validate)

HEX = re.compile(r"[0-9a-f]*\Z")
# Every float domain this profile admits, as (exponent bits, significand bits). The pair fixes
# both the width of the stored bit pattern and, with the implicit-bias rule below, the exact
# set of rational numbers the domain can name.
FLOATS = {"float16": (5,10), "bfloat16": (8,7), "float32": (8,23), "float64": (11,52)}
# Exact pin of the binding document that defines a layout, mirroring the reverse-domain
# identifier, three-part version and SHA-256 vocabularies used by every other OAIF pin.
PIN_FIELDS = ("id", "version", "sha256")
PIN_ID = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2,}\Z")
PIN_VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\Z")
PIN_SHA = re.compile(r"[0-9a-f]{64}\Z")

# Static typing boundary (OAIF-QA-013), and the two limits on it.
#
# Every definition in this module is annotated and checked by
# ``.github/workflows/verify-typing.yml``. Two of the three ``type: ignore`` lines below share one
# cause: ``contract.fail`` is declared ``-> None`` although its body only ever raises, so a call to
# it proves nothing to the checker and the value the guard rejected stays in the type. The precise
# correction is ``fail(...) -> NoReturn`` in ``oaif/contract.py``, which this lane must not edit (the
# QA-002 lane owns it). The third line records a different limit, stated where it occurs: a range
# operand whose numeric-ness ``contract.py`` guarantees but does not declare. No annotation was
# weakened to reach a green run. Re-measure this job after QA-002 lands: an ignore that has become
# redundant stays harmless there, and the scope list is where a cleaner result would be recorded.

def float_magnitude(e: int, m: int, bits: int) -> Fraction:
    """Exact value of the finite magnitude `bits` at width (e, m), ignoring any sign bit.

    This is the one decode path for a float domain: a review value and a range boundary are
    read on the same grid, so an endpoint can never be compared against values using a
    representability rule the values themselves do not follow. A pattern whose exponent field
    is all ones is nonfinite and has no value here; the callers of this function stop below it."""
    exponent = (bits >> m) & ((1 << e) - 1)
    fraction = bits & ((1 << m) - 1)
    bias = (1 << (e - 1)) - 1
    mantissa = fraction if exponent == 0 else (1 << m) + fraction
    power = (1 - bias if exponent == 0 else exponent - bias) - m
    return Fraction(mantissa) * (Fraction(2) ** power)

def float_last(kind: str) -> int:
    """Largest finite magnitude pattern at `kind`: the last exponent field that is not all ones,
    with every significand bit set. The all-ones exponent is nonfinite and outside this review
    profile, so the domain ends below it and no boundary search may step onto such a pattern."""
    e, m = FLOATS[kind]
    return (1 << (e + m)) - (1 << m) - 1

def float_at(kind: str, index: int) -> Fraction:
    """The admitted value at ordered grid position `index` of `kind`.

    Position 0 is positive zero and each step away from zero names the next representable
    magnitude in that direction, so positions -N .. N enumerate every admitted value of the
    domain in increasing order. Negative zero names no position because the profile refuses it."""
    if index == 0:
        return Fraction(0)
    e, m = FLOATS[kind]
    magnitude = float_magnitude(e, m, abs(index))
    return magnitude if index > 0 else -magnitude

def float_floor(kind: str, bound: Fraction) -> Fraction | None:
    """Greatest value representable at `kind` that is <= `bound`, or None when the finite domain
    ends below it. This is roundTowardNegative onto the domain's own grid."""
    last = float_last(kind)
    if float_at(kind, -last) > bound:
        return None
    low, high = -last, last
    while low < high:
        middle = (low + high + 1) // 2
        if float_at(kind, middle) <= bound:
            low = middle
        else:
            high = middle - 1
    return float_at(kind, low)

def float_ceil(kind: str, bound: Fraction) -> Fraction | None:
    """Least value representable at `kind` that is >= `bound`, or None when the finite domain
    ends above it. This is roundTowardPositive onto the domain's own grid."""
    last = float_last(kind)
    if float_at(kind, last) < bound:
        return None
    low, high = -last, last
    while low < high:
        middle = (low + high) // 2
        if float_at(kind, middle) >= bound:
            high = middle
        else:
            low = middle + 1
    return float_at(kind, low)

@lru_cache(maxsize=256)
def float_span(kind: str, lo: Fraction, hi: Fraction) -> tuple[Fraction, Fraction]:
    """Outward rounding of the inclusive endpoints of a range declared on the float domain
    `kind`: the lower endpoint moves to the nearest representable value at or below it and the
    upper endpoint to the nearest representable value at or above it. Each side therefore
    admits at most the one representable value that straddles the declared limit, never an
    epsilon, and an endpoint that is already representable does not move."""
    below = float_floor(kind, lo)
    above = float_ceil(kind, hi)
    return (lo if below is None else below, hi if above is None else above)

# ``kind`` stays optional because the only in-tree caller passes numeric_domain, which answers None
# for every non-numeric declaration. No suppression is needed: membership of a dict keyed by ``str``
# does narrow the union for the checker, and FLOATS carries no None key, so the rounded branch never
# runs on that input.
def range_endpoints(kind: str | None, rng: list[str], where: str) -> tuple[Fraction, Fraction]:
    """Exact inclusive endpoints of a declared range, rounded outward to the representable grid
    of a float domain and left as exact mathematical limits for every other domain."""
    lo, hi = [exact(x, where) for x in rng]
    return float_span(kind, lo, hi) if kind in FLOATS else (lo, hi)

def numeric_domain(typ: str, named: dict[str, Any]) -> str | None:
    """The numeric primitive a declared type resolves to, or None when it resolves to no numeric
    domain. Only a float primitive supplies a range with a representable-value grid."""
    if typ in NUMERIC:
        return typ
    declaration = named.get(typ)
    if isinstance(declaration, dict) and declaration.get("kind") == "scalar":
        base = declaration.get("base")
        return base if base in NUMERIC else None
    return None

def check_binding_reference(document: dict[str, Any]) -> None:
    """core.md section 3 makes an opaque tensor layout conditional on a binding-defined
    layout, so a review value document that selects one must name the exact binding that
    defines it. Naming a binding never makes the value evaluable by this checker."""
    ref = document.get("binding")
    if not isinstance(ref, dict) or set(ref) != set(PIN_FIELDS) \
            or not all(isinstance(ref[k], str) for k in PIN_FIELDS):
        fail("$.binding", "opaque tensor layout requires an exact binding reference carrying id, version and sha256")
    if not (PIN_ID.fullmatch(ref["id"]) and PIN_VERSION.fullmatch(ref["version"])  # type: ignore[index]
            and PIN_SHA.fullmatch(ref["sha256"])):  # type: ignore[index]
        fail("$.binding", "binding reference is not a canonical reverse-domain identifier, three-part version and lowercase SHA-256 pin")

def numeric_value(t: str, v: Any, where: str) -> Fraction:
    if not isinstance(v,str):
        fail(where, "numeric review values must be quoted strings")
    if t in FLOATS:
        e, m = FLOATS[t]
        if len(v) * 4 != e + m + 1 or not HEX.fullmatch(v):
            fail(where, f"{t} needs {((e+m+1)//4)} lowercase hexadecimal digits")
        bits=int(v,16)
        sign=bits >> (e+m)
        exponent=(bits >> m) & ((1<<e)-1)
        fraction=bits & ((1<<m)-1)
        if exponent == (1<<e)-1:
            fail(where, "nonfinite float is outside this review profile")
        if sign and exponent == 0 and fraction == 0:
            fail(where, "negative zero is not admitted in this review representation")
        magnitude=float_magnitude(e,m,bits & ((1<<(e+m))-1))
        return -magnitude if sign else magnitude
    if len(v)>MAX_TOKEN:
        fail(where, "numeric value string too long")
    f=exact(v,where)
    if t == "decimal" and not DEC_RX.fullmatch(v):
        fail(where, "decimal requires canonical decimal string")
    if t == "rational" and "." in v:
        fail(where, "rational requires canonical integer or reduced fraction")
    match=re.fullmatch(r"(u?)int(8|16|32|64)", t)
    if match:
        if not INT_RX.fullmatch(v):
            fail(where,"integer requires canonical integer string")
        check_range([v,v],t,where)
    return f

def validate_value(contract: dict[str, Any], document: dict[str, Any]) -> None:
    validate(contract)
    check_tree(document)
    structural(document, "value.schema.json")
    if "member" in document:
        member=document["member"]
        if not isinstance(member,str) or member not in contract["members"]:
            fail("$.member","unknown member")
        spec=contract["members"][member]
        if spec["kind"] not in ("property","event","stream"):
            fail("$.member","select type for request/action values")
        typ=spec["type"]
    else:
        typ=document["type"]
        spec={}
    named=contract.get("types",{})
    if not isinstance(typ,str) or (typ not in PRIMITIVES and typ not in named):
        fail("$.type","unknown type")
    # ``v`` is the result of a ``visit``, which answers None for every non-numeric kind, so the
    # comparison below genuinely receives an optional. Both call sites are guarded by a declared
    # ``range`` key, which only a numeric type may carry -- but that invariant lives in
    # ``oaif/contract.py``, which this lane does not own and cannot restate here. Declaring ``v``
    # as ``Fraction`` would advertise a guarantee nothing in the checked scope proves, so the
    # honest annotation is the optional and the comparison carries the one suppression.
    def check_range_value(v: Fraction | None, rng: list[str], loc: str, kind: str | None) -> None:
        lo,hi=range_endpoints(kind,rng,loc)
        if not lo<=v<=hi:  # type: ignore[operator]
            fail(loc,"numeric value outside declared range")
    def visit(t: str, v: Any, loc: str) -> Fraction | None:
        if t in NUMERIC:
            return numeric_value(t,v,loc)
        if t=="unit":
            if v is not None:fail(loc,"unit requires null")
            return None
        if t=="bool":
            if type(v) is not bool:fail(loc,"bool requires boolean")
            return None
        d=named[t];k=d["kind"]
        if k=="scalar":
            n=visit(d["base"],v,loc)
            if "range" in d:check_range_value(n,d["range"],loc,d["base"])
            return n
        if k=="text":
            if not isinstance(v,str) or len(v.encode("utf-8"))>d["max_bytes"]:
                fail(loc,"text exceeds UTF-8 byte limit or is not text")
        elif k=="bytes":
            if not isinstance(v,str) or len(v)%2 or not HEX.fullmatch(v) or len(v)//2>d["max_bytes"]:
                fail(loc,"expected bounded lowercase hexadecimal octets")
        elif k=="record":
            if not isinstance(v,dict):fail(loc,"record requires object")
            fields=d["fields"]
            if set(v)-set(fields) or any(x["required"] and n not in v for n,x in fields.items()):
                fail(loc,"record has unknown or missing required field")
            for n,x in v.items():visit(fields[n]["type"],x,loc+"."+n)
        elif k=="enum":
            if not isinstance(v,str) or v not in d["values"]:fail(loc,"unknown enum symbol")
        elif k=="union":
            if not isinstance(v,dict) or set(v)!={"tag","value"} or not isinstance(v["tag"],str) or v["tag"] not in d["variants"]:
                fail(loc,"union requires known tag and exactly one value")
            visit(d["variants"][v["tag"]],v["value"],loc+".value")
        elif k in ("array","sequence"):
            if not isinstance(v,list):fail(loc,"expected ordered list")
            if (k=="array" and len(v)!=d["length"]) or (k=="sequence" and len(v)>d["max_items"]):
                fail(loc,"array/sequence length violation")
            for i,x in enumerate(v):visit(d["items"],x,f"{loc}[{i}]")
        elif k=="map":
            if not isinstance(v,dict) or len(v)>d["max_items"]:fail(loc,"expected bounded object map")
            for n,x in v.items():
                if len(n.encode("utf-8"))>d["max_key_bytes"]:fail(loc,"map key exceeds byte limit")
                visit(d["values"],x,loc+"."+n)
        elif k=="nullable":
            if v is not None:visit(d["value"],v,loc)
        elif k=="external":
            fail(loc,"external schema requires an independently admitted value checker")
        elif k=="tensor":
            if d["layout"]=="opaque":
                check_binding_reference(document)
                fail(loc,"opaque layout needs a binding-specific value checker")
            if not isinstance(v,dict) or set(v)!={"shape","data"} or not isinstance(v["shape"],list) or not isinstance(v["data"],list):
                fail(loc,"tensor requires shape and flat data arrays")
            shape=v["shape"]
            if len(shape)!=len(d["shape"]):fail(loc,"rank mismatch")
            for n,axis in zip(shape,d["shape"]):
                if type(n) is not int or (type(axis) is int and n!=axis) or (isinstance(axis,dict) and not 0<=n<=axis["max"]):
                    fail(loc,"dimension violates bound")
            if math.prod(shape)!=len(v["data"]):fail(loc,"shape/data count mismatch")
            for i,x in enumerate(v["data"]):visit(d["element"],x,f"{loc}.data[{i}]")
        else:fail(loc,"unsupported type")
        return None
    n=visit(typ,document["value"],"$.value")
    # An opaque selection always refuses above, so a reference surviving to here names no
    # layout obligation and would advertise a binding authority the document does not need.
    if "binding" in document:
        fail("$.binding","a binding reference is only meaningful for an opaque tensor layout")
    if "range" in spec:
        check_range_value(n,spec["range"],"$.value",numeric_domain(typ,named))
