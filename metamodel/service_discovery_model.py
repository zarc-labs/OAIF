# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic local service discovery review: second language, no transport.

Mutable in-memory registry fixture. Register appends one exact-identity row;
discover answers exact (service, contract, revision) lookups; resolve composes
declared dependency availability over the same rows. Refusals never mutate the
registry. No dynamic discovery, authentication, reachability, negotiation or
transport claim.
"""
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")


def token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def version(value):
    if type(value) is not str or VERSION.fullmatch(value) is None:
        return False
    return all(int(part) <= 65535 for part in value.split("."))


def _identity(value):
    if (not isinstance(value, dict)
            or set(value) != {"service", "contract", "revision"}
            or not token(value["service"]) or not token(value["contract"])
            or not version(value["revision"])):
        return None
    return (value["service"], value["contract"], value["revision"])


def register(rows, row):
    """Append one registry row; refusals preserve rows unchanged."""
    if (not isinstance(row, dict)
            or set(row) != {"service", "contract", "revision", "available", "dependencies"}
            or not token(row["service"]) or not token(row["contract"])
            or not version(row["revision"]) or type(row["available"]) is not bool
            or not isinstance(row["dependencies"], list)
            or not all(token(d) for d in row["dependencies"])):
        return {"status": "INVALID"}
    identity = (row["service"], row["contract"], row["revision"])
    if any((r["service"], r["contract"], r["revision"]) == identity for r in rows):
        return {"status": "DUPLICATE_ENTRY"}
    rows.append({"service": row["service"], "contract": row["contract"],
                 "revision": row["revision"], "available": row["available"],
                 "dependencies": list(row["dependencies"])})
    return {"status": "REGISTERED"}


def discover(rows, query):
    """Exact-identity lookup; distinguishes unknown service, unsupported
    revision and unavailable availability without probing anything."""
    identity = _identity(query)
    if identity is None:
        return {"status": "INVALID"}
    if not any(r["service"] == identity[0] for r in rows):
        return {"status": "UNKNOWN_SERVICE"}
    for row in rows:
        if (row["service"], row["contract"], row["revision"]) == identity:
            return {"status": "AVAILABLE" if row["available"] else "UNAVAILABLE",
                    "identity": {"service": row["service"], "contract": row["contract"],
                                 "revision": row["revision"]}}
    return {"status": "UNSUPPORTED_REVISION"}


def _closure(rows, row, visiting):
    if not row["available"]:
        return "UNAVAILABLE"
    for name in row["dependencies"]:
        if name in visiting:
            return "CYCLIC_DEPENDENCY"
        declared = [r for r in rows if r["service"] == name]
        if not declared:
            return "DEPENDENCY_UNKNOWN"
        dependency = declared[0]
        if not dependency["available"]:
            return "DEPENDENCY_UNAVAILABLE"
        outcome = _closure(rows, dependency, (*visiting, row["service"]))
        if outcome != "AVAILABLE":
            return outcome
    return "AVAILABLE"


def resolve(rows, target):
    """Discover the exact identity, then compose declared dependency
    availability. A dependency must be declared and available; dependency
    problems propagate with their distinct cause."""
    found = discover(rows, target)
    if found["status"] != "AVAILABLE":
        return found
    identity = found["identity"]
    row = next(r for r in rows if (r["service"], r["contract"], r["revision"])
               == (identity["service"], identity["contract"], identity["revision"]))
    outcome = _closure(rows, row, ())
    if outcome != "AVAILABLE":
        return {"status": outcome}
    return {"status": "AVAILABLE", "identity": identity}


def verify(fixture):
    """Replay review vectors; refusals must not mutate inputs."""
    import copy
    counts = {"registrations": 0, "discoveryCases": 0, "resolutionCases": 0}
    for case in fixture.get("registrations", []):
        rows = copy.deepcopy(case["rows"])
        got = register(rows, case["row"])
        if got["status"] != case["expected"]["status"]:
            raise ValueError(case["id"] + ": " + got["status"])
        if case["expected"]["status"] == "REGISTERED" and len(rows) != len(case["rows"]) + 1:
            raise ValueError(case["id"] + ": registration did not append")
        if case["expected"]["status"] != "REGISTERED" and rows != case["rows"]:
            raise ValueError(case["id"] + ": refusal mutated registry")
        counts["registrations"] += 1
    for case in fixture.get("discovery", []):
        rows = copy.deepcopy(case["rows"])
        got = discover(rows, case["query"])
        if got["status"] != case["expected"]["status"]:
            raise ValueError(case["id"] + ": " + got["status"])
        if rows != case["rows"]:
            raise ValueError(case["id"] + ": discovery mutated registry")
        counts["discoveryCases"] += 1
    for case in fixture.get("resolution", []):
        rows = copy.deepcopy(case["rows"])
        got = resolve(rows, case["target"])
        if got["status"] != case["expected"]["status"]:
            raise ValueError(case["id"] + ": " + got["status"])
        if rows != case["rows"]:
            raise ValueError(case["id"] + ": resolution mutated registry")
        counts["resolutionCases"] += 1
    return counts