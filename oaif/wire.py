"""Small, executable, review-only wire bindings for unsigned scalar observations.

Each plan is pinned to one member and one exact contract. No runtime discovery,
arbitrary target address, external code execution, or effectful member support.
"""
from __future__ import annotations
import json
import re
import struct
from .contract import (PRIMITIVES, InvalidContract, canonical, digest, fail,
                       read_local_schema, structural, unique_dict, validate)
from .value import validate_value

# Profile identity. Every reference slice in this candidate belongs to the interface grammar this
# package speaks, so the emitted ``profile_version`` is the grammar identity declared in
# ``oaif/__init__.py`` and not the release version: a patch release re-publishes the same profile set
# unchanged. It is also neither the pinned contract's own ``version`` nor a version of the external
# technology, both of which are carried in separate fields. Do not restate the literal here.
from . import GRAMMAR_IDENTITY as PROFILE_VERSION

# The registry table lives in the dependency leaf ``oaif/profile_registry.py`` (OAIF-QA-007), so the
# module that reports the catalogue can read the profile names without importing this module's
# encoders. The binding keeps ``oaif.wire.PROFILES`` the very same dict object every existing reader,
# schema cross-check and test already resolves, and this module stays the only place that derives
# ``PROFILE_VERSION`` from the package above.
from .profile_registry import WIRE_PROFILES as PROFILES
DECIMAL = re.compile(rb"(?:0|[1-9][0-9]{0,9})\Z")

# Derivation discipline. This module owns no limit that another artefact already owns.
# The slice's value domain comes from the closed primitive set in ``oaif/contract.py``;
# the interchange bounds and the declared encoding set are read from
# ``schemas/wire-plan.schema.json``; the member-kind vocabulary is read from
# ``schemas/interface.schema.json``. Each such value is read or computed from that source
# at import and re-checked by ``tests/test_wire_encoding.py`` by identity, so removing a
# declaration moves or breaks this slice instead of silently widening it. Two things stay
# declared here, because they are the slice's own policy and no artefact states them: the
# accepted member type (``WIRE_TYPE``) and the member-kind selection (``WIRE_KIND_SELECTION``).
# Both are checked against the sources they narrow, so they cannot drift out of them.
WIRE_TYPE = "uint32"
# The wire slice carries observable readings and occurrences only, never operation, action
# or stream members. This selection is validated against the closed vocabulary below.
WIRE_KIND_SELECTION = ("property", "event")

def primitive_maximum(type_name) -> int:
    """Upper bound of an unsigned integer primitive of the closed type set.

    ``contract.check_range`` admits ``uint{N}`` as ``0 .. (1 << N) - 1``; the slice applies
    that same width rule to its declared type instead of restating a numeric bound, and
    refuses any name the closed set does not carry as an unsigned integer type.
    """
    digits = re.fullmatch(r"uint(8|16|32|64)", type_name) if isinstance(type_name, str) else None
    if digits is None or type_name not in PRIMITIVES:
        fail("type", f"{type_name!r} is not an unsigned primitive of the closed type set")
    return (1 << int(digits[1])) - 1

# Kept under its published name: ``oaif/models.py`` imports ``MAX_U32``.
MAX_U32 = primitive_maximum(WIRE_TYPE)

def declared_slice_bounds() -> tuple[dict, dict, dict, dict]:
    """Read the interchange bounds and payload width model this slice's own schema declares."""
    try:
        bounds = read_local_schema("wire-plan.schema.json")["$defs"]["slice_bounds"]
        scalars = {key: bounds["properties"][key]["const"] for key in
                   ("payload_min_octets", "payload_max_octets", "event_id_max_length", "member_max_length")}
        widths = {key: {name: body["const"] for name, body in bounds["properties"][key]["properties"].items()}
                  for key in ("fixed_width_octets", "max_width_octets", "octet_bounded_profiles")}
    except KeyError as exc:
        fail("schema", f"wire-plan.schema.json declares no slice bound {exc}")
    if not 1 <= scalars["payload_min_octets"] <= scalars["payload_max_octets"]:
        fail("schema", "wire-plan.schema.json declares an inverted or empty payload bound")
    fixed, capped, framed = (widths["fixed_width_octets"], widths["max_width_octets"],
                             widths["octet_bounded_profiles"])
    for name, width in fixed.items():
        if name not in PROFILES:
            fail("schema", f"wire-plan.schema.json bounds the unknown wire profile {name!r}")
        if not isinstance(width, int) or width < 1:
            fail("schema", f"wire-plan.schema.json declares no fixed width for {name!r}")
    for name, cap in capped.items():
        if name not in PROFILES:
            fail("schema", f"wire-plan.schema.json bounds the unknown wire profile {name!r}")
        if name in fixed:
            fail("schema", f"wire-plan.schema.json gives a width basis twice for {name!r}")
        if not isinstance(cap, int) or cap < 1:
            fail("schema", f"wire-plan.schema.json declares no width cap for {name!r}")
    for name, basis in framed.items():
        if name not in PROFILES:
            fail("schema", f"wire-plan.schema.json bounds the unknown wire profile {name!r}")
        if name in fixed or name in capped:
            fail("schema", f"wire-plan.schema.json gives a width basis twice for {name!r}")
        if not isinstance(basis, str) or not basis:
            fail("schema", f"wire-plan.schema.json declares no width basis for {name!r}")
    # The three width maps partition the registry: every declared encoding states exactly one
    # width basis, so a new profile cannot quietly fall outside the width model.
    outside = sorted(set(PROFILES) - (set(fixed) | set(capped) | set(framed)))
    if outside:
        fail("schema", "wire-plan.schema.json declares no representation width basis for: " + ", ".join(outside))
    return scalars, fixed, capped, framed

BOUNDS, FIXED_WIDTH_OCTETS, MAX_WIDTH_OCTETS, FRAMED_WIDTH_PROFILES = declared_slice_bounds()
PAYLOAD_MIN_OCTETS = BOUNDS["payload_min_octets"]
PAYLOAD_MAX_OCTETS = BOUNDS["payload_max_octets"]
EVENT_ID_MAX_LENGTH = BOUNDS["event_id_max_length"]

def declared_encodings() -> frozenset:
    """Profile names whose encoding this schema declares, cross-checked against the registry."""
    try:
        declared = frozenset(read_local_schema("wire-plan.schema.json")["properties"]["profile"]["enum"])
    except KeyError as exc:
        fail("schema", f"wire-plan.schema.json declares no profile enum ({exc})")
    missing = sorted(set(PROFILES) - declared)
    if missing:
        fail("profile", "registry profile has no declared encoding in wire-plan.schema.json: " + ", ".join(missing))
    extra = sorted(declared - set(PROFILES))
    if extra:
        fail("profile", "wire-plan.schema.json declares an encoding this slice does not implement: " + ", ".join(extra))
    return declared

DECLARED_ENCODINGS = declared_encodings()

def declared_member_kinds() -> frozenset:
    """The closed member-kind vocabulary the interface schema declares, read from that schema."""
    try:
        branches = read_local_schema("interface.schema.json")["$defs"]["member"]["oneOf"]
        vocabulary = frozenset(branch["properties"]["kind"]["const"] for branch in branches)
    except (KeyError, TypeError) as exc:
        fail("schema", f"interface.schema.json declares no closed member-kind vocabulary ({exc})")
    if not vocabulary:
        fail("schema", "interface.schema.json declares an empty member-kind vocabulary")
    return vocabulary

MEMBER_KINDS = declared_member_kinds()

def wire_member_kinds() -> tuple:
    """The slice's member-kind selection, refused if it leaves the declared vocabulary."""
    outside = sorted(set(WIRE_KIND_SELECTION) - set(declared_member_kinds()))
    if outside:
        fail("schema", "wire slice selects member kinds interface.schema.json does not declare: "
             + ", ".join(outside))
    return tuple(WIRE_KIND_SELECTION)

WIRE_KINDS = wire_member_kinds()
EVENT_ID = re.compile(r"[A-Za-z0-9_.-]{1,%d}\Z" % EVENT_ID_MAX_LENGTH)

def declared_cap(profile):
    """The declared width cap of a variable-width profile, refused when it carries none.

    The width maps partition the registry, but a profile can still be declared fixed or framed;
    the two MQTT sites need a cap specifically, so an absent declaration is a refusal here
    rather than a lookup crash on the interchange path.
    """
    cap = MAX_WIDTH_OCTETS.get(profile)
    if cap is None:
        fail("schema", f"wire-plan.schema.json gives {profile!r} no capped width basis")
    return cap

def plan(contract: dict, member: str, profile: str) -> dict:
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile", "unknown or unimplemented wire profile")
    if profile not in DECLARED_ENCODINGS:
        fail("profile", "profile encoding is not declared in wire-plan.schema.json")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member", "unknown member")
    m = contract["members"][member]
    if m["kind"] not in WIRE_KINDS:
        fail("member", "wire slice carries only " + "/".join(WIRE_KINDS) + " members")
    if m.get("type") != WIRE_TYPE:
        fail("member", f"wire slice implements only {WIRE_TYPE} observations")
    if m["kind"] == "property" and m["access"] != "read":
        fail("member", "wire exercise is read-only")
    if contract.get("profiles") or contract.get("facets") or contract.get("required_extensions"):
        fail("contract", "wire exercise does not assess specialized facets or mandatory extensions")
    scope, technology = PROFILES[profile]
    if scope == "read" and m["kind"] != "property":
        fail("member", "requires read-only property")
    if scope == "event" and m["kind"] != "event":
        fail("member", "requires event")
    return {"format":f"oaif.wire-plan/{PROFILE_VERSION}","profile":profile,"profile_version":PROFILE_VERSION,
            "contract":{"id":contract["id"],"version":contract["version"],"sha256":digest(contract)},
            "member":member,"technology":technology,
            "scope":"ONE_MEMBER_REVIEW_ONLY"}

def check_plan(contract: dict, p: dict) -> dict:
    if not isinstance(p,dict) or not isinstance(p.get("member"),str) or not isinstance(p.get("profile"),str):
        fail("plan","invalid plan")
    structural(p,"wire-plan.schema.json")
    expected = plan(contract,p["member"],p["profile"])
    if p != expected:
        fail("plan","plan differs from exact supported profile and contract identity")
    return expected

def checked_value(contract,p,value) -> int:
    validate_value(contract,{"format":f"oaif.value/{PROFILE_VERSION}","member":p["member"],"value":value})
    return int(value)

def varint(n):
    out=bytearray()
    while n >= 128:
        out.append((n & 127)|128); n >>= 7
    out.append(n)
    return bytes(out)

def cbor(n):
    if n < 24: return bytes([n])
    if n < 256: return b"\x18"+bytes([n])
    if n < 65536: return b"\x19"+struct.pack(">H",n)
    return b"\x1a"+struct.pack(">I",n)

def msgpack(n):
    if n < 128: return bytes([n])
    if n < 256: return b"\xcc"+bytes([n])
    if n < 65536: return b"\xcd"+struct.pack(">H",n)
    return b"\xce"+struct.pack(">I",n)

def event_header(p,event_id):
    if not isinstance(event_id,str) or not EVENT_ID.fullmatch(event_id):
        fail("event_id","need explicit bounded event occurrence ID")
    pin=p["contract"]
    return {"specversion":"1.0","id":event_id,"source":"urn:oaif:"+pin["id"],
            "type":pin["id"]+"."+p["member"],"datacontenttype":"application/json",
            "dataschema":"urn:oaif:sha256:"+pin["sha256"]}

def _encode(contract,p,value,*,event_id=None) -> bytes:
    p=check_plan(contract,p)
    n=checked_value(contract,p,value)
    profile=p["profile"]
    if profile != "cloudevents_u32" and event_id is not None:
        fail("event_id","only CloudEvents carries an event ID")
    if profile in ("json_u32","http_openapi_u32","websocket_json_u32"): return str(n).encode("ascii")
    if profile=="xml_u32": return b"<value>"+str(n).encode("ascii")+b"</value>"
    if profile=="cbor_u32": return cbor(n)
    if profile=="protobuf_u32": return b"\x08"+varint(n)
    if profile=="avro_long_u32": return varint(n*2)
    if profile=="mqtt_publish_u32":
        topic=("oaif/synthetic/"+p["member"]).encode("ascii")
        body=struct.pack(">H",len(topic))+topic+str(n).encode("ascii")
        if len(body)+2>declared_cap(profile):
            fail("wire","one-byte MQTT remaining length exceeded")
        return bytes([0x30,len(body)])+body
    if profile=="coap_read_u32":
        return bytes.fromhex("6145123401c132ff")+str(n).encode("ascii")
    if profile=="msgpack_u32": return msgpack(n)
    if profile=="can_payload_u32_le": return struct.pack("<I",n)
    if profile in ("tcp_u32_be","udp_u32_be"): return struct.pack(">I",n)
    if profile=="modbus_read_u32": return b"\x03\x04"+struct.pack(">I",n)
    if profile=="cloudevents_u32":
        return canonical(dict(event_header(p,event_id),data=n))
    fail("profile","unsupported")

def encode(contract,p,value,*,event_id=None) -> bytes:
    """Produce one observation payload and refuse it if it leaves the declared bound.

    The bound is the same envelope ``decode`` applies to a received payload, so a producer
    can never emit an observation this slice would refuse to read back.
    """
    blob=_encode(contract,p,value,event_id=event_id)
    if not PAYLOAD_MIN_OCTETS<=len(blob)<=PAYLOAD_MAX_OCTETS:
        fail("wire",f"encoded payload leaves the declared {PAYLOAD_MIN_OCTETS}..{PAYLOAD_MAX_OCTETS} octet bound")
    width=FIXED_WIDTH_OCTETS.get(p["profile"])
    if width is not None and len(blob)!=width:
        fail("wire",f"{p['profile']} is a fixed {width}-octet representation")
    cap=MAX_WIDTH_OCTETS.get(p["profile"])
    if cap is not None and len(blob)>cap:
        fail("wire",f"{p['profile']} exceeds its declared {cap}-octet representation width")
    return blob

def parse_json(blob, where="wire"):
    # Bounded by decode(); refuse duplicate keys and non-integer numbers. `where` names the
    # module reading the blob, which is not always this one.
    def refuse(_): fail(where,"non-integer JSON number")
    def hook(pairs): return unique_dict(pairs,where)
    try:
        return json.loads(blob.decode("utf-8"), object_pairs_hook=hook,
                          parse_float=refuse,parse_constant=refuse)
    except InvalidContract:
        # The hooks above raise a refusal that already names its guard. Because InvalidContract
        # is a ValueError, the handler below would otherwise flatten every one of them into
        # "invalid JSON" and the caller would lose which rule fired.
        raise
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise InvalidContract(f"{where}: invalid JSON") from exc

def _declared_width_guard(profile,blob:bytes) -> None:
    """Refuse a payload whose octet count contradicts the width basis this profile declares.

    The two bases are exclusive by ``declared_slice_bounds``: a profile is either fixed-width or
    capped, so at most one of these refusals can ever be reachable for a given profile.
    """
    width=FIXED_WIDTH_OCTETS.get(profile)
    cap=MAX_WIDTH_OCTETS.get(profile)
    if width is not None and len(blob)!=width:
        fail("wire",f"{profile} is a fixed {width}-octet representation")
    if cap is not None and len(blob)>cap:
        fail("wire",f"{profile} exceeds its declared {cap}-octet representation width")

def _read_decimal_scalar(profile,blob:bytes) -> int:
    """Read the canonical unsigned decimal token a JSON-family or XML scalar profile carries."""
    body=blob
    if profile=="xml_u32":
        if not blob.startswith(b"<value>") or not blob.endswith(b"</value>"):
            fail("wire","unsupported XML scalar profile")
        body=blob[7:-8]
    if not DECIMAL.fullmatch(body): fail("wire","expected canonical unsigned decimal token")
    n=int(body)
    return n

def _read_prefixed_integer(profile,blob:bytes) -> int:
    """Read the CBOR/msgpack unsigned integer, which states its own width in its first octet."""
    prefixes={0x18:1,0x19:2,0x1a:4} if profile=="cbor_u32" else {0xcc:1,0xcd:2,0xce:4}
    first=blob[0]
    if first < (24 if profile=="cbor_u32" else 128) and len(blob)==1: n=first
    elif first in prefixes and len(blob)==prefixes[first]+1: n=int.from_bytes(blob[1:],"big")
    else: fail("wire","unsupported or malformed integer encoding")
    return n

def _read_varint_scalar(profile,blob:bytes) -> int:
    """Read the Protobuf field-1 varint, or the ZigZag Avro long the same varint carries."""
    if profile=="protobuf_u32":
        if blob[0]!=8 or len(blob)<2:fail("wire","expected one required varint field 1")
        data=blob[1:]
    else:
        data=blob
    n=0
    for i,b in enumerate(data):
        n|=(b&127)<<(7*i)
        if bool(b&128)!=(i<len(data)-1):fail("wire","varint termination/trailing fields")
    if profile=="avro_long_u32":
        if n&1:fail("wire","negative Avro long outside uint32 domain")
        n//=2
    return n

def _read_mqtt_envelope(p,profile,blob:bytes) -> int:
    """Read the payload of the one synthetic topic this plan's member can name."""
    topic=("oaif/synthetic/"+p["member"]).encode("ascii")
    prefix=bytes([0x30,len(blob)-2]) if 2<=len(blob)<=declared_cap(profile) else b""
    if not prefix or not blob.startswith(prefix+struct.pack(">H",len(topic))+topic):
        fail("wire","unsupported MQTT topic, flags or remaining length")
    payload=blob[4+len(topic):]
    if not DECIMAL.fullmatch(payload):fail("wire","invalid MQTT payload")
    n=int(payload)
    return n

def _read_coap_response(blob:bytes) -> int:
    """Read the payload the fixed CoAP response context this slice emits is followed by."""
    if not blob.startswith(bytes.fromhex("6145123401c132ff")):fail("wire","CoAP response context or format mismatch")
    if not DECIMAL.fullmatch(blob[8:]):fail("wire","invalid CoAP payload")
    n=int(blob[8:])
    return n

def _read_modbus_response(blob:bytes) -> int:
    """Read the four register octets of the declared Modbus read-response PDU."""
    if blob[:2]!=b"\x03\x04":
        fail("wire","not the declared two-register read-response PDU")
    n=int.from_bytes(blob[2:],"big")
    return n

def _read_cloud_event(p,blob:bytes) -> tuple[int, str]:
    """Read one CloudEvents envelope, returning its value and the occurrence ID it carries.

    Declared-representation gate. Object member order is not part of the JSON data model and
    the independent peer emits the CloudEvents metadata order, so order stays non-semantic for
    this profile. Framing is a different property: the slice declares compact separators and no
    insignificant whitespace, so an indented or space-padded event is a format this declaration
    does not name. Re-serialising the parsed object in the order it arrived reproduces exactly
    the text this profile accepts, which refuses padded and escaped-form framing while leaving
    order free. Duplicate names and trailing content are refused earlier, by the reader.
    """
    obj=parse_json(blob)
    if not isinstance(obj,dict): fail("wire","event must be object")
    occurrence=obj.get("id")
    expected=event_header(p,occurrence)
    if set(obj)!=set(expected)|{"data"} or any(obj[k]!=v for k,v in expected.items()):
        fail("wire","event metadata or contract pin mismatch")
    if json.dumps(obj,separators=(",",":"),ensure_ascii=False).encode("utf-8")!=blob:
        fail("wire","noncanonical representation or trailing content")
    n=obj["data"]
    return n, occurrence

def decode(contract,p,blob:bytes) -> dict:
    p=check_plan(contract,p)
    if not isinstance(blob,bytes) or not PAYLOAD_MIN_OCTETS<=len(blob)<=PAYLOAD_MAX_OCTETS:
        fail("wire",f"payload must contain {PAYLOAD_MIN_OCTETS}..{PAYLOAD_MAX_OCTETS} bytes")
    profile=p["profile"]; occurrence=None
    _declared_width_guard(profile,blob)
    if profile in ("json_u32","http_openapi_u32","websocket_json_u32","xml_u32"):
        n=_read_decimal_scalar(profile,blob)
    elif profile in ("cbor_u32","msgpack_u32"):
        n=_read_prefixed_integer(profile,blob)
    elif profile in ("protobuf_u32","avro_long_u32"):
        n=_read_varint_scalar(profile,blob)
    elif profile=="mqtt_publish_u32":
        n=_read_mqtt_envelope(p,profile,blob)
    elif profile=="coap_read_u32":
        n=_read_coap_response(blob)
    elif profile in ("tcp_u32_be","udp_u32_be"):
        n=int.from_bytes(blob,"big")
    elif profile=="can_payload_u32_le":
        n=int.from_bytes(blob,"little")
    elif profile=="modbus_read_u32":
        n=_read_modbus_response(blob)
    elif profile=="cloudevents_u32":
        n,occurrence=_read_cloud_event(p,blob)
    else: fail("profile","unsupported")
    if type(n) is not int or not 0<=n<=MAX_U32:
        fail("wire","uint32 out of range")
    v=str(n); checked_value(contract,p,v)
    # Strict deterministic subset for the binary and text profiles: the received bytes must be what
    # this slice would itself emit. cloudevents_u32 is exempt from byte equality with the canonical
    # producer form because its member order is declared non-semantic; it carries its own framing
    # gate above instead, so the exemption covers ordering and nothing else.
    if profile!="cloudevents_u32" and encode(contract,p,v)!=blob:
        fail("wire","noncanonical representation or trailing content")
    r={"format":f"oaif.value/{PROFILE_VERSION}","member":p["member"],"value":v}
    if occurrence is not None:
        return {"document":r,"event_id":occurrence,"source":event_header(p,occurrence)["source"]}
    return {"document":r}

def openapi(contract,p):
    p=check_plan(contract,p)
    if p["profile"]!="http_openapi_u32": fail("profile","requires HTTP OpenAPI profile")
    m=contract["members"][p["member"]]
    lo,hi=map(int,m.get("range",["0",str(MAX_U32)]))
    schema={"type":"integer","minimum":lo,"maximum":hi}
    return {"openapi":"3.1.1","info":{"title":contract["id"],"version":contract["version"]},
            "x-oaif-contract":p["contract"],"paths":{"/"+p["member"]:{"get":{
              "operationId":"read_"+p["member"],"responses":{"200":{"description":"Observation",
                 "content":{"application/json":{"schema":schema}}}}}}}}
