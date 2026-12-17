# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only integer interval comparison, not a physical clock service."""
import re

MAX = (1 << 53) - 1


def _fields(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("invalid fields")


def _number(value):
    if type(value) is not str or len(value) > 16 or not re.fullmatch(r"0|[1-9][0-9]*", value):
        raise ValueError("invalid integer")
    result = int(value)
    if result > MAX:
        raise ValueError("integer range")
    return result


def _identity(value):
    _fields(value, ("domain", "epoch"))
    if any(type(x) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", x)
           for x in value.values()):
        raise ValueError("identity")
    return value


def _interval(value):
    if type(value) is not list or len(value) != 2:
        raise ValueError("interval")
    low, high = map(_number, value)
    if low > high:
        raise ValueError("interval order")
    return low, high


def _record(value):
    _fields(value, ("clock", "interval_us"))
    return _identity(value["clock"]), (None if value["interval_us"] is None
                                       else _interval(value["interval_us"]))


def _mapping(value):
    if value is None:
        return None
    _fields(value, ("source", "reference", "valid_us", "local_anchor_us",
                    "reference_anchor_us", "error_bound_us"))
    source, ref = _identity(value["source"]), _identity(value["reference"])
    valid = _interval(value["valid_us"])
    local, remote, error = (_number(value[k]) for k in
                            ("local_anchor_us", "reference_anchor_us", "error_bound_us"))
    if not valid[0] <= local <= valid[1]:
        raise ValueError("anchor outside validity")
    return source, ref, valid, local, remote, error


def _project(interval, mapping):
    _, _, valid, local, remote, error = mapping
    lo, hi = interval
    if not valid[0] <= lo <= hi <= valid[1]:
        return "OUTSIDE_VALIDITY", None
    lo, hi = lo - local + remote - error, hi - local + remote + error
    if lo < 0 or hi > MAX:
        return "OUT_OF_RANGE", None
    return "OK", (lo, hi)


def compare(query):
    try:
        _fields(query, ("left", "right", "left_mapping", "right_mapping"))
        ca, a = _record(query["left"])
        cb, b = _record(query["right"])
        ma, mb = _mapping(query["left_mapping"]), _mapping(query["right_mapping"])
    except (ValueError, TypeError, KeyError):
        return {"status": "INVALID"}
    if a is None or b is None:
        return {"status": "UNAVAILABLE"}
    if ca == cb:
        if ma is not None or mb is not None:
            return {"status": "INCOMPATIBLE"}
        reference = ca
    else:
        if ma is None or mb is None or ma[0] != ca or mb[0] != cb or ma[1] != mb[1]:
            return {"status": "INCOMPATIBLE"}
        reference = ma[1]
        status, a = _project(a, ma)
        if status != "OK":
            return {"status": status}
        status, b = _project(b, mb)
        if status != "OK":
            return {"status": status}
    status = "BEFORE" if a[1] < b[0] else "AFTER" if b[1] < a[0] else "OVERLAP"
    return {"status": status, "reference": dict(reference),
            "left_us": list(map(str, a)), "right_us": list(map(str, b))}
