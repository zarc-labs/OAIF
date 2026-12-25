"""Explicit projection of the supported 3.0 declaration subset into independent 4.0.

Unsupported interactions/facets are refused rather than silently removed.
"""
from model import Contract, FORMAT, ModelError, require, keys


def project(doc):
    keys(doc, ("format","id","version","description","types","members"))
    require(doc["format"] == "oaif/3.0.0", "not legacy declaration")
    result = {"format":FORMAT, "identity":doc["id"], "revision":doc["version"],
              "purpose":doc["description"], "types":{}, "interactions":{}}
    for t, src in doc["types"].items():
        kind = src["kind"]
        if kind in ("text","bytes"):
            keys(src, ("kind","max_bytes"))
            dst = {"form":"text" if kind == "text" else "octets","limit":src["max_bytes"]}
        elif kind == "enum":
            keys(src, ("kind","values"))
            dst = {"form":"enum","symbols":src["values"]}
        elif kind == "scalar":
            keys(src, ("kind","base","range"), ("unit",))
            dst = {"form":"number","representation":src["base"],"bounds":src["range"]}
            if "unit" in src:
                dst["unit"] = src["unit"]
        elif kind == "sequence":
            keys(src, ("kind","items","max_items"))
            dst = {"form":"list","element":src["items"],"limit":src["max_items"]}
        elif kind == "record":
            keys(src, ("kind","fields"))
            fields = {}
            for k, v in src["fields"].items():
                keys(v, ("type","required"))
                require(type(v["required"]) is bool, "invalid legacy presence")
                fields[k] = {"type":v["type"], "presence":"required" if v["required"] else "optional"}
            dst = {"form":"struct","fields":fields}
        elif kind == "union":
            keys(src, ("kind","variants"))
            dst = {"form":"choice","alternatives":src["variants"]}
        else:
            raise ModelError("unsupported legacy type")
        result["types"][t] = dst
    for name, src in doc["members"].items():
        kind = src["kind"]
        base = {"purpose":src.get("description", name), "availability":src.get("availability","required")}
        if kind == "property":
            keys(src, ("kind","type","access"), ("description","availability"))
            require(src["access"] == "read", "writable properties not projected")
            dst = {"interaction":"observation","value":src["type"], **base}
        elif kind == "event":
            keys(src, ("kind","type"), ("description","availability"))
            dst = {"interaction":"notification","value":src["type"], **base}
        elif kind == "operation":
            keys(src, ("kind","input","output","execution","effect","errors"), ("description","availability"))
            require(src["execution"] == "sync" and src["effect"] == "read_only", "not an offline calculation")
            dst = {"interaction":"calculation","request":src["input"],"result":src["output"],"errors":src["errors"], **base}
        else:
            raise ModelError("unsupported legacy interaction")
        result["interactions"][name] = dst
    return Contract(result)
