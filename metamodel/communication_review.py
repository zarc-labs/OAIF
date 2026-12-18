# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic local communication review: second language, no transport.

Version domain: OAIF-CL-VDM-001/002/004 in ``idl/version-domain-v1.json``.
"""
import math
import re

MAX = (1 << 53) - 1
# Version domain (OAIF-CL-VDM-001/002/004, idl/version-domain-v1.json): an
# unsigned 0..65535 component, at most five decimal digits, no leading zero.
# Kept module-level so the bound is greppable and comparable across evaluators.
MAX_COMPONENT = 65535
MAX_COMPONENT_DIGITS = 5
VERSION_TRIPLE = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")


def uint(value):
    return type(value) in (int, float) and (type(value) is int or
        math.isfinite(value) and value.is_integer()) and 0 <= value <= MAX


def token(value):
    return type(value) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", value) is not None


def version(value):
    return type(value) is str and VERSION_TRIPLE.fullmatch(value) is not None and all(
        int(part) <= MAX_COMPONENT for part in value.split("."))


def subscription(capacity):
    if not uint(capacity) or capacity == 0:
        raise ValueError("capacity")
    return {"phase": "NEW", "capacity": int(capacity), "last": None, "queue": []}


def pub_step(old, action):
    fail = lambda status: {"status": status, "next": old}
    if not isinstance(action, dict):
        return fail("INVALID")
    kind = action.get("kind")
    if kind == "open":
        return {"status": "OK", "next": {**old, "phase": "ACTIVE"}} if old["phase"] == "NEW" else fail("REFUSED")
    if old["phase"] != "ACTIVE":
        return fail("NOT_ACTIVE")
    if kind == "publish":
        seq = action.get("sequence")
        if not uint(seq):
            return fail("INVALID")
        if old["last"] is not None and seq <= old["last"]:
            return fail("OUT_OF_ORDER")
        if len(old["queue"]) >= old["capacity"]:
            return fail("FULL")
        return {"status": "ENQUEUED", "next": {**old, "last": int(seq), "queue": [*old["queue"], int(seq)]}}
    if kind == "take":
        if not old["queue"]:
            return fail("EMPTY")
        return {"status": "TAKEN", "value": old["queue"][0], "next": {**old, "queue": old["queue"][1:]}}
    if kind == "close":
        return {"status": "OK", "discarded": len(old["queue"]), "next": {**old, "phase": "CLOSED", "queue": []}}
    return fail("INVALID")


def begin(identifier, start, deadline):
    if not token(identifier) or not uint(start) or not uint(deadline) or deadline < start:
        raise ValueError("request")
    return {"id": identifier, "last": int(start), "deadline": int(deadline), "phase": "PENDING"}


def rpc_step(old, action):
    fail = lambda status: {"status": status, "next": old}
    if not isinstance(action, dict):
        return fail("INVALID")
    identifier, time, kind = (action.get(k) for k in ("id", "time", "kind"))
    if not token(identifier) or not uint(time) or kind not in ("complete", "refuse", "cancel", "expire"):
        return fail("INVALID")
    if identifier != old["id"]:
        return fail("INCOMPATIBLE")
    if old["phase"] != "PENDING":
        return fail("TERMINAL")
    if time < old["last"]:
        return fail("REGRESSION")
    if kind == "expire":
        if time <= old["deadline"]:
            return fail("NOT_DUE")
        phase = "TIMED_OUT"
    else:
        if time > old["deadline"]:
            return fail("LATE")
        phase = {"complete": "COMPLETED", "refuse": "REFUSED", "cancel": "CANCELLED"}[kind]
    return {"status": "OK", "next": {**old, "last": int(time), "phase": phase}}


def discover(rows, query):
    def identity(row):
        if not isinstance(row, dict) or not token(row.get("service")) or not token(row.get("contract")) or not version(row.get("revision")):
            return None
        return tuple(row[k] for k in ("service", "contract", "revision"))
    wanted = identity(query)
    if not isinstance(rows, list) or wanted is None:
        return {"status": "INVALID"}
    seen = set()
    for row in rows:
        key = identity(row)
        if key is None or type(row.get("available")) is not bool or key in seen:
            return {"status": "INVALID"}
        seen.add(key)
    if not any(row["service"] == wanted[0] for row in rows):
        return {"status": "UNKNOWN_SERVICE"}
    for row in rows:
        if identity(row) == wanted:
            return {"status": "AVAILABLE" if row["available"] else "UNAVAILABLE",
                    "identity": dict(zip(("service", "contract", "revision"), wanted))}
    return {"status": "UNSUPPORTED_REVISION"}
