# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Separate review implementation; byte hex is only a fixture adapter."""
import json
import re

ID = "example.oaif.counter-sample"
REV = "0.1.0"
JSON_ID = "example.canonical-decimal-json"
BIN_ID = "example.fixed-big-endian"


def _integer(value, low, high):
    if not isinstance(value, str) or len(value) > 21 or not re.fullmatch(r"0|-?[1-9][0-9]*", value):
        raise ValueError("integer")
    n = int(value)
    if not low <= n <= high:
        raise ValueError("range")
    return n


def _sample(value):
    if not isinstance(value, dict) or value.get("status") not in ("available", "unavailable"):
        raise ValueError("shape")
    available = value["status"] == "available"
    if set(value) != ({"sequence", "status", "value"} if available else {"sequence", "status"}):
        raise ValueError("fields")
    result = {"sequence": str(_integer(value["sequence"], 0, (1 << 64)-1)), "status": value["status"]}
    if available:
        result["value"] = str(_integer(value["value"], -(1 << 63), (1 << 63)-1))
    return result


def _context(c):
    if not isinstance(c, dict) or set(c) != {"id", "revision", "representation"} or c["id"] != ID or c["revision"] != REV or c["representation"] not in (JSON_ID, BIN_ID):
        raise ValueError("context")


def encode(c, value):
    try:
        _context(c)
        x = _sample(value)
        if c["representation"] == JSON_ID:
            data = json.dumps(x, separators=(",", ":"), ensure_ascii=True)
        else:
            available = x["status"] == "available"
            raw = bytes([int(available)]) + int(x["sequence"]).to_bytes(8, "big")
            if available:
                raw += int(x["value"]).to_bytes(8, "big", signed=True)
            data = raw.hex()
        return {"status": "OK", "data": data}
    except (ValueError, TypeError, KeyError, OverflowError):
        return {"status": "REFUSED"}


def decode(c, data):
    try:
        _context(c)
        if not isinstance(data, str):
            raise ValueError("data")
        if c["representation"] == JSON_ID:
            if not 0 < len(data) <= 128 or not data.isascii():
                raise ValueError("size/alphabet")
            def unique(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("duplicate")
                    result[key] = value
                return result
            value = _sample(json.loads(data, object_pairs_hook=unique))
        else:
            if len(data) not in (18, 34) or not re.fullmatch(r"[0-9a-f]+", data):
                raise ValueError("hex")
            raw = bytes.fromhex(data)
            if (raw[0], len(raw)) not in ((0, 9), (1, 17)):
                raise ValueError("tag/length")
            value = {"sequence": str(int.from_bytes(raw[1:9], "big")), "status": "available" if raw[0] else "unavailable"}
            if raw[0]:
                value["value"] = str(int.from_bytes(raw[9:], "big", signed=True))
        if encode(c, value) != {"status": "OK", "data": data}:
            raise ValueError("noncanonical")
        return {"status": "OK", "value": value}
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return {"status": "REFUSED"}
