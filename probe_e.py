import copy, json, sys
sys.path.insert(0, "C:/workspace/wt/p5-wire")
from oaif import wire
from oaif.contract import ROOT, InvalidContract, load, validate

DOC = load(ROOT / "examples/bindings/observation.yaml")
CAT = load(ROOT / "bindings/catalog.json")
PLAN_SCHEMA = json.loads((ROOT / "schemas/wire-plan.schema.json").read_text(encoding="utf-8"))
CATALOG_FIELDS = {"id", "name", "layer", "regions", "reference", "state", "profile",
                  "profile_version", "scope", "qualification", "exercise_kind"}
out = []


def v(call, *a, **k):
    try:
        r = call(*a, **k)
        if isinstance(r, bytes):
            return "OK " + r.hex()
        if isinstance(r, dict):
            return "OK " + json.dumps(r, sort_keys=True)[:200]
        return "OK " + repr(r)
    except InvalidContract as e:
        return "REFUSE " + str(e)[:110]
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:70]


def member_for(p):
    return "observed" if wire.PROFILES[p][0] == "event" else "count"


def plan(p, doc=None, m=None):
    return wire.plan(DOC if doc is None else doc, member_for(p) if m is None else m, p)


def ctx(p):
    return {"event_id": "we-occurrence-1"} if p == "cloudevents_u32" else {}


MUTATES = {
    "pop payload_max": lambda s: s["$defs"]["slice_bounds"]["properties"].pop("payload_max_octets"),
    "pop member_max": lambda s: s["$defs"]["slice_bounds"]["properties"].pop("member_max_length"),
    "pop fixed map": lambda s: s["$defs"]["slice_bounds"]["properties"].pop("fixed_width_octets"),
    "pop max map": lambda s: s["$defs"]["slice_bounds"]["properties"].pop("max_width_octets"),
    "drop tcp width": lambda s: s["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"].pop("tcp_u32_be"),
    "drop cbor cap": lambda s: s["$defs"]["slice_bounds"]["properties"]["max_width_octets"]["properties"].pop("cbor_u32"),
    "min 3000": lambda s: s["$defs"]["slice_bounds"]["properties"]["payload_min_octets"].update(const=3000),
    "tcp width 0": lambda s: s["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"]["tcp_u32_be"].update(const=0),
    "unknown fixed": lambda s: s["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"].update(weNope={"const": 4}),
    "cap a fixed profile": lambda s: s["$defs"]["slice_bounds"]["properties"]["max_width_octets"]["properties"].update(tcp_u32_be={"const": 8}),
}
out.append("== bounds derivation refusals")
for label, mutate in MUTATES.items():
    schema = copy.deepcopy(PLAN_SCHEMA)
    mutate(schema)
    wire.read_local_schema = lambda name: schema
    out.append(f"{label:20} {v(wire.declared_slice_bounds)[:100]}")
wire.read_local_schema = __import__("oaif.contract", fromlist=["read_local_schema"]).read_local_schema
out.append("restored -> " + v(wire.declared_slice_bounds)[:70])

out.append("== patched widths enforced both ways")
wire.MAX_WIDTH_OCTETS = dict(wire.MAX_WIDTH_OCTETS, json_u32=3)
wire.FIXED_WIDTH_OCTETS = dict(wire.FIXED_WIDTH_OCTETS, xml_u32=7)
out.append("json 999=" + v(wire.encode, DOC, plan("json_u32"), "999")[:40])
out.append("json max encode=" + v(wire.encode, DOC, plan("json_u32"), str(wire.MAX_U32))[:90])
out.append("json max decode=" + v(wire.decode, DOC, plan("json_u32"), str(wire.MAX_U32).encode())[:90])
out.append("xml encode=" + v(wire.encode, DOC, plan("xml_u32"), "0")[:90])
wire.MAX_WIDTH_OCTETS = {k: x["const"] for k, x in PLAN_SCHEMA["$defs"]["slice_bounds"]["properties"]["max_width_octets"]["properties"].items()}
wire.FIXED_WIDTH_OCTETS = {k: x["const"] for k, x in PLAN_SCHEMA["$defs"]["slice_bounds"]["properties"]["fixed_width_octets"]["properties"].items()}

out.append("== payload refusal forms (json + cbor + cloudevents + modbus)")
for profile in ("json_u32", "cbor_u32", "cloudevents_u32", "modbus_read_u32", "mqtt_publish_u32"):
    pp = plan(profile)
    blob = wire.encode(DOC, pp, str(wire.MAX_U32), **ctx(profile))
    oversized = blob + b"0" * (wire.PAYLOAD_MAX_OCTETS + 1 - len(blob))
    for bad in (b"", oversized, blob + b"0000", "1", 1, None, [49], bytearray(blob)):
        out.append(f"{profile:18} {type(bad).__name__:10} {v(wire.decode, DOC, pp, bad)[:66]}")

out.append("== range / optional / openapi")
d = copy.deepcopy(DOC)
d["members"]["count"]["availability"] = "optional"
p = wire.plan(d, "count", "json_u32")
r = copy.deepcopy(d)
r["members"]["count"]["range"] = ["10", "50"]
validate(r)
rp = wire.plan(r, "count", "json_u32")
for blob in (b"0", b"9", b"10", b"50", b"51", str(wire.MAX_U32).encode(), b"010"):
    out.append(f"range {blob!r:16} {v(wire.decode, r, rp, blob)[:70]}")
hp = wire.plan(r, "count", "http_openapi_u32")
api = wire.openapi(r, hp)
out.append("openapi=" + json.dumps(api, sort_keys=True))
out.append("openapi on json plan=" + v(wire.openapi, r, rp)[:60])
stripped = copy.deepcopy(DOC)
del stripped["members"]["observed"]
out.append("stripped validate=" + v(validate, stripped)[:34] + " CE plan=" + v(wire.plan, stripped, "count", "cloudevents_u32")[:52])
out.append("mqtt CE member plan on stripped=" + v(wire.plan, stripped, "count", "mqtt_publish_u32")[:52])

out.append("== catalog record facts")
rows = CAT["entries"]
wire_rows = [e for e in rows if e["exercise_kind"] == "WIRE"]
remaining = [e for e in rows if e["state"] != "EXECUTABLE_SLICE"]
placeholder = {e["scope"] for e in remaining}
out.append("placeholder scopes=" + json.dumps(sorted(placeholder)))
out.append("planned scope set == placeholder=" + str({e["scope"] for e in rows if e["state"] == "PLANNED_NOT_TESTED"} == placeholder))
out.append("wire rows use placeholder=" + str([e["id"] for e in wire_rows if e["scope"] in placeholder]))
out.append("wire ids unique=" + str(len({e["id"] for e in wire_rows}) == len(wire_rows)))
out.append("row fields == CATALOG_FIELDS=" + str(all(sorted(e) == sorted(CATALOG_FIELDS) for e in wire_rows)))
tokens = ("approval", "approved", "qualified", "certified", "passed", "signature", "authority")
out.append("tokens in wire rows=" + str(sorted({t for e in wire_rows for t in tokens if t in json.dumps(e).lower()})))
out.append("tokens in qualification=" + str(sorted({t for e in wire_rows for t in tokens if t in e["qualification"].lower()})))
out.append("token check on all rows=" + str(sorted({(e["id"], t) for e in rows for t in tokens if t in json.dumps(e).lower()}))[:300])
out.append("certification sentence=" + str("No row implies production certification." in CAT["scope"]))
out.append("empty qualification=" + str([e["id"] for e in wire_rows if not e["qualification"].strip()]))
out.append("empty scope=" + str([e["id"] for e in wire_rows if not e["scope"].strip()]))
print(chr(10).join(out))
