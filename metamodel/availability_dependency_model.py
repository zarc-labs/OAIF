# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic availability and dependency composition review; no transport.

Mutable in-memory dependency graph fixture. A service is effectively available
only when it is intrinsically available and every declared dependency resolves,
recursively, to an available declared service with no dependency cycle. A
governed invoke additionally checks request identity and an inclusive logical
deadline. Refusals never mutate the graph. No resource admission, scheduling,
recovery policy or physical qualification claim.
"""
import copy
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
MAX = (1 << 53) - 1


def token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def uint(value):
    return type(value) is int and 0 <= value <= MAX


def new_graph():
    return {"services": {}, "processed": []}


def declare(graph, service, dependencies, available):
    if (not token(service) or not isinstance(dependencies, list)
            or not all(token(d) for d in dependencies) or service in dependencies
            or type(available) is not bool):
        return {"status": "INVALID"}
    if service in graph["services"]:
        return {"status": "DUPLICATE_SERVICE"}
    graph["services"][service] = {"available": available,
                                  "dependencies": list(dependencies)}
    return {"status": "DECLARED"}


def set_available(graph, service, available):
    if not token(service) or type(available) is not bool:
        return {"status": "INVALID"}
    if service not in graph["services"]:
        return {"status": "UNKNOWN_SERVICE"}
    graph["services"][service]["available"] = available
    return {"status": "OK"}


def effective(graph, service, visiting=()):
    if service not in graph["services"]:
        return "UNKNOWN_SERVICE"
    if service in visiting:
        return "CYCLIC_DEPENDENCY"
    row = graph["services"][service]
    if not row["available"]:
        return "UNAVAILABLE"
    for name in row["dependencies"]:
        if name in visiting:
            return "CYCLIC_DEPENDENCY"
        if name not in graph["services"]:
            return "DEPENDENCY_MISSING"
        if not graph["services"][name]["available"]:
            return "DEPENDENCY_UNAVAILABLE"
        outcome = effective(graph, name, (*visiting, service))
        if outcome != "AVAILABLE":
            return outcome
    return "AVAILABLE"


def invoke(graph, service, request_id, time, deadline):
    if (not token(service) or not token(request_id) or not uint(time)
            or not uint(deadline)):
        return {"status": "INVALID"}
    if service not in graph["services"]:
        return {"status": "UNKNOWN_SERVICE"}
    if request_id in graph["processed"]:
        return {"status": "DUPLICATE_REQUEST"}
    if time > deadline:
        return {"status": "DEADLINE_EXCEEDED"}
    outcome = effective(graph, service)
    if outcome != "AVAILABLE":
        return {"status": outcome}
    graph["processed"].append(request_id)
    return {"status": "COMPLETED", "response": {"service": service,
                                                "request_id": request_id}}


_CALLS = {"declare": lambda g, a: declare(g, a["service"], a["dependencies"], a["available"]),
          "set_available": lambda g, a: set_available(g, a["service"], a["available"]),
          "effective": lambda g, a: {"status": effective(g, a["service"])},
          "invoke": lambda g, a: invoke(g, a["service"], a["request_id"], a["time"], a["deadline"])}

REFUSALS = {"INVALID", "DUPLICATE_SERVICE", "UNKNOWN_SERVICE", "DUPLICATE_REQUEST",
            "DEADLINE_EXCEEDED", "UNAVAILABLE", "DEPENDENCY_MISSING",
            "DEPENDENCY_UNAVAILABLE", "CYCLIC_DEPENDENCY"}


def verify(fixture):
    """Replay graph vectors; refusals must not mutate the graph."""
    counts = {"graphs": 0, "steps": 0}
    for case in fixture.get("graphs", []):
        graph = new_graph()
        for step in case["steps"]:
            before = copy.deepcopy(graph)
            got = _CALLS[step["call"]["method"]](graph, step["call"]["args"])
            if got != step["expected"]:
                raise ValueError(case["id"] + ": " + str(got))
            if got["status"] in REFUSALS and graph != before:
                raise ValueError(case["id"] + ": refusal mutated graph")
            counts["steps"] += 1
        counts["graphs"] += 1
    return counts