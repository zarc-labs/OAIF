"""Experimental edition 5 quantity modules. Standard library only."""
import json
import re
from fractions import Fraction
from grammar import DECIMAL, FORMAT, MODULE, NAME, PROFILES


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
    def invalid(token):
        raise ValueError("E_NONFINITE")

    def finite(token):
        import math
        value = float(token)
        require(math.isfinite(value), "E_NONFINITE")
        return value

    try:
        value = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid, parse_float=finite)
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value
    except RecursionError as exc:
        raise ValueError("E_DEPTH") from exc
    except UnicodeError as exc:
        raise ValueError("E_UNICODE") from exc


def shape(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), "E_FIELDS")


def match(pattern, value):
    require(type(value) is str and re.fullmatch(pattern, value), "E_LEXICAL")


def number(value):
    match(DECIMAL, value)
    require(value != "-0", "E_ZERO")
    return Fraction(value)


def names(values):
    require(type(values) is list and values, "E_NAMES")
    for value in values:
        match(NAME, value)
    require(values == sorted(set(values)), "E_ORDER")


def payload(spec, refs, value=None, checking=False, depth=0):
    require(depth <= 12, "E_DEPTH")
    if type(spec) is str:
        require(spec in refs or spec in ("name", "flag", "uint32"), "E_TYPE")
        if not checking:
            return
        if spec == "name":
            match(NAME, value)
        elif spec == "flag":
            require(type(value) is bool, "E_BOOLEAN")
        elif spec == "uint32":
            require(type(value) is int and 0 <= value < 2**32, "E_UINT")
        else:
            low, high, step = refs[spec]
            n = number(value)
            require(low <= n <= high and (n-low) % step == 0, "E_VALUE")
    elif type(spec) is dict and "enum" in spec:
        shape(spec, "enum")
        names(spec["enum"])
        require(not checking or value in spec["enum"], "E_ENUM")
    elif type(spec) is dict and "fields" in spec:
        shape(spec, "fields")
        fields = spec["fields"]
        require(type(fields) is dict and fields, "E_RECORD")
        if checking:
            require(type(value) is dict and value.keys() == fields.keys(), "E_RECORD")
        for name, child in fields.items():
            match(NAME, name)
            payload(child, refs, value[name] if checking else None, checking, depth+1)
    else:
        shape(spec, "item min max")
        lo, hi = spec["min"], spec["max"]
        require(type(lo) is type(hi) is int and 0 <= lo <= hi <= 65536, "E_BOUNDS")
        if checking:
            require(type(value) is list and lo <= len(value) <= hi, "E_SIZE")
            for item in value:
                payload(spec["item"], refs, item, True, depth+1)
        else:
            payload(spec["item"], refs, depth=depth+1)


def check_machine(machine, refs):
    shape(machine, "profiles initial terminal transitions limit")
    profiles = machine["profiles"]
    require(type(profiles) is list and all(type(p) is str for p in profiles)
            and profiles == sorted(set(profiles)) and set(profiles) <= PROFILES
            and {"lifecycle@1", "bounded@1"} <= set(profiles)
            and len(profiles) == 3, "E_PROFILE")
    limit = machine["limit"]
    require(type(limit) is int and 1 <= limit <= 65536, "E_LIMIT")
    initial = machine["initial"]
    match(NAME, initial)
    names(machine["terminal"])
    end = set(machine["terminal"])
    edges = machine["transitions"]
    require(type(edges) is dict and edges and initial not in end, "E_GRAPH")
    states = {initial} | end
    for event, edge in edges.items():
        match(NAME, event)
        shape(edge, "from to role outcome deadline_ms payload")
        for key in ("from", "to"):
            match(NAME, edge[key])
            states.add(edge[key])
        require(edge["from"] not in end, "E_TERMINAL")
        require(edge["role"] in ("provider", "consumer"), "E_ROLE")
        require(edge["outcome"] in ("progress", "success", "failure", "timeout", "cancelled")
                and (edge["outcome"] == "progress") == (edge["to"] not in end), "E_OUTCOME")
        ms = edge["deadline_ms"]
        require(type(ms) is int and 0 < ms < 2**32, "E_DEADLINE")
        payload(edge["payload"], refs)
    forward, reverse = {initial: 0}, dict.fromkeys(end, 0)
    for dist, a, b in ((forward, "from", "to"), (reverse, "to", "from")):
        for i in range(len(states)):
            reached = {e[b] for e in edges.values() if e[a] in dist} - dist.keys()
            if not reached:
                break
            dist.update(dict.fromkeys(reached, i+1))
        require(dist.keys() == states, "E_REACHABILITY")
    for edge in edges.values():
        require(forward[edge["from"]] + 1 + reverse[edge["to"]] <= limit, "E_BUDGET")


def replay(bundle, module, member, trace):
    validate(bundle)
    require(type(module) is str and module in bundle["modules"], "E_MODULE")
    machines = bundle["modules"][module].get("interactions", {})
    require(type(member) is str and member in machines, "E_MEMBER")
    machine = machines[member]
    refs = {key + "/" + name: tuple(number(spec[k]) for k in ("min", "max", "step"))
            for key, mod in bundle["modules"].items() for name, spec in mod["types"].items()}
    require(type(trace) is list and 0 < len(trace) <= machine["limit"], "E_LIMIT")
    state, last = machine["initial"], 0
    for row in trace:
        shape(row, "event role at_ms value")
        name = row["event"]
        require(type(name) is str and name in machine["transitions"], "E_EVENT")
        edge = machine["transitions"][name]
        require(edge["from"] == state and edge["role"] == row["role"], "E_SEQUENCE")
        now = row["at_ms"]
        require(type(now) is int and last <= now < 2**63, "E_CLOCK")
        require((now-last > edge["deadline_ms"]) == (edge["outcome"] == "timeout"), "E_TIME")
        payload(edge["payload"], refs, row["value"], True)
        state, last = edge["to"], now
    require(state in machine["terminal"], "E_INCOMPLETE")
    return edge["outcome"]


def validate(bundle):
    shape(bundle, "format modules")
    require(bundle["format"] == FORMAT, "E_FORMAT")
    modules = bundle["modules"]
    require(type(modules) is dict and modules, "E_MODULES")
    types = {}
    for key, mod in modules.items():
        match(MODULE, key)
        require(type(mod) is dict, "E_MODULE")
        shape(mod, "imports types properties" + "".join(
            " " + k for k in ("interactions", "observations", "streams") if k in mod))
        if "observations" in mod:
            from observations import check
            check(mod["observations"])
        imports = mod["imports"]
        require(type(imports) is list and all(type(i) is str for i in imports)
                and imports == sorted(set(imports)) and set(imports) <= modules.keys(),
                "E_IMPORT")
        for field in ("types", "properties"):
            require(type(mod[field]) is dict, "E_MAP")
            for name in mod[field]:
                match(NAME, name)
        require(mod["types"] or mod["properties"] or mod.get("interactions") or mod.get("observations") or mod.get("streams"), "E_EMPTY")
        for name, spec in mod["types"].items():
            from quantities import kind
            shape(spec, "unit min max step" + (" kind" if type(spec) is dict and "kind" in spec else ""))
            kind(spec)
            low, high, step = (number(spec[f]) for f in ("min", "max", "step"))
            require(step > 0 and high >= low and (high-low) % step == 0, "E_RANGE")
            types[key + "/" + name] = low, high, step
    pending = {key: set(mod["imports"]) for key, mod in modules.items()}
    while pending:
        ready = {k for k, deps in pending.items() if not deps}
        require(ready, "E_CYCLE")
        pending = {k: deps - ready for k, deps in pending.items() if k not in ready}
    for key, mod in modules.items():
        interactions = mod.get("interactions", {})
        require(type(interactions) is dict, "E_INTERACTIONS")
        observed = mod.get("observations", {}).get("members", {})
        require(observed.keys().isdisjoint(interactions) and
                observed.keys().isdisjoint(mod["properties"]), "E_COLLISION")
        streams = mod.get("streams", {})
        require(type(streams) is dict, "E_STREAMS")
        for name, spec in streams.items():
            from streams import check_stream
            match(NAME, name)
            require(name not in observed and name not in interactions and
                    name not in mod["properties"], "E_COLLISION")
            check_stream(spec, {ref for ref in types
                                if ref.split("/")[0] in [key, *mod["imports"]]})
        for name, machine in interactions.items():
            match(NAME, name)
            require(name not in mod["properties"], "E_COLLISION")
            check_machine(machine, {ref for ref in types
                                    if ref.split("/")[0] in [key, *mod["imports"]]})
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
