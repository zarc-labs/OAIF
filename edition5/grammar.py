"""Source for the experimental structural grammar and its JSON Schema projection."""
from quantities import UNITS

FORMAT = "oaif/5.0.0-experimental"
NAME = r"[a-z][a-z0-9_]{0,62}"
MODULE = NAME + r"(?:\." + NAME + r")+@(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
DECIMAL = r"-?(?:0|[1-9][0-9]{0,63})(?:\.[0-9]{0,63}[1-9])?"
PROFILES = {"lifecycle@1", "bounded@1", "monotonic@1", "virtual@1"}


def closed(fields, optional=()):
    return dict(type="object", required=sorted(set(fields)-set(optional)),
                properties=fields, additionalProperties=False)


def pattern(regex):
    return dict(type="string", pattern="^(?:" + regex + r")(?![\s\S])")


def mapping(spec, key=None, minimum=0):
    rule = dict(type="object", additionalProperties=spec, minProperties=minimum)
    if key:
        rule["propertyNames"] = pattern(key)
    return rule


def grammar():
    text = {"type": "string"}
    positive = dict(type="integer", minimum=1)
    bound = dict(positive, maximum=65536)
    leaf = {"$ref": "#/$defs/payload"}
    label = pattern(NAME)
    labels = dict(type="array", minItems=1, uniqueItems=True, items=label)
    ref = pattern(MODULE + "/" + NAME)
    decimal = pattern(r"(?!-0(?![\s\S]))" + DECIMAL)
    payload = {"oneOf": [
        {"enum": ["name", "flag", "uint32"]}, ref,
        closed({"enum": labels}), closed({"fields": mapping(leaf, NAME, 1)}),
        closed({"item": leaf, "min": dict(bound, minimum=0), "max": dict(bound, minimum=0)})]}
    edge = closed({"from": label, "to": label, "role": {"enum": ["provider", "consumer"]},
                   "outcome": {"enum": ["success", "failure", "progress", "timeout", "cancelled"]},
                   "deadline_ms": dict(positive, maximum=2**32-1), "payload": leaf})
    machine = closed(dict(initial=label, terminal=labels, limit=bound,
                          profiles={"enum": [sorted(PROFILES - {clock})
                                             for clock in ("virtual@1", "monotonic@1")]},
                          transitions=mapping(edge, NAME, 1)))
    stream = closed(dict(profiles={"enum": [sorted(["bounded@1", "stream@1", clock])
                                           for clock in ("virtual@1", "monotonic@1")]},
                         capacity=bound, instances=bound, limit=dict(bound, minimum=4),
                         deadline_ms=bound, recovery={"enum": ["retain", "discard"]}, payload=leaf))
    definition = {"oneOf": [
        closed(dict(kind={"enum": ["utf8", "hex"]}, limit=positive)),
        closed(dict(kind={"const": "sequence"}, limit=positive, element=text)),
        closed(dict(kind={"const": "numeric"}, minimum=text, maximum=text,
                    encoding={"enum": ["uint32", "uint64", "rational"]},
                    unit={"type": ["string", "null"]})),
        closed(dict(kind={"const": "record"}, required=mapping(text), optional=mapping(text))),
        closed(dict(kind={"const": "variant"}, variants=mapping(text, minimum=1))),
        closed(dict(kind={"const": "symbol"}, codes=mapping({"type": "integer"}, minimum=1)))]}
    member = closed(dict(role={"enum": ["read", "notify"]}, payload=text, purpose=text,
                         availability={"enum": ["optional", "required"]}))
    obs = closed(dict(profile={"const": "observations@1"}, purpose=text,
                      source_sha256=pattern("[0-9a-f]{64}"),
                      definitions=mapping({"$ref": "#/$defs/definition"}, minimum=1),
                      members=mapping(member, "[a-z][a-z0-9_]*", 1)))
    quantity = closed(dict(unit={"enum": sorted(UNITS)}, min=decimal, max=decimal, step=decimal,
                           kind={"enum": sorted({v[0] for v in UNITS.values()} | {"temperature_interval"})}),
                      ["kind"])
    prop = closed(dict(type=ref, access={"enum": ["read", "read-write"]}, default=decimal))
    module = closed(dict(imports=dict(type="array", items=pattern(MODULE), uniqueItems=True),
                         types=mapping(quantity, NAME), properties=mapping(prop, NAME),
                         streams=mapping(stream, NAME), interactions=mapping(machine, NAME),
                         observations=obs), ["streams", "interactions", "observations"])
    root = closed(dict(format={"const": FORMAT}, modules=mapping(module, MODULE, 1)))
    root["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    root["$id"] = "urn:oaif:experimental:5.0.0:bundle"
    root["$defs"] = dict(payload=payload, definition=definition)
    return root
