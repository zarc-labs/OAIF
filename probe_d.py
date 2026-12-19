import copy, json, sys
sys.path.insert(0, "C:/workspace/wt/p5-wire")
from oaif import wire
from oaif.contract import ROOT, InvalidContract, load, validate

DOC = load(ROOT / "examples/bindings/observation.yaml")
CAT = load(ROOT / "bindings/catalog.json")
out = []


def v(call, *a, **k):
    try:
        r = call(*a, **k)
        if isinstance(r, bytes):
            return "OK " + r.hex() + f" len={len(r)}"
        if isinstance(r, dict):
            return "OK " + json.dumps(r, sort_keys=True)[:120]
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


out.append("== 19 payload bounds in both directions")
for p in sorted(wire.PROFILES):
    pp = plan(p)
    blob = wire.encode(DOC, pp, str(wire.MAX_U32), **ctx(p))
    oversized = blob + b"0" * (wire.PAYLOAD_MAX_OCTETS + 1 - len(blob))
    out.append(f"{p:20} len={len(blob):4} empty={v(wire.decode, DOC, pp, b'')[:44]:46} "
               f"over={v(wire.decode, DOC, pp, oversized)[:44]:46} tail4={v(wire.decode, DOC, pp, blob + b'0000')[:52]}")
    for nb in ("1", 1, None, [49], bytearray(b"1"), memoryview(b"1234")):
        r = v(wire.decode, DOC, pp, nb)
        if not r.startswith("REFUSE wire: payload must contain"):
            out.append(f"   non-bytes {type(nb).__name__}: {r[:80]}")

out.append("== 19b mqtt widest conformant member")
long_member = "m" * wire.BOUNDS["member_max_length"]
d = copy.deepcopy(DOC)
d["members"] = {long_member: {"kind": "event", "type": "uint32"}}
out.append("validate=" + v(validate, d)[:36])
mp = wire.plan(d, long_member, "mqtt_publish_u32")
widest = wire.encode(d, mp, str(wire.MAX_U32))
formula = 4 + len("oaif/synthetic/") + len(long_member) + len(str(wire.MAX_U32))
out.append(f"widest len={len(widest)} formula={formula} cap={wire.MAX_WIDTH_OCTETS['mqtt_publish_u32']} headroom={wire.MAX_WIDTH_OCTETS['mqtt_publish_u32'] - len(widest)}")
out.append("decode widest=" + v(wire.decode, d, mp, widest)[:100])
out.append("decode widest+1=" + v(wire.decode, d, mp, widest + b"0")[:70])
out.append("cap-boundary blob (129) =" + v(wire.decode, d, mp, widest + b"0" * (129 - len(widest)))[:70])
out.append("event id on mqtt=" + v(wire.encode, d, mp, "1", event_id="we-1")[:60])

out.append("== 19c declared cap is enforced, not decorative")
caps = dict(wire.MAX_WIDTH_OCTETS)
out.append("baseline json 10 digits=" + v(wire.encode, DOC, plan("json_u32"), str(wire.MAX_U32))[:40])
wire.MAX_WIDTH_OCTETS = dict(caps, json_u32=3)
out.append("cap 3 encode max=" + v(wire.encode, DOC, plan("json_u32"), str(wire.MAX_U32))[:80])
out.append("cap 3 encode 999=" + v(wire.encode, DOC, plan("json_u32"), "999")[:40])
out.append("cap 3 decode 10-digit=" + v(wire.decode, DOC, plan("json_u32"), b"4294967295")[:80])
out.append("cap 3 decode 3-digit=" + v(wire.decode, DOC, plan("json_u32"), b"999")[:40])
wire.MAX_WIDTH_OCTETS = caps
fixed = dict(wire.FIXED_WIDTH_OCTETS)
wire.FIXED_WIDTH_OCTETS = dict(fixed, xml_u32=7)
out.append("fixed xml 7 encode=" + v(wire.encode, DOC, plan("xml_u32"), "0")[:80])
wire.FIXED_WIDTH_OCTETS = fixed

out.append("== 20 catalog vocabulary")
rows = CAT["entries"]
wire_rows = [e for e in rows if e["exercise_kind"] == "WIRE"]
other = {k: [e for e in rows if e["exercise_kind"] == k] for k in ("MODEL", "NATIVE")}
out.append("counts wire/model/native/other=" + str([len(wire_rows)] + [len(x) for x in other.values()] + [len(rows) - len(wire_rows) - sum(len(x) for x in other.values())]))
out.append("wire profiles == registry=" + str({e["profile"] for e in wire_rows} == set(wire.PROFILES)))
for k, rr in other.items():
    out.append(f"overlap WIRE/{k}=" + str(sorted({e["profile"] for e in wire_rows} & {e["profile"] for e in rr})))
out.append("wire states=" + str(sorted({e["state"] for e in wire_rows})) + " versions=" + str(sorted({e["profile_version"] for e in wire_rows})))
out.append("remaining rows profile none=" + str(all(e["profile"] is None for e in rows if e["state"] != "EXECUTABLE_SLICE")))
out.append("remaining rows kind none=" + str(all(e["exercise_kind"] is None for e in rows if e["state"] != "EXECUTABLE_SLICE")))
out.append("remaining states=" + str(sorted({e["state"] for e in rows if e["state"] != "EXECUTABLE_SLICE"})))
keys = sorted({k for e in rows for k in e})
out.append("row keys=" + str(keys))
out.append("authority tokens in keys=" + str([k for k in keys for t in ("approval", "sign", "certif", "authoriz", "sha") if t in k.lower()]))
out.append("authority tokens in wire rows=" + str([t for e in wire_rows for t in ("approval", "qualified", "certified", "passed") if t in json.dumps(e).lower()]))
out.append("catalog scope sentence has no-claim=" + str("No row implies production certification." in CAT["scope"]))
out.append("non-wire states set=" + str(sorted({e["state"] for e in rows if e["exercise_kind"] != "WIRE"})))
out.append("wire id set sample=" + str(sorted(e["id"] for e in wire_rows)))
print(chr(10).join(out))
