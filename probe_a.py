import copy, json, sys
sys.path.insert(0, "C:/workspace/wt/p5-wire")
from oaif import wire
from oaif.contract import (PRIMITIVES, ROOT, InvalidContract, canonical, check_range,
                           digest, load, validate)

DOC = load(ROOT / "examples/bindings/observation.yaml")
CAT = load(ROOT / "bindings/catalog.json")
IFACE = json.loads((ROOT / "schemas/interface.schema.json").read_text(encoding="utf-8"))
PLAN_SCHEMA = json.loads((ROOT / "schemas/wire-plan.schema.json").read_text(encoding="utf-8"))
DELIVERY = {"delivery": {"reliability": "best_effort", "ordering": "per_source", "queue_depth": 4,
                         "history": 0, "overflow": "drop_newest", "deduplication": "none"}}
TRUST = {"trust": {"identity": "local", "policy_ref": "urn:oaif:policy:we-review", "integrity": True,
                   "confidentiality": False, "audit": False, "revocation": "not_applicable"}}
KINDS = {"operation": {"kind": "operation", "input": "uint32", "output": "uint32", "execution": "sync",
                       "effect": "read_only", "errors": {}},
         "action": {"kind": "action", "input": "uint32", "output": "uint32", "feedback": "uint32",
                    "effect": "read_only", "errors": {}},
         "stream": {"kind": "stream", "type": "uint32"}}
out = []


def v(call, *a, **k):
    """Verdict of one call: OK + repr of the result, or the refusal text."""
    try:
        r = call(*a, **k)
        return "OK " + (repr(r) if not isinstance(r, (bytes, dict)) else
                        (r.hex() if isinstance(r, bytes) else json.dumps(r, sort_keys=True)[:120]))
    except InvalidContract as e:
        return "REFUSE " + str(e)
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:90]


def member_for(p):
    return "observed" if wire.PROFILES[p][0] == "event" else "count"


def plan(p, doc=None, m=None):
    return wire.plan(DOC if doc is None else doc, member_for(p) if m is None else m, p)


def ctx(p):
    return {"event_id": "we-occurrence-1"} if p == "cloudevents_u32" else {}


out.append("== 1 profile not in registry")
for bad in ("yaml_u32", "json_u64", "JSON_U32", " json_u32", "json_u32 ", "", "json-u32",
            None, 1, 0.5, True, [], ["json_u32"], {}, object(), frozenset(["json_u32"])):
    out.append(f"{bad!r:24} {v(wire.plan, DOC, 'count', bad)}")
out.append("every registry profile plans: " + str(all(plan(p)["profile"] == p for p in wire.PROFILES)))

out.append("== 2 declared-encoding drift")
out.append("declared==registry: " + str(set(wire.DECLARED_ENCODINGS) == set(wire.PROFILES)))
out.append("schema enum == registry: " + str(sorted(PLAN_SCHEMA["properties"]["profile"]["enum"]) == sorted(wire.PROFILES)))
orig = wire.DECLARED_ENCODINGS
wire.DECLARED_ENCODINGS = frozenset(orig - {"cbor_u32"})
out.append("undeclared plan: " + v(wire.plan, DOC, "count", "cbor_u32"))
reg = dict(wire.PROFILES)
wire.PROFILES["org.example.we_drift_u32"] = ("data", "Drift probe only")
out.append("drift declared_encodings: " + v(wire.declared_encodings))
out.append("drift plan: " + v(wire.plan, DOC, "count", "org.example.we_drift_u32"))
wire.PROFILES.pop("org.example.we_drift_u32")
wire.DECLARED_ENCODINGS = orig
out.append("restored: " + str(set(wire.DECLARED_ENCODINGS) == set(wire.PROFILES)))

out.append("== 3 primitive type matrix")
acc = []
for name in sorted(PRIMITIVES):
    d = copy.deepcopy(DOC)
    d["members"]["count"]["type"] = name
    out.append(f"{name:10} validate={v(validate, d)[:30]:32} plan={v(wire.plan, d, 'count', 'json_u32')[:80]}")
    if v(wire.plan, d, "count", "json_u32").startswith("OK"):
        acc.append(name)
out.append("accepted types: " + str(acc))
for kind, extra in (("scalar", {"base": "uint32"}), ("nullable", {"value": "uint32"}),
                    ("record", {"fields": {"v": {"type": "uint32", "required": True}}}),
                    ("array", {"items": "uint32", "length": 2}), ("text", {"max_bytes": 8})):
    d = copy.deepcopy(DOC)
    d["types"] = {"WeReading": dict({"kind": kind}, **extra)}
    d["members"]["count"]["type"] = "WeReading"
    out.append(f"named {kind:9} validate={v(validate, d)[:34]:36} plan={v(wire.plan, d, 'count', 'json_u32')[:70]}")

out.append("== 4 member kind vocabulary")
kindlist = [x["properties"]["kind"]["const"] for x in IFACE["$defs"]["member"]["oneOf"]]
out.append("schema kinds=" + str(kindlist) + " WIRE_KINDS=" + str(wire.WIRE_KINDS))
for kind in sorted(set(KINDS) & set(kindlist) - set(wire.WIRE_KINDS)):
    d = copy.deepcopy(DOC)
    d["members"] = {"we_member": copy.deepcopy(KINDS[kind])}
    if kind == "action":
        d["facets"] = copy.deepcopy(DELIVERY)
    out.append(f"{kind:10} validate={v(validate, d)[:34]:36} plan={v(wire.plan, d, 'we_member', 'json_u32')[:70]}")

out.append("== 5 scope matrix")
out.append("scopes=" + str(sorted({s for s, _ in wire.PROFILES.values()})))
for p in sorted(wire.PROFILES):
    s = wire.PROFILES[p][0]
    out.append(f"{p:20} scope={s:5} own={v(plan, p)[:60]:62} other_count={v(wire.plan, DOC, 'count', p)[:58]:60} other_obs={v(wire.plan, DOC, 'observed', p)[:58]}")

out.append("== 6 writable property / unknown member")
d = copy.deepcopy(DOC)
d["members"]["count"] = {"kind": "property", "type": "uint32", "access": "write", "effect": "logical_write"}
d["facets"] = copy.deepcopy(TRUST)
out.append("write fixture validate=" + v(validate, d)[:40])
for access in ("write", "readwrite"):
    w = copy.deepcopy(d)
    w["members"]["count"]["access"] = access
    out.append(f"access={access} validate={v(validate, w)[:30]:32} plan={v(wire.plan, w, 'count', 'json_u32')[:60]}")
for m in ("nope", "", "count ", "Count", "count2", None, 1, True, ["count"], {}, object()):
    out.append(f"member={m!r:12} {v(wire.plan, DOC, m, 'json_u32')[:60]}")

out.append("== 7 facets / extensions")
f = copy.deepcopy(DOC)
f["facets"] = copy.deepcopy(TRUST)
out.append("facets only validate=" + v(validate, f)[:34] + " plan=" + v(wire.plan, f, "count", "json_u32")[:70])
for prof in ("embedded", "secure"):
    dd = copy.deepcopy(DOC)
    dd["profiles"] = [prof]
    dd["facets"] = {"resource": {"max_payload_bytes": 16, "max_memory_bytes": 4096, "max_concurrency": 1,
                                "allocation": "static"}, **TRUST}
    out.append(f"profiles={prof} validate={v(validate, dd)[:30]:32} plan={v(wire.plan, dd, 'count', 'json_u32')[:70]}")
i = copy.deepcopy(DOC)
i["extensions"] = {"org.example.we_note": {"note": "kept verbatim"}}
out.append("informational validate=" + v(validate, i)[:30] + " plan=" + v(wire.plan, i, "count", "cbor_u32")[:80])
m2 = copy.deepcopy(i)
m2["required_extensions"] = {"org.example.we_note": {"specification": {"uri": "urn:oaif:we:spec", "version": "1.0",
                                                                      "sha256": "0" * 64}, "scope": "all members"}}
out.append("mandatory validate=" + v(validate, m2)[:80])
out.append("mandatory plan=" + v(wire.plan, m2, "count", "json_u32")[:90])

print(chr(10).join(out))
