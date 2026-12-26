"""Convert the indexed collection without reinterpreting unsupported declarations."""
from pathlib import Path
import sys

import hashlib
import json
from inventory import read
from migration import analyze
from grammar import FORMAT
from model import decode, require, shape, validate


def definition(t):
    kind = t["form"]
    if kind in ("text", "octets", "list"):
        shape(t, "form limit element" if kind == "list" else "form limit")
        result = dict(kind={"text": "utf8", "octets": "hex", "list": "sequence"}[kind],
                      limit=t["limit"])
        if kind == "list":
            result["element"] = t["element"]
        return result
    if kind == "number":
        shape(t, "form bounds representation" + (" unit" if "unit" in t else ""))
        low, high = t["bounds"]
        return dict(kind="numeric", minimum=low, maximum=high,
                    encoding=t["representation"], unit=t.get("unit"))
    if kind == "enum":
        shape(t, "form symbols")
        return dict(kind="symbol", codes=t["symbols"])
    if kind == "choice":
        shape(t, "form alternatives")
        return dict(kind="variant", variants=t["alternatives"])
    require(kind == "struct", "E_UNMAPPED_TYPE")
    shape(t, "form fields")
    result = dict(kind="record", required={}, optional={})
    for name, field in t["fields"].items():
        shape(field, "presence type")
        require(field["presence"] in ("required", "optional"), "E_PRESENCE")
        result[field["presence"]][name] = field["type"]
    return result


def convert(docs):
    modules = {}
    for doc in docs:
        shape(doc, "format identity revision purpose types interactions")
        analyze(doc, doc["identity"])
        key = doc["identity"] + "@" + doc["revision"]
        require(key not in modules, "E_DUPLICATE_MODULE")
        members = {}
        for name, item in doc["interactions"].items():
            shape(item, "interaction availability purpose value")
            role = {"observation": "read", "notification": "notify"}[item["interaction"]]
            members[name] = dict(role=role, availability=item["availability"],
                                 payload=item["value"], purpose=item["purpose"])
        profile = dict(profile="observations@1", purpose=doc["purpose"],
                       source_sha256=hashlib.sha256(json.dumps(
                           doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                           allow_nan=False).encode("utf-8")).hexdigest(), members=members,
                       definitions={n: definition(t) for n, t in doc["types"].items()})
        modules[key] = dict(imports=[], properties={}, types={}, observations=profile)
    result = dict(format=FORMAT, modules=modules)
    validate(result)
    return result


def collection():
    root = "collection/dialect4/"
    return convert(read(root + e["source"]) for e in read(root + "collection-index.json")["documents"])


if __name__ == "__main__":
    try:
        docs = [decode(Path(path).read_text(encoding="utf-8")) for path in sys.argv[1:]]
        print(validate(convert(docs) if docs else collection()))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit("Migration refused: " + str(exc))
