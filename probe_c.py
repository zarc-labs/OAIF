import copy, json, sys
sys.path.insert(0, "C:/workspace/wt/p5-wire")
from oaif import wire
from oaif.contract import (PRIMITIVES, ROOT, InvalidContract, canonical, check_range,
                           digest, load, validate)

DOC = load(ROOT / "examples/bindings/observation.yaml")
PLAN_SCHEMA = json.loads((ROOT / "schemas/wire-plan.schema.json").read_text(encoding="utf-8"))
DOMAIN = [0, 1, 23, 24, 127, 128, 255, 256, 65535, 65536, 1 << 24, (1 << 31) - 1, 1 << 31,
          wire.MAX_U32 >> 1, (wire.MAX_U32 >> 1) + 1, wire.MAX_U32 - 1, wire.MAX_U32]
out = []
bad = []


def v(call, *a, **k):
    try:
        r = call(*a, **k)
        if isinstance(r, bytes):
            return "OK " + r.hex()
        if isinstance(r, dict):
            return "OK " + json.dumps(r, sort_keys=True)[:130]
        return "OK " + repr(r)
    except InvalidContract as e:
        return "REFUSE " + str(e)[:100]
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:70]


def member_for(p):
    return "observed" if wire.PROFILES[p][0] == "event" else "count"


def plan(p, doc=None, m=None):
    return wire.plan(DOC if doc is None else doc, member_for(p) if m is None else m, p)


def ctx(p):
    return {"event_id": "we-occurrence-1"} if p == "cloudevents_u32" else {}


out.append("== 13 bounds derivation")
declared = PLAN_SCHEMA["$defs"]["slice_bounds"]["properties"]
out.append("scalars match=" + str(all(wire.BOUNDS[k] == declared[k]["const"] for k in
                                    ("payload_min_octets", "payload_max_octets", "event_id_max_length", "member_max_length"))))
out.append("fixed match=" + str(wire.FIXED_WIDTH_OCTETS == {k: x["const"] for k, x in declared["fixed_width_octets"]["properties"].items()}))
out.append("caps match=" + str(wire.MAX_WIDTH_OCTETS == {k: x["const"] for k, x in declared["max_width_octets"]["properties"].items()}))
out.append("member maxLength match=" + str(wire.BOUNDS["member_max_length"] == PLAN_SCHEMA["properties"]["member"]["maxLength"]))
out.append("fixed/cap disjoint=" + str(not (set(wire.FIXED_WIDTH_OCTETS) & set(wire.MAX_WIDTH_OCTETS))))
out.append("widths subset of registry=" + str(set(wire.FIXED_WIDTH_OCTETS) <= set(wire.PROFILES) and set(wire.MAX_WIDTH_OCTETS) <= set(wire.PROFILES)))
for p in wire.FIXED_WIDTH_OCTETS:
    blob = wire.encode(DOC, plan(p), str(wire.MAX_U32))
    out.append(f"fixed {p:20} len={len(blob)} expect={wire.FIXED_WIDTH_OCTETS[p]} short={v(wire.decode, DOC, plan(p), blob[:-1])[:52]:54} long={v(wire.decode, DOC, plan(p), blob + bytes([0]))[:52]}")
schema = copy.deepcopy(PLAN_SCHEMA)
del schema["$defs"]["slice_bounds"]["properties"]["payload_max_octets"]
orig_read = wire.read_local_schema
wire.read_local_schema = lambda name: schema
out.append("missing bound -> " + v(wire.declared_slice_bounds)[:90])
schema2 = copy.deepcopy(PLAN_SCHEMA)
del schema2["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"]["tcp_u32_be"]["const"]
wire.read_local_schema = lambda name: schema2
out.append("missing width const -> " + v(wire.declared_slice_bounds)[:90])
schema3 = copy.deepcopy(PLAN_SCHEMA)
schema3["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"]["nope_u32"] = {"const": 4}
schema3["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["required"].append("nope_u32")
wire.read_local_schema = lambda name: schema3
out.append("unknown profile width -> " + v(wire.declared_slice_bounds)[:90])
schema4 = copy.deepcopy(PLAN_SCHEMA)
schema4["$defs"]["slice_bounds"]["properties"]["max_width_octets"]["properties"]["json_u32"] = {"const": 3}
schema4["$defs"]["slice_bounds"]["properties"]["max_width_octets"]["required"].append("json_u32")
wire.read_local_schema = lambda name: schema4
out.append("json cap -> " + v(wire.declared_slice_bounds)[:90])
schema5 = copy.deepcopy(PLAN_SCHEMA)
schema5["$defs"]["slice_bounds"]["properties"]["payload_min_octets"]["const"] = 3000
wire.read_local_schema = lambda name: schema5
out.append("inverted bounds -> " + v(wire.declared_slice_bounds)[:90])
wire.read_local_schema = orig_read
out.append("restored -> " + v(wire.declared_slice_bounds)[:60])

out.append("== 14 round trips over the domain")
lengths = {}
for p in sorted(wire.PROFILES):
    pp = plan(p)
    rows = []
    for n in DOMAIN:
        blob = wire.encode(DOC, pp, str(n), **ctx(p))
        dec = wire.decode(DOC, pp, blob)
        ok = dec["document"] == {"format": "oaif.value/2.0.0", "member": pp["member"], "value": str(n)}
        again = wire.encode(DOC, pp, dec["document"]["value"], **ctx(p)) == blob
        lengths.setdefault(p, set()).add(len(blob))
        if not (ok and again) or not wire.PAYLOAD_MIN_OCTETS <= len(blob) <= wire.PAYLOAD_MAX_OCTETS:
            bad.append(f"roundtrip {p} {n} {ok} {again} {len(blob)}")
        if p in wire.FIXED_WIDTH_OCTETS and len(blob) != wire.FIXED_WIDTH_OCTETS[p]:
            bad.append(f"fixed {p} {n} {len(blob)}")
        if p in wire.MAX_WIDTH_OCTETS and len(blob) > wire.MAX_WIDTH_OCTETS[p]:
            bad.append(f"cap {p} {n} {len(blob)}")
    rows.append(f"{p:20} widths={sorted(lengths[p])} cap={wire.MAX_WIDTH_OCTETS.get(p)} fixed={wire.FIXED_WIDTH_OCTETS.get(p)}")
    out.extend(rows)

out.append("== 16 endianness")
n = 0x12345678
le, be, udp = (plan(p) for p in ("can_payload_u32_le", "tcp_u32_be", "udp_u32_be"))
little, big = wire.encode(DOC, le, str(n)), wire.encode(DOC, be, str(n))
out.append(f"le={little.hex()} be={big.hex()} udp={wire.encode(DOC, udp, str(n)).hex()} reversed-match={little == bytes(reversed(big))}")
out.append("decode(le,be)=" + json.dumps(wire.decode(DOC, le, big), sort_keys=True) + " int_le=" + str(int.from_bytes(big, "little")))
out.append("decode(be,le)=" + json.dumps(wire.decode(DOC, be, little), sort_keys=True) + " int_be=" + str(int.from_bytes(little, "big")))
for blob in (b"", b"\x00" * 3, b"\x00" * 5, b"\x00" * 6):
    out.append(f"width {len(blob)}: le={v(wire.decode, DOC, le, blob)[:44]:46} be={v(wire.decode, DOC, be, blob)[:44]}")

out.append("== 17 canonical / order")
ce = plan("cloudevents_u32")
produced = wire.encode(DOC, ce, "305419896", event_id="we-occurrence-1")
obj = json.loads(produced)
out.append("canonical match=" + str(produced == canonical(obj)) + " stable=" + str(produced == wire.encode(DOC, ce, "305419896", event_id="we-occurrence-1")))
shuffled = json.dumps({k: obj[k] for k in sorted(obj, key=lambda x: x[::-1])}, separators=(",", ":")).encode()
out.append("shuffled keys order=" + str(sorted(obj, key=lambda x: x[::-1])) + " decode=" + json.dumps(wire.decode(DOC, ce, shuffled), sort_keys=True)[:120])
out.append("spaced json decode=" + v(wire.decode, DOC, ce, json.dumps(obj, indent=1).encode())[:110])

out.append("== 18 optional context and member options")
plain = wire.decode(DOC, plan("json_u32"), b"42")
out.append("json decode keys=" + json.dumps(plain, sort_keys=True))
out.append("decode sets=" + str({p: sorted(wire.decode(DOC, plan(p), wire.encode(DOC, plan(p), "4294967295", **ctx(p)))) for p in sorted(wire.PROFILES)}))
d = copy.deepcopy(DOC)
d["members"]["count"]["availability"] = "optional"
out.append("availability validate=" + v(validate, d)[:34] + " plan=" + v(wire.plan, d, "count", "json_u32")[:34])
p2 = wire.plan(d, "count", "json_u32")
out.append("optional roundtrip=" + v(wire.decode, d, p2, wire.encode(d, p2, "42"))[:90])
out.append("absent member=" + v(wire.plan, d, "we_absent", "json_u32")[:40])
r = copy.deepcopy(d)
r["members"]["count"]["range"] = ["10", "50"]
out.append("range validate=" + v(validate, r)[:34])
rp = wire.plan(r, "count", "json_u32")
out.append("range plan same=" + str(rp == wire.plan(d, "count", "json_u32")))
for blob in (b"9", b"10", b"50", b"51", str(wire.MAX_U32).encode(), b"0", b"010"):
    out.append(f"range blob={blob!r:14} {v(wire.decode, r, rp, blob)[:74]}")
out.append("openapi range=" + v(wire.openapi, r, wire.plan(r, "count", "http_openapi_u32"))[:170])
out.append("openapi on json plan=" + v(wire.openapi, r, rp)[:60])
bad_member = copy.deepcopy(DOC)
del bad_member["members"]["observed"]
out.append("no event member for CE=" + v(wire.plan, bad_member, "count", "cloudevents_u32")[:52])
print(chr(10).join(out))
print("PROBLEMS:")
print(chr(10).join(sorted(set(bad))[:40]) or "none")
