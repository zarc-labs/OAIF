"""Portable, bounded review-value representation. Not a runtime wire encoding."""
from fractions import Fraction
import math
import re
from .contract import (PRIMITIVES, NUMERIC, INT_RX, DEC_RX, exact, check_range,
                       check_tree, fail, structural, validate)

HEX = re.compile(r"[0-9a-f]*\Z")
FLOATS = {"float16": (5,10), "bfloat16": (8,7), "float32": (8,23), "float64": (11,52)}
# Exact pin of the binding document that defines a layout, mirroring the reverse-domain
# identifier, three-part version and SHA-256 vocabularies used by every other OAIF pin.
PIN_FIELDS = ("id", "version", "sha256")
PIN_ID = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2,}\Z")
PIN_VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\Z")
PIN_SHA = re.compile(r"[0-9a-f]{64}\Z")

def check_binding_reference(document):
    """core.md section 3 makes an opaque tensor layout conditional on a binding-defined
    layout, so a review value document that selects one must name the exact binding that
    defines it. Naming a binding never makes the value evaluable by this checker."""
    ref = document.get("binding")
    if not isinstance(ref, dict) or set(ref) != set(PIN_FIELDS) \
            or not all(isinstance(ref[k], str) for k in PIN_FIELDS):
        fail("$.binding", "opaque tensor layout requires an exact binding reference carrying id, version and sha256")
    if not (PIN_ID.fullmatch(ref["id"]) and PIN_VERSION.fullmatch(ref["version"])
            and PIN_SHA.fullmatch(ref["sha256"])):
        fail("$.binding", "binding reference is not a canonical reverse-domain identifier, three-part version and lowercase SHA-256 pin")

def numeric_value(t, v, where):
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
        bias=(1<<(e-1))-1
        mant=fraction if exponent==0 else (1<<m)+fraction
        power=(1-bias if exponent==0 else exponent-bias)-m
        return (-1 if sign else 1)*Fraction(mant)*(Fraction(2)**power)
    if len(v)>80:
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

def validate_value(contract, document):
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
    def check_range_value(v, rng, loc):
        lo,hi=[exact(x,loc) for x in rng]
        if not lo<=v<=hi:
            fail(loc,"numeric value outside declared range")
    def visit(t,v,loc):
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
            if "range" in d:check_range_value(n,d["range"],loc)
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
        check_range_value(n,spec["range"],"$.value")
