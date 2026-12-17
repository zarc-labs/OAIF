# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Serialized review model only; no storage allocation, device or executor access."""
import re

MAX = (1 << 53) - 1


def _uint(v):
    return type(v) is int and 0 <= v <= MAX


def _token(v):
    return type(v) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", v) is not None


def _fields(v, expected):
    return type(v) is dict and set(v) == set(expected)


def _empty(generation):
    return dict(generation=generation, owner=None, request=None,
                cancel_requested=False, terminal=None, access_ceased=False)


def replay(query):
    if (not _fields(query, ("initial_generation", "events"))
            or not _uint(query["initial_generation"])
            or type(query["events"]) is not list or len(query["events"]) > 128):
        return {"status": "INVALID"}
    state = _empty(query["initial_generation"])
    steps = []
    for event in query["events"]:
        kind = event.get("kind") if type(event) is dict else None
        status = "REFUSED"
        if kind == "acquire":
            if not _fields(event, ("kind", "owner")) or not _token(event["owner"]):
                status = "INVALID"
            elif state["owner"] is not None:
                status = "BUSY"
            elif state["generation"] == MAX:
                status = "EXHAUSTED"
            else:
                state = _empty(state["generation"] + 1)
                state["owner"] = event["owner"]
                status = "OK"
        else:
            common = ("kind", "owner", "generation")
            if kind in ("submit", "cancel", "cease"):
                required = common + ("request",)
            elif kind == "terminal":
                required = common + ("request", "outcome")
            elif kind == "release":
                required = common
            else:
                required = None
            if (required is None or not _fields(event, required)
                    or not _token(event["owner"]) or not _uint(event["generation"])
                    or ("request" in required and not _token(event["request"]))
                    or (kind == "terminal" and event["outcome"] not in ("COMPLETED", "CANCELLED", "FAILED"))):
                status = "INVALID"
            elif (state["owner"] is None or event["owner"] != state["owner"]
                  or event["generation"] != state["generation"]):
                status = "STALE_OR_FOREIGN"
            elif kind == "release":
                if state["request"] is None or (state["terminal"] is not None and state["access_ceased"]):
                    state = _empty(state["generation"])
                    status = "OK"
            elif kind == "submit":
                if state["request"] is None:
                    state["request"] = event["request"]
                    status = "OK"
            elif state["request"] is None or state["request"] != event["request"]:
                status = "STALE_OR_FOREIGN"
            elif kind == "cancel":
                if state["terminal"] is None and not state["cancel_requested"]:
                    state["cancel_requested"] = True
                    status = "OK"
            elif kind == "terminal":
                if state["terminal"] is None and (event["outcome"] != "CANCELLED" or state["cancel_requested"]):
                    state["terminal"] = event["outcome"]
                    status = "OK"
            elif kind == "cease":
                if not state["access_ceased"]:
                    state["access_ceased"] = True
                    status = "OK"
        steps.append({"status": status, "state": dict(state)})
    return {"status": "OK", "steps": steps}
