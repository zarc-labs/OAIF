"""Edition 5 observation profile. Exact values use canonical rational strings."""
from fractions import Fraction
import re


def need(ok, code="E_OBSERVATION"):
    if not ok:
        raise ValueError(code)


def fields(obj, names):
    need(type(obj) is dict and obj.keys() == set(names.split()), "E_PROFILE_FIELDS")


def exact(v, kind):
    need(type(v) is str and len(v) <= 80 and
         re.fullmatch(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?", v), "E_EXACT")
    x = Fraction(v)
    need(str(x) == v, "E_CANONICAL")
    if kind != "rational":
        need(kind in ("uint32", "uint64") and x.denominator == 1 and
             0 <= x < (1 << int(kind[4:])), "E_UNSIGNED")
    return x


def check(profile):
    fields(profile, "profile source_sha256 purpose definitions members")
    need(profile["profile"] == "observations@1")
    need(type(profile["source_sha256"]) is str and
         re.fullmatch("[0-9a-f]{64}", profile["source_sha256"]))
    need(type(profile["purpose"]) is str)
    defs = profile["definitions"]
    members = profile["members"]
    need(type(defs) is dict and defs and type(members) is dict and members)
    done = {"uint32", "uint64", "rational"}
    need(done.isdisjoint(defs))
    active = set()

    def visit(key):
        need(type(key) is str and key and key not in active, "E_TYPE_CYCLE")
        if key in done:
            return
        need(key in defs, "E_UNKNOWN_TYPE")
        active.add(key)
        d = defs[key]
        need(type(d) is dict)
        kind = d.get("kind")
        if kind in ("utf8", "hex", "sequence"):
            fields(d, "kind limit element" if kind == "sequence" else "kind limit")
            need(type(d["limit"]) is int and d["limit"] > 0)
            if kind == "sequence":
                visit(d["element"])
        elif kind == "numeric":
            fields(d, "kind encoding minimum maximum unit")
            need(d["encoding"] in ("uint64", "uint32", "rational"))
            need(d["unit"] is None or type(d["unit"]) is str)
            need(exact(d["minimum"], d["encoding"]) <= exact(d["maximum"], d["encoding"]))
        elif kind == "symbol":
            fields(d, "kind codes")
            codes = d["codes"]
            need(type(codes) is dict and codes and all(type(n) is int for n in codes.values())
                 and len(set(codes.values())) == len(codes))
        elif kind == "variant":
            fields(d, "kind variants")
            need(type(d["variants"]) is dict and d["variants"])
            for child in d["variants"].values():
                visit(child)
        else:
            need(kind == "record")
            fields(d, "kind required optional")
            req, opt = d["required"], d["optional"]
            need(type(req) is type(opt) is dict and req.keys().isdisjoint(opt))
            for child in (req | opt).values():
                visit(child)
        active.remove(key)
        done.add(key)

    for name in defs:
        visit(name)
    for name, member in members.items():
        need(re.fullmatch("[a-z][a-z0-9_]*", name))
        fields(member, "role availability payload purpose")
        need(member["role"] in ("read", "notify") and type(member["purpose"]) is str)
        need(member["availability"] in ("optional", "required"))
        visit(member["payload"])


def accept(profile, member, value):
    """Check one member value after the bundle has passed validation."""
    need(member in profile["members"], "E_MEMBER")

    def walk(key, v):
        if key in ("uint32", "uint64", "rational"):
            exact(v, key)
            return
        d = profile["definitions"][key]
        kind = d["kind"]
        if kind == "numeric":
            x = exact(v, d["encoding"])
            need(Fraction(d["minimum"]) <= x <= Fraction(d["maximum"]), "E_BOUNDS")
        elif kind == "utf8":
            need(type(v) is str and len(v.encode("utf-8")) <= d["limit"], "E_UTF8")
        elif kind == "hex":
            need(type(v) is str and len(v) <= 2*d["limit"] and
                 re.fullmatch("(?:[0-9a-f]{2})*", v), "E_HEX")
        elif kind == "symbol":
            need(type(v) is str and v in d["codes"], "E_SYMBOL")
        elif kind == "sequence":
            need(type(v) is list and len(v) <= d["limit"], "E_SEQUENCE")
            for item in v:
                walk(d["element"], item)
        elif kind == "record":
            mapping = d["required"] | d["optional"]
            need(type(v) is dict and d["required"].keys() <= v.keys() <= mapping.keys(),
                 "E_RECORD")
            for name, item in v.items():
                walk(mapping[name], item)
        elif kind == "variant":
            fields(v, "tag value")
            need(type(v["tag"]) is str and v["tag"] in d["variants"], "E_TAG")
            walk(d["variants"][v["tag"]], v["value"])
        else:
            raise ValueError("E_KIND")
    walk(profile["members"][member]["payload"], value)
    return value
