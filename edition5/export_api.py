"""Generate one-way API descriptions from validated OAIF declarations."""
import json
from pathlib import Path
import sys

from model import decode, validate


def schema(bundle, spec):
    if spec == "name":
        return {"type": "string", "pattern": r"^[a-z][a-z0-9_]{0,62}(?![\s\S])"}
    if spec == "flag":
        return {"type": "boolean"}
    if spec == "uint32":
        return {"type": "integer", "minimum": 0, "maximum": 4294967295}
    if isinstance(spec, str):
        module, name = spec.split("/")
        return {"type": "string", "x-oaif-type": spec,
                "x-oaif-quantity": bundle["modules"][module]["types"][name],
                "pattern": r"^(?!-0(?![\s\S]))-?(0|[1-9][0-9]{0,63})(\.[0-9]{0,63}[1-9])?(?![\s\S])"}
    if "enum" in spec:
        return {"type": "string", "enum": spec["enum"]}
    if "fields" in spec:
        return {"type": "object", "additionalProperties": False,
                "required": sorted(spec["fields"]),
                "properties": {k: schema(bundle, v) for k, v in spec["fields"].items()}}
    return {"type": "array", "minItems": spec["min"], "maxItems": spec["max"],
            "items": schema(bundle, spec["item"])}


def project(bundle):
    validate(bundle)
    paths, channels, operations, report = {}, {}, {}, []
    info = {"title": "OAIF experimental exchange", "version": bundle["format"].split("/")[1]}
    for key, module in sorted(bundle["modules"].items()):
        for name in module.get("streams", {}):
            report.append(dict(target="ASYNCAPI", member=key + "/" + name,
                               payload="NOT_REPRESENTABLE", reason="No stream recovery mapping."))
        for name in module.get("observations", {}).get("members", {}):
            report.append(dict(target="HTTP-OPENAPI/ASYNCAPI", member=key + "/" + name,
                               payload="NOT_REPRESENTABLE",
                               reason="Observation profile needs separate payload mapping."))
        for name, prop in module["properties"].items():
            ref = key + "/" + name
            body = {"application/json": {"schema": schema(bundle, prop["type"])}}
            paths["/" + ref] = {"get": {"responses": {"200": {
                "description": "Property value", "content": body}}}}
            report.append(dict(target="HTTP-OPENAPI", member=ref, read="RESTRICTED",
                               write="NOT_REPRESENTABLE" if prop["access"] == "read-write" else None,
                               reason="Read projection only. OAIF enforces quantity bounds and step."))
        for name, machine in module.get("interactions", {}).items():
            for event, edge in machine["transitions"].items():
                ref = key + "/" + name + "/" + event
                channel = "c" + ref.encode().hex()
                channels[channel] = {"address": ref, "messages": {event: {
                    "payload": schema(bundle, edge["payload"]),
                    "contentType": "application/json"}}}
                operations[channel] = {
                    "action": "send" if edge["role"] == "provider" else "receive",
                    "channel": {"$ref": "#/channels/" + channel}}
                report.append(dict(target="ASYNCAPI", member=ref, payload="RESTRICTED",
                                   lifecycle="NOT_REPRESENTABLE",
                                   reason="Provider view. Verify state, timing and quantities in OAIF."))
    return {"openapi": {"openapi": "3.1.1", "info": info, "paths": paths},
            "asyncapi": {"asyncapi": "3.0.0", "info": info, "channels": channels,
                         "operations": operations},
            "mapping": {"direction": "export", "reverse": "NOT_ASSESSED",
                        "qualified": False, "obligations": report}}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: export_api.py CONTRACT OUTPUT_DIRECTORY")
    docs = project(decode(Path(sys.argv[1]).read_text(encoding="utf-8")))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, doc in docs.items():
        (out / (name + ".json")).write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
