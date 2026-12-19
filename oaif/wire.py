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

# Profile identity. Every reference slice in this candidate belongs to the OAIF 2.0.0
# candidate profile set, so the emitted ``profile_version`` is the declared candidate
# version from ``oaif/__init__.py``, which is the single version authority. It is neither
# the pinned contract's own ``version`` nor a version of the external technology, both of
# which are carried in separate fields. Do not restate the literal here.
from . import __version__ as PROFILE_VERSION

PROFILES = {
    "json_u32": ("data", "RFC 8259"),
    "xml_u32": ("data", "XML 1.0 fifth edition"),
    "cbor_u32": ("data", "RFC 8949"),
    "protobuf_u32": ("data", "Protocol Buffers proto2"),
    "msgpack_u32": ("data", "MessagePack specification"),
    "can_payload_u32_le": ("data", "Classical CAN payload; OAIF little-endian signal mapping"),
    "modbus_read_u32": ("read", "Modbus Application Protocol V1.1b3 response PDU"),
    "http_openapi_u32": ("read", "HTTP/1.1 + OpenAPI 3.1.1 + JSON"),
    "cloudevents_u32": ("event", "CloudEvents 1.0 structured JSON"),
    "tcp_u32_be": ("data", "RFC 9293 TCP + OAIF fixed four-octet big-endian framing"),
    "udp_u32_be": ("data", "RFC 768 UDP + OAIF four-octet big-endian datagram"),
    "websocket_json_u32": ("data", "RFC 6455 WebSocket text message + RFC 8259 JSON"),
    "avro_long_u32": ("data", "Apache Avro binary long constrained to uint32"),
    "mqtt_publish_u32": ("event", "MQTT 3.1.1 bounded QoS 0 PUBLISH packet"),
    "coap_read_u32": ("read", "RFC 7252 CoAP fixed synthetic JSON GET response"),
}
DECIMAL = re.compile(rb"(?:0|[1-9][0-9]{0,9})\Z")

# Derivation discipline. This module owns no limit that another artefact already owns.
# The slice type and its value domain belong to the closed primitive set in
# ``oaif/contract.py``; the interchange bounds and the declared encoding set belong to
# ``schemas/wire-plan.schema.json``; the member-kind vocabulary belongs to
# ``schemas/interface.schema.json``. Each value below is read or computed from that source,
# never restated, and ``tests/test_wire_encoding.py`` pins the derivations by identity.
WIRE_TYPE = "uint32"
# A selection from the closed member-kind vocabulary, not a restatement of it: the wire
# slice carries observable readings and occurrences only, never operation/action members.
WIRE_KINDS = ("property", "event")

def primitive_maximum(type_name) -> int:
    """Upper bound of an unsigned integer primitive of the closed type set.

    ``contract.check_range`` admits ``uint{N}`` as ``0 .. (1 << N) - 1``; the slice reuses
    that width rule instead of restating a literal bound.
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
        if name not in PROFILES or name in fixed:
            fail("schema", f"wire-plan.schema.json caps the width of a profile it does not declare: {name!r}")
        if not isinstance(cap, int) or cap < 1:
            fail("schema", f"wire-plan.schema.json declares no width cap for {name!r}")
    for name, basis in framed.items():
        if name not in PROFILES or name in fixed or name in capped:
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
    return declared

DECLARED_ENCODINGS = declared_encodings()
EVENT_ID = re.compile(r"[A-Za-z0-9_.-]{1,%d}\Z" % EVENT_ID_MAX_LENGTH)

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
    return {"format":"oaif.wire-plan/2.0.0","profile":profile,"profile_version":PROFILE_VERSION,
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
    validate_value(contract,{"format":"oaif.value/2.0.0","member":p["member"],"value":value})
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
        if len(body)+2>MAX_WIDTH_OCTETS[profile]:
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

def parse_json(blob):
    # Bounded by decode(); refuse duplicate keys and non-integer numbers.
    def refuse(_): fail("wire","non-integer JSON number")
    try:
        return json.loads(blob.decode("utf-8"), object_pairs_hook=unique_dict,
                          parse_float=refuse,parse_constant=refuse)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise InvalidContract("wire: invalid JSON") from exc

def decode(contract,p,blob:bytes) -> dict:
    p=check_plan(contract,p)
    if not isinstance(blob,bytes) or not PAYLOAD_MIN_OCTETS<=len(blob)<=PAYLOAD_MAX_OCTETS:
        fail("wire",f"payload must contain {PAYLOAD_MIN_OCTETS}..{PAYLOAD_MAX_OCTETS} bytes")
    profile=p["profile"]; occurrence=None
    width=FIXED_WIDTH_OCTETS.get(profile)
    cap=MAX_WIDTH_OCTETS.get(profile)
    if width is not None and len(blob)!=width:
        fail("wire",f"{profile} is a fixed {width}-octet representation")
    if cap is not None and len(blob)>cap:
        fail("wire",f"{profile} exceeds its declared {cap}-octet representation width")
    if profile in ("json_u32","http_openapi_u32","websocket_json_u32","xml_u32"):
        body=blob
        if profile=="xml_u32":
            if not blob.startswith(b"<value>") or not blob.endswith(b"</value>"):
                fail("wire","unsupported XML scalar profile")
            body=blob[7:-8]
        if not DECIMAL.fullmatch(body): fail("wire","expected canonical unsigned decimal token")
        n=int(body)
    elif profile in ("cbor_u32","msgpack_u32"):
        prefixes={0x18:1,0x19:2,0x1a:4} if profile=="cbor_u32" else {0xcc:1,0xcd:2,0xce:4}
        first=blob[0]
        if first < (24 if profile=="cbor_u32" else 128) and len(blob)==1: n=first
        elif first in prefixes and len(blob)==prefixes[first]+1: n=int.from_bytes(blob[1:],"big")
        else: fail("wire","unsupported or malformed integer encoding")
    elif profile in ("protobuf_u32","avro_long_u32"):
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
    elif profile=="mqtt_publish_u32":
        topic=("oaif/synthetic/"+p["member"]).encode("ascii")
        prefix=bytes([0x30,len(blob)-2]) if 2<=len(blob)<=MAX_WIDTH_OCTETS[profile] else b""
        if not prefix or not blob.startswith(prefix+struct.pack(">H",len(topic))+topic):
            fail("wire","unsupported MQTT topic, flags or remaining length")
        payload=blob[4+len(topic):]
        if not DECIMAL.fullmatch(payload):fail("wire","invalid MQTT payload")
        n=int(payload)
    elif profile=="coap_read_u32":
        if not blob.startswith(bytes.fromhex("6145123401c132ff")):fail("wire","CoAP response context or format mismatch")
        if not DECIMAL.fullmatch(blob[8:]):fail("wire","invalid CoAP payload")
        n=int(blob[8:])
    elif profile in ("tcp_u32_be","udp_u32_be"):
        n=int.from_bytes(blob,"big")
    elif profile=="can_payload_u32_le":
        n=int.from_bytes(blob,"little")
    elif profile=="modbus_read_u32":
        if blob[:2]!=b"\x03\x04":
            fail("wire","not the declared two-register read-response PDU")
        n=int.from_bytes(blob[2:],"big")
    elif profile=="cloudevents_u32":
        obj=parse_json(blob)
        if not isinstance(obj,dict): fail("wire","event must be object")
        occurrence=obj.get("id")
        expected=event_header(p,occurrence)
        if set(obj)!=set(expected)|{"data"} or any(obj[k]!=v for k,v in expected.items()):
            fail("wire","event metadata or contract pin mismatch")
        n=obj["data"]
    else: fail("profile","unsupported")
    if type(n) is not int or not 0<=n<=MAX_U32:
        fail("wire","uint32 out of range")
    v=str(n); checked_value(contract,p,v)
    # Strict deterministic subset for binary and text profiles. CloudEvents object
    # order/whitespace are not semantic and need not match canonical producer order.
    if profile!="cloudevents_u32" and encode(contract,p,v)!=blob:
        fail("wire","noncanonical representation or trailing content")
    r={"format":"oaif.value/2.0.0","member":p["member"],"value":v}
    if occurrence is not None:
        return {"document":r,"event_id":occurrence,"source":event_header(p,occurrence)["source"]}
    return {"document":r}

def openapi(contract,p):
    p=check_plan(contract,p)
    if p["profile"]!="http_openapi_u32": fail("profile","requires HTTP OpenAPI profile")
    m=contract["members"][p["member"]]
    lo,hi=map(int,m.get("range",["0","4294967295"]))
    schema={"type":"integer","minimum":lo,"maximum":hi}
    return {"openapi":"3.1.1","info":{"title":contract["id"],"version":contract["version"]},
            "x-oaif-contract":p["contract"],"paths":{"/"+p["member"]:{"get":{
              "operationId":"read_"+p["member"],"responses":{"200":{"description":"Observation",
                 "content":{"application/json":{"schema":schema}}}}}}}}
