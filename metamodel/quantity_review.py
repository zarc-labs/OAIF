# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exact rational quantity conversion review helper, not a normative API."""
from fractions import Fraction
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent / "quantity-review-01"
INTEGER = re.compile(r"(?:0|-?[1-9][0-9]*)")


def exact_int(value):
    if not isinstance(value, str) or len(value) > 128 or not INTEGER.fullmatch(value):
        raise ValueError("invalid bounded decimal integer")
    return int(value)


def rational(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected rational pair")
    n, d = map(exact_int, value)
    if d <= 0:
        raise ValueError("denominator must be positive")
    return Fraction(n, d)


def load_catalog():
    return json.loads((BASE / "catalog.json").read_text(encoding="utf-8"))


def convert(catalog, request):
    """No mutation; exact arithmetic; explicit refusal on unsupported conversion."""
    try:
        if not isinstance(request, dict):
            raise ValueError("request object required")
        required = {"quantity", "from_quantity", "from_unit", "to_unit", "value"}
        optional = {"integer_type", "rounding"}
        if not required <= request.keys() or request.keys() - required - optional:
            raise ValueError("request fields")
        if request["quantity"] != request["from_quantity"]:
            raise ValueError("quantity identity mismatch")
        quantities = {r["id"]: r for r in catalog["quantities"]}
        units = {r["id"]: r for r in catalog["units"]}
        q = quantities[request["quantity"]]
        source, target = units[request["from_unit"]], units[request["to_unit"]]
        for unit in (source, target):
            if (unit["id"] not in q["units"] or unit["dimension"] != q["dimension"]
                    or unit["kind"] != q["kind"]):
                raise ValueError("unsupported unit for quantity")
            if rational(unit["scale"]) <= 0:
                raise ValueError("nonpositive scale")
        value = rational(request["value"])
        reference = value * rational(source["scale"]) + rational(source["offset"])
        result = (reference - rational(target["offset"])) / rational(target["scale"])
        if ("integer_type" in request) != ("rounding" in request):
            raise ValueError("integer type and rounding must be paired")
        if "integer_type" in request:
            types = {r["id"]: r for r in catalog["types"]}
            typ = types[request["integer_type"]]
            rounding = request["rounding"]
            if typ["kind"] != "integer" or rounding not in ("exact", "nearest_away"):
                raise ValueError("unsupported integer conversion")
            low, high = exact_int(typ["lower"]), exact_int(typ["upper"])
            if low > high:
                raise ValueError("invalid bounds")
            if rounding == "exact":
                if result.denominator != 1:
                    return {"status": "INEXACT"}
                rounded = result.numerator
            else:
                quotient, remainder = divmod(abs(result.numerator), result.denominator)
                rounded = quotient + (2 * remainder >= result.denominator)
                if result < 0:
                    rounded = -rounded
            if not low <= rounded <= high:
                return {"status": "OVERFLOW"}
            result = Fraction(rounded)
        return {"status": "OK", "value": [str(result.numerator), str(result.denominator)]}
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        return {"status": "INVALID"}
