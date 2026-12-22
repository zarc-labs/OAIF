"""Standalone OAIF 4.0 authoring dialect for offline declarations and values.

No legacy parser, runtime discovery, hardware or transport dependency.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

FORMAT = "oaif/4.0.0"
PRIMITIVES = {"uint32", "uint64", "int32", "int64", "bool", "rational"}

ACTION_STATES = ("idle", "running", "succeeded", "failed", "cancelled")
ACTION_TRANSITIONS = {
    "idle": {"start": "running"},
    "running": {"complete": "succeeded", "fail": "failed", "cancel": "cancelled"},
    "succeeded": {"reset": "idle"},
    "failed": {"reset": "idle"},
    "cancelled": {"reset": "idle"},
}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}\Z")
IDENT = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+\Z")
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
NUMBER = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")


class ModelError(ValueError):
    pass


def require(condition, detail):
    if not condition:
        raise ModelError(detail)


def name(value):
    return isinstance(value, str) and bool(NAME.fullmatch(value))


def keys(obj, mandatory, optional=()):
    require(isinstance(obj, dict), "expected mapping")
    require(set(mandatory) <= set(obj) <= set(mandatory) | set(optional), "unknown or missing key")


def number(value, primitive="rational"):
    require(isinstance(value, str) and len(value) <= 80 and bool(NUMBER.fullmatch(value)), "expected exact canonical numeric string")
    result = Fraction(value)
    require(str(result) == value, "noncanonical number")
    if primitive in {"uint32", "uint64"}:
        require(result.denominator == 1 and 0 <= result < 2 ** int(primitive[4:]), "unsigned integer bound")
    if primitive in {"int32", "int64"}:
        width = int(primitive[3:])
        require(result.denominator == 1 and -(2**(width-1)) <= result < 2**(width-1), "signed integer bound")
    return result


def read_json(path: Path):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate JSON member")
            result[k] = v
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Contract:
    """Immutable-by-copy 4.0 contract and independent semantic checker."""

    def __init__(self, declaration):
        self._d = json.loads(canonical(declaration))
        keys(self._d, ("format", "identity", "revision", "purpose", "types", "interactions"))
        require(self._d["format"] == FORMAT, "wrong dialect")
        require(isinstance(self._d["identity"], str) and bool(IDENT.fullmatch(self._d["identity"])), "invalid identity")
        require(isinstance(self._d["revision"], str) and bool(VERSION.fullmatch(self._d["revision"])), "invalid revision")
        require(isinstance(self._d["purpose"], str) and self._d["purpose"].strip(), "missing purpose")
        self._types = self._d["types"]
        self._members = self._d["interactions"]
        require(type(self._types) is dict and type(self._members) is dict and bool(self._members), "missing type/interaction inventory")
        require(all(name(t) and t not in PRIMITIVES for t in self._types), "invalid type name")
        require(all(name(t) for t in self._members), "invalid interaction name")
        self._check()

    def declaration(self):
        return json.loads(canonical(self._d))

    def _ref(self, t):
        require(isinstance(t, str) and (t in PRIMITIVES or t in self._types), "unresolved type")

    def _check(self):
        refs = {}
        for t, d in self._types.items():
            require(type(d) is dict, "type must be object")
            form = d.get("form")
            children = []
            if form in ("text", "octets"):
                keys(d, ("form", "limit"), ("min_length", "min_chars", "max_chars") if form == "text" else ())
                require(type(d["limit"]) is int and 1 <= d["limit"] <= 1048576, "invalid byte limit")
                if "min_length" in d:
                    require(type(d["min_length"]) is int and 0 <= d["min_length"] <= d["limit"], "invalid text minimum")
                if form == "text":
                    for key in ("min_chars", "max_chars"):
                        if key in d:
                            require(type(d[key]) is int and 0 <= d[key] <= 1048576, "invalid character bound")
                    low = d.get("min_chars", 0)
                    high = min(d.get("max_chars", d["limit"]), d["limit"])
                    require(low <= high and d.get("min_length", 0) <= 4 * high, "inconsistent text bounds")
            elif form == "enum":
                keys(d, ("form", "symbols"))
                symbols = d["symbols"]
                require(type(symbols) is dict and bool(symbols) and all(name(k) and type(v) is int for k,v in symbols.items()), "invalid enum")
                require(len(set(symbols.values())) == len(symbols), "duplicate enum code")
            elif form == "number":
                keys(d, ("form","representation","bounds"), ("unit",))
                rep = d["representation"]
                require(isinstance(rep, str) and rep in PRIMITIVES - {"bool"}, "unsupported representation")
                require(type(d["bounds"]) is list and len(d["bounds"]) == 2, "invalid bounds")
                low, high = (number(v, rep) for v in d["bounds"])
                require(low <= high, "reversed bounds")
                if "unit" in d:
                    require(isinstance(d["unit"], str) and d["unit"].strip() == d["unit"] and 0 < len(d["unit"]) <= 80, "invalid unit label")
            elif form == "list":
                keys(d, ("form","element","limit"), ("min_length",))
                require(type(d["limit"]) is int and 1 <= d["limit"] <= 4096, "list limit")
                if "min_length" in d:
                    require(type(d["min_length"]) is int and 0 <= d["min_length"] <= d["limit"], "invalid list minimum")
                children.append(d["element"])
            elif form == "array":
                keys(d, ("form","element","length"))
                require(type(d["length"]) is int and 1 <= d["length"] <= 4096, "array length")
                children.append(d["element"])
            elif form == "nullable":
                keys(d, ("form","element"))
                children.append(d["element"])
            elif form == "map":
                keys(d, ("form","element","limit","key_limit"))
                require(type(d["limit"]) is int and 1 <= d["limit"] <= 4096 and type(d["key_limit"]) is int and 1 <= d["key_limit"] <= 1024, "map limits")
                children.append(d["element"])
            elif form == "struct":
                keys(d, ("form","fields"))
                require(type(d["fields"]) is dict and bool(d["fields"]), "empty struct")
                for k, f in d["fields"].items():
                    require(name(k), "invalid field name")
                    keys(f, ("type","presence"))
                    require(f["presence"] in ("required","optional"), "invalid presence")
                    children.append(f["type"])
            elif form == "choice":
                keys(d, ("form","alternatives"))
                require(type(d["alternatives"]) is dict and bool(d["alternatives"]) and all(name(k) for k in d["alternatives"]), "invalid choice")
                children.extend(d["alternatives"].values())
            else:
                raise ModelError("unknown type form")
            for child in children:
                self._ref(child)
            refs[t] = children

        heights = {}
        def visit(t, active):
            if t in PRIMITIVES:
                return 0
            require(t not in active and len(active) <= 64, "recursive or excessively deep type")
            if t not in heights:
                heights[t] = 1 + max((visit(c, active | {t}) for c in refs[t]), default=0)
            require(heights[t] + len(active) <= 64, "type depth exceeds 64")
            return heights[t]
        for t in refs:
            visit(t, set())

        for d in self._members.values():
            require(type(d) is dict, "interaction must be object")
            form = d.get("interaction")
            if form in ("observation","notification"):
                keys(d, ("interaction","value","availability","purpose"))
                self._ref(d["value"])
            elif form == "calculation":
                keys(d, ("interaction","request","result","errors","availability","purpose"))
                self._ref(d["request"])
                self._ref(d["result"])
                require(isinstance(d["errors"], dict), "errors must be mapping")
                for key, typ in d["errors"].items():
                    require(name(key), "invalid error name")
                    self._ref(typ)
            elif form == "local_action":
                keys(d, ("interaction","goal","result","feedback","errors","availability","purpose","lifecycle"))
                for field in ("goal","result","feedback"):
                    self._ref(d[field])
                require(type(d["errors"]) is dict, "action errors must be mapping")
                for key, typ in d["errors"].items():
                    require(name(key), "invalid action error name")
                    self._ref(typ)
                require(d["lifecycle"] == "cooperative_study_v1", "unknown action lifecycle")
            elif form == "sample_series":
                keys(d, ("interaction","sample","capacity","ordering","overflow","availability","purpose"))
                self._ref(d["sample"])
                require(type(d["capacity"]) is int and 1 <= d["capacity"] <= 4096, "invalid series capacity")
                require(d["ordering"] == "insertion" and d["overflow"] == "reject", "unsupported series policy")
            else:
                raise ModelError("unsupported interaction")
            require(d["availability"] in ("required","optional"), "invalid availability")
            require(isinstance(d["purpose"], str) and d["purpose"].strip(), "missing interaction purpose")

    def value(self, type_name, value):
        self._ref(type_name)
        self._validate(type_name, value)
        return value

    def _validate(self, t, v):
        if t == "bool":
            require(type(v) is bool, "boolean required")
        elif t in PRIMITIVES:
            number(v, t)
        else:
            d = self._types[t]
            form = d["form"]
            if form == "number":
                x = number(v, d["representation"])
                low, high = (number(z, d["representation"]) for z in d["bounds"])
                require(low <= x <= high, "number outside bounds")
            elif form == "text":
                require(type(v) is str and d.get("min_length", 0) <= len(v.encode("utf-8")) <= d["limit"], "bounded UTF-8 text required")
                require(d.get("min_chars", 0) <= len(v) <= d.get("max_chars", d["limit"]), "text character bound")
            elif form == "octets":
                require(type(v) is str and len(v) % 2 == 0 and bool(re.fullmatch(r"[a-f0-9]*", v)) and len(v)//2 <= d["limit"], "bounded lowercase octets required")
            elif form == "enum":
                require(type(v) is str and v in d["symbols"], "unknown enum symbol")
            elif form == "list":
                require(type(v) is list and d.get("min_length", 0) <= len(v) <= d["limit"], "list bound exceeded")
                for item in v:
                    self._validate(d["element"], item)
            elif form == "array":
                require(type(v) is list and len(v) == d["length"], "array length mismatch")
                for item in v:
                    self._validate(d["element"], item)
            elif form == "nullable":
                if v is not None:
                    self._validate(d["element"], v)
            elif form == "map":
                require(type(v) is dict and len(v) <= d["limit"], "map bound exceeded")
                for k, item in v.items():
                    require(type(k) is str and 0 < len(k.encode("utf-8")) <= d["key_limit"], "map key bound")
                    self._validate(d["element"], item)
            elif form == "struct":
                fields = d["fields"]
                required = {k for k,f in fields.items() if f["presence"] == "required"}
                keys(v, required, set(fields) - required)
                for k, item in v.items():
                    self._validate(fields[k]["type"], item)
            elif form == "choice":
                keys(v, ("tag","value"))
                require(type(v["tag"]) is str and v["tag"] in d["alternatives"], "unknown choice")
                self._validate(d["alternatives"][v["tag"]], v["value"])

    def observation(self, interaction, value):
        d = self._members.get(interaction)
        require(d is not None and d["interaction"] in ("observation","notification"), "not an observation or notification")
        return self.value(d["value"], value)

    def calculation_request(self, interaction, value):
        d = self._members.get(interaction)
        require(d is not None and d["interaction"] == "calculation", "not a calculation")
        return self.value(d["request"], value)

    def calculation_result(self, interaction, value):
        d = self._members.get(interaction)
        require(d is not None and d["interaction"] == "calculation", "not a calculation")
        return self.value(d["result"], value)

    def action_value(self, interaction, phase, value):
        d = self._members.get(interaction)
        require(d is not None and d["interaction"] == "local_action", "not a local action")
        require(phase in ("goal","feedback","result"), "unknown action phase")
        return self.value(d[phase], value)

    def series_sample(self, interaction, value):
        d = self._members.get(interaction)
        require(d is not None and d["interaction"] == "sample_series", "not a sample series")
        return self.value(d["sample"], value)
