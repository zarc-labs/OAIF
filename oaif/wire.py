"""Small, executable, review-only wire bindings for unsigned scalar observations.

Each plan is pinned to one member and one exact contract. No runtime discovery,
arbitrary target address, external code execution, or effectful member support.
"""
from __future__ import annotations
import json
import re
import struct
from .contract import InvalidContract, canonical, digest, fail, structural, unique_dict, validate
from .value import validate_value

# Profile identity. Every reference slice in this candidate belongs to the OAIF 2.0.0
# candidate profile set, so the emitted ``profile_version`` is the declared candidate
# version from ``oaif/__init__.py``, which is the single version authority. It is neither
# the pinned contract's own ``version`` nor a version of the external technology, both of
# which are carried in separate fields. Do not restate the literal here.
from . import __version__ as PROFILE_VERSION

MAX_U32 = 0xffffffff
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
EVENT_ID = re.compile(r"[A-Za-z0-9_.-]{1,80}\Z")

def plan(contract: dict, member: str, profile: str) -> dict:
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile", "unknown or unimplemented wire profile")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member", "unknown member")
    m = contract["members"][member]
    if m["kind"] not in ("property","event") or m.get("type") != "uint32":
        fail("member", "profile implements only uint32 property/event observations")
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

def encode(contract,p,value,*,event_id=None) -> bytes:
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
        if len(body)>127:fail("wire","one-byte MQTT remaining length exceeded")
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
    if not isinstance(blob,bytes) or not 1<=len(blob)<=2048:
        fail("wire","payload must contain 1..2048 bytes")
    profile=p["profile"]; occurrence=None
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
            if blob[0]!=8 or not 2<=len(blob)<=6:fail("wire","expected one required varint field 1")
            data=blob[1:]
        else:
            if len(blob)>5:fail("wire","Avro unsigned-domain long exceeds profile width")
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
        prefix=bytes([0x30,len(blob)-2]) if 2<=len(blob)<=129 else b""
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
        if len(blob)!=4: fail("wire","expected exact four-octet observation")
        n=int.from_bytes(blob,"big")
    elif profile=="can_payload_u32_le":
        if len(blob)!=4: fail("wire","expected exact four-byte signal payload")
        n=int.from_bytes(blob,"little")
    elif profile=="modbus_read_u32":
        if len(blob)!=6 or blob[:2]!=b"\x03\x04":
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
