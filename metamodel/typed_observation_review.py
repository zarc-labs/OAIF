# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic typed observation fragment review; no sensor qualification."""
import re

TYPES = {
    "distance": ("i32", "mm", -(2**31), 2**31-1),
    "absolute_temperature": ("i32", "degC", -(2**31), 2**31-1),
    "temperature_difference": ("i32", "deltaC", -(2**31), 2**31-1),
    "information_size": ("u64", "B", 0, 2**64-1),
}


def token(x):
    return type(x) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", x) is not None


def exact(x, fields):
    return type(x) is dict and set(x) == set(fields)


def admit(x):
    invalid = {"status": "INVALID"}
    if type(x) is not dict:
        return invalid
    common = ("profile", "revision", "quantity", "type", "type_revision", "unit",
              "availability", "provenance")
    available = x.get("availability") == "available"
    if not exact(x, common + (("value",) if available else ())) or x["availability"] not in ("available", "unavailable"):
        return invalid
    if not all(token(x[k]) for k in ("profile", "quantity", "type", "unit")):
        return invalid
    if type(x["revision"]) is not str or type(x["type_revision"]) is not str:
        return invalid
    p = x["provenance"]
    if (not exact(p, ("producer", "configuration_sha256")) or not token(p["producer"])
            or type(p["configuration_sha256"]) is not str
            or re.fullmatch(r"[0-9a-f]{64}", p["configuration_sha256"]) is None):
        return invalid
    spec = TYPES.get(x["quantity"])
    if (x["profile"] != "example.typed-observation" or x["revision"] != "0.1.0"
            or x["type_revision"] != "0.1.0" or spec is None
            or x["type"] != spec[0] or x["unit"] != spec[1]):
        return {"status": "UNSUPPORTED_IDENTITY"}
    if available:
        value = x["value"]
        if type(value) is not str or len(value) > 21 or re.fullmatch(r"0|-?[1-9][0-9]*", value) is None:
            return invalid
        if not spec[2] <= int(value) <= spec[3]:
            return {"status": "OUT_OF_RANGE"}
    return {"status": "VALID_FRAGMENT", "availability": x["availability"]}
