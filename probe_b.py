import copy, json, sys
sys.path.insert(0, "C:/workspace/wt/p5-wire")
from oaif import wire
from oaif.contract import (PRIMITIVES, ROOT, InvalidContract, canonical, check_range,
                           digest, load, validate)

DOC = load(ROOT / "examples/bindings/observation.yaml")
IFACE = json.loads((ROOT / "schemas/interface.schema.json").read_text(encoding="utf-8"))
out = []


def v(call, *a, **k):
    try:
        r = call(*a, **k)
        if isinstance(r, bytes):
            return "OK " + r.hex()
        if isinstance(r, dict):
            return "OK " + json.dumps(r, sort_keys=True)[:150]
        return "OK " + repr(r)
    except InvalidContract as e:
        return "REFUSE " + str(e)[:110]
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:80]


def member_for(p):
    return "observed" if wire.PROFILES[p][0] == "event" else "count"


def plan(p, doc=None, m=None):
    return wire.plan(DOC if doc is None else doc, member_for(p) if m is None else m, p)


def ctx(p):
    return {"event_id": "we-occurrence-1"} if p == "cloudevents_u32" else {}


out.append("== 8 multi-member plan pinning")
d = copy.deepcopy(DOC)
d["members"] = {"a": {"kind": "property", "type": "uint32", "access": "read"},
                "b": {"kind": "property", "type": "uint32", "access": "read"},
                "c": {"kind": "event", "type": "uint32"}}
out.append("multi validate=" + v(validate, d)[:34])
pinned = wire.plan(d, "b", "json_u32")
out.append("pinned=" + json.dumps(pinned, sort_keys=True))
out.append("format==version-derived: " + str(pinned["format"] == "oaif.wire-plan/" + wire.PROFILE_VERSION))
for extra in ({"members": ["a", "b"]}, {"members": {"a": "b"}}, {"member_list": ["a"]},
              {"member": ["a", "b"]}, {"member": {"name": "b"}}, {"member": 2}, {"member": "b b"},
              {"member": None}, {"note": "two members"}, {"scope": "ANY_MEMBER"},
              {"format": "oaif.wire-plan/1.0.0"}, {"profile_version": "1.0.0"},
              {"technology": ""}, {"contract": {}}, {"profile": "json_u64"}):
    c = dict(pinned, **extra)
    out.append(f"{sorted(extra)!s:34} check_plan={v(wire.check_plan, d, c)[:56]:58} encode={v(wire.encode, d, c, '1')[:40]:42} decode={v(wire.decode, d, c, b'1')[:40]}")

out.append("== 9 identity drift")
pb = plan("protobuf_u32")
out.append("check_plan clean=" + v(wire.check_plan, DOC, pb)[:60])
mut = copy.deepcopy(DOC)
mut["description"] = "Same declared interface, different bytes."
out.append("mutated id same=" + str(mut["id"] == DOC["id"]) + " digest differs=" + str(digest(mut) != digest(DOC)))
out.append("check_plan(mut,pb)=" + v(wire.check_plan, mut, pb)[:70])
out.append("encode(mut,pb)=" + v(wire.encode, mut, pb, "1")[:70])
out.append("decode(mut,pb)=" + v(wire.decode, mut, pb, b"\x08\x01")[:70])
for key, bad in (("sha256", "0" * 64), ("id", "org.example.we_other"), ("version", "9.9.9")):
    e = copy.deepcopy(pb)
    e["contract"][key] = bad
    out.append(f"pin {key}: check_plan={v(wire.check_plan, DOC, e)[:56]:58} encode={v(wire.encode, DOC, e, '1')[:44]}")
for field, bad in (("technology", "RFC 8259"), ("profile", "json_u32"), ("scope", "ONE_MEMBER_REVIEW_ONLY "),
                   ("member", "observed"), ("format", "oaif.wire-plan/2.0.0")):
    e = dict(pb)
    e[field] = bad
    out.append(f"field {field}: {v(wire.check_plan, DOC, e)[:70]}")
out.append("json round-trip plan=" + v(wire.check_plan, DOC, json.loads(json.dumps(pb)))[:60])

out.append("== 10 event occurrence identity")
ce = plan("cloudevents_u32")
out.append("no id=" + v(wire.encode, DOC, ce, "1")[:70])
bounded = "x" * wire.BOUNDS["event_id_max_length"]
out.append("80 chars=" + v(wire.encode, DOC, ce, "1", event_id=bounded)[:60])
out.append("81 chars=" + v(wire.encode, DOC, ce, "1", event_id=bounded + "x")[:60])
for bad in ("", " ", "bad id", "bad/id", "bad\\id", "e" * 81, None, 1, True, ["e"], {}, "x" * 200):
    out.append(f"id={bad!r:14} {v(wire.encode, DOC, ce, '1', event_id=bad)[:64]}")
out.append("non-CE with id: " + str({p: v(wire.encode, DOC, plan(p), "1", event_id="we-occurrence-1")[:56]
                                     for p in ("json_u32", "mqtt_publish_u32", "coap_read_u32")}))
dec = wire.decode(DOC, ce, wire.encode(DOC, ce, "7", event_id=bounded))
out.append("decode 80-char id=" + json.dumps(dec, sort_keys=True)[:160])
out.append("EVENT_ID pattern=" + wire.EVENT_ID.pattern)
obj = json.loads(wire.encode(DOC, ce, "5", event_id="we-1"))
out.append("produced=" + json.dumps(obj, sort_keys=True))
for key in sorted(obj):
    missing = json.dumps({k: x for k, x in obj.items() if k != key}, separators=(",", ":")).encode()
    out.append(f"absent {key:16} {v(wire.decode, DOC, ce, missing)[:70]}")
for extra in ({"role": "driver"}, {"datacontenttype": "text/plain"}, {"id": "other"},
              {"id": "bad id"}, {"id": "y" * 81}, {"specversion": "1.1"}, {"source": "urn:oaif:other"},
              {"type": "other.count"}, {"dataschema": "urn:oaif:sha256:" + "0" * 64}, {"data": "5"}):
    tampered = json.dumps(dict(obj, **extra), separators=(",", ":")).encode()
    out.append(f"extra {sorted(extra)!s:26} {v(wire.decode, DOC, ce, tampered)[:74]}")
out.append("wrapped array=" + v(wire.decode, DOC, ce, b"[" + json.dumps(obj, sort_keys=True).encode() + b"]")[:60])
out.append("duplicate key=" + v(wire.decode, DOC, ce,
    b'{"dataschema":"urn:oaif:sha256:' + ce["contract"]["sha256"].encode() +
    b'","data":1,"datacontenttype":"application/json","id":"i","id":"j","source":"urn:oaif:' +
    DOC["id"].encode() + b'","specversion":"1.0","type":"' + (DOC["id"] + "." + ce["member"]).encode() + b'"}')[:70])
out.append("CE key order reversed decodes=" + str(
    wire.decode(DOC, ce, json.dumps(dict(reversed(list(obj.items()))), separators=(",", ":")).encode())["document"]))

out.append("== 11 value domain on the producer")
pp = plan("protobuf_u32")
for bad in ("-1", "-0", "4294967296", str(wire.MAX_U32 + 1), "9" * 20, "01", "1.5", "1e3", "+1", "",
            " ", " 1", "1 ", "0x1", "1_0", "1.", ".1", "true", "null", True, False, 1, 0, None, [],
            {}, 1.0, b"1", "0" * 30):
    out.append(f"value={bad!r:14} {v(wire.encode, DOC, pp, bad)[:72]}")
out.append("zero=" + v(wire.encode, DOC, pp, "0"))
out.append("max=" + v(wire.encode, DOC, pp, str(wire.MAX_U32)))
for blob in (b"\x08\x80\x80\x80\x80\x10", b"\x08\x01\x08\x01", b"\x10\x01", b"\x08", b"\x08\x80\x00",
             b"\x08" + b"\x80" * 5 + b"\x01", b"\x08\x0f", b""):
    out.append(f"blob={blob.hex():26} {v(wire.decode, DOC, pp, blob)[:74]}")

out.append("== 12 derivation of the primitive bound")
out.append("MAX_U32=" + str(wire.MAX_U32) + " derived=" + str(wire.primitive_maximum(wire.WIRE_TYPE)))
out.append("check_range ok=" + v(check_range, ["0", str(wire.MAX_U32)], wire.WIRE_TYPE, "we"))
out.append("check_range over=" + v(check_range, ["0", str(wire.MAX_U32 + 1)], wire.WIRE_TYPE, "we")[:80])
out.append("widths=" + str([(n, wire.primitive_maximum(n)) for n in ("uint8", "uint16", "uint64")]))
for bad in ("int32", "uint", "UINT32", "uint3", "uint128", "decimal", "bool", "unit", "not-a-type",
            None, 1, ["uint32"], "uint08"):
    out.append(f"prim={bad!r:14} {v(wire.primitive_maximum, bad)[:76]}")
ce_obj = json.loads(wire.encode(DOC, ce, "7", event_id="we-1"))
for data in (wire.MAX_U32 + 1, -1, None, True, "7", 1.5, 7.0):
    tampered = json.dumps(dict(ce_obj, data=data), separators=(",", ":")).encode()
    out.append(f"CE data={data!r:12} {v(wire.decode, DOC, ce, tampered)[:70]}")
print(chr(10).join(out))
