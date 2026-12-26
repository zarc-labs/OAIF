"""Experimental edition 5 quantity modules. Standard library only."""
import json
import re
from fractions import Fraction


def require(condition, code):
    if not condition:
        raise ValueError(code)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "E_DUPLICATE")
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def shape(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), "E_FIELDS")


def match(pattern, value):
    require(type(value) is str and re.fullmatch(pattern, value), "E_LEXICAL")


def number(value):
    match(r"-?(?:0|[1-9][0-9]{0,63})(?:\.[0-9]{0,63}[1-9])?", value)
    require(value != "-0", "E_ZERO")
    return Fraction(value)


NAME = r"[a-z][a-z0-9_]{0,62}"
MODULE = NAME + r"(?:\." + NAME + r")+@(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"


def validate(bundle):
    shape(bundle, "format modules")
    require(bundle["format"] == "oaif/5.0.0-experimental", "E_FORMAT")
    modules = bundle["modules"]
    require(type(modules) is dict and modules, "E_MODULES")
    types = {}
    for key, mod in modules.items():
        match(MODULE, key)
        shape(mod, "imports types properties")
        imports = mod["imports"]
        require(type(imports) is list and all(type(i) is str for i in imports)
                and imports == sorted(set(imports)) and set(imports) <= modules.keys(),
                "E_IMPORT")
        for field in ("types", "properties"):
            require(type(mod[field]) is dict, "E_MAP")
            for name in mod[field]:
                match(NAME, name)
        require(mod["types"] or mod["properties"], "E_EMPTY")
        for name, spec in mod["types"].items():
            shape(spec, "unit min max step")
            match(r"K|Cel|m/s|Pa|V|A|1", spec["unit"])
            low, high, step = (number(spec[f]) for f in ("min", "max", "step"))
            require(step > 0 and high >= low and (high-low) % step == 0, "E_RANGE")
            types[key + "/" + name] = low, high, step
    pending = {key: set(mod["imports"]) for key, mod in modules.items()}
    while pending:
        ready = {k for k, deps in pending.items() if not deps}
        require(ready, "E_CYCLE")
        pending = {k: deps - ready for k, deps in pending.items() if k not in ready}
    for key, mod in modules.items():
        for prop in mod["properties"].values():
            shape(prop, "type access default")
            ref = prop["type"]
            require(type(ref) is str and ref in types and
                    ref.split("/")[0] in [key, *mod["imports"]], "E_REFERENCE")
            require(prop["access"] in ("read", "read-write"), "E_ACCESS")
            low, high, step = types[ref]
            value = number(prop["default"])
            require(low <= value <= high and (value-low) % step == 0, "E_VALUE")
    return json.dumps(bundle, sort_keys=True, separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    import sys
    try:
        print(validate(decode(sys.stdin.read())))
    except ValueError as exc:
        sys.exit(str(exc))
