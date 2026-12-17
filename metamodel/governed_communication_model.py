# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic governed communication contract review: channels and sessions.

Mutable in-memory channel fixture governed by a contract identity and a single
declared mode. Contract compatibility is exact-identity based; channel
lifecycle OPEN -> CLOSED is terminal; request/response sessions enforce request
identity, an inclusive logical deadline and governed settlement; publication is
only admitted on a channel whose declared mode governs it. Refusals never
mutate the channel. No transport, wire protocol or authority claim.
"""
import copy
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")
MAX = (1 << 53) - 1
MODES = ("request-response", "pubsub")


def token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def version(value):
    if type(value) is not str or VERSION.fullmatch(value) is None:
        return False
    return all(int(part) <= 65535 for part in value.split("."))


def uint(value):
    return type(value) is int and 0 <= value <= MAX


def _contract(value):
    if (not isinstance(value, dict) or set(value) != {"id", "revision"}
            or not token(value["id"]) or not version(value["revision"])):
        return None
    return {"id": value["id"], "revision": value["revision"]}


def compatible(left, right):
    if _contract(left) is None or _contract(right) is None:
        raise ValueError("contract")
    if left["id"] != right["id"]:
        return "UNKNOWN_CONTRACT"
    if left["revision"] != right["revision"]:
        return "INCOMPATIBLE_REVISION"
    return "COMPATIBLE"


def open_channel(contract, mode):
    identity = _contract(contract)
    if identity is None or mode not in MODES:
        raise ValueError("channel")
    return {"contract": identity, "mode": mode, "phase": "OPEN",
            "requests": {}, "last": None}


def begin(channel, request_id, deadline):
    if channel["phase"] != "OPEN":
        return {"status": "LIFECYCLE_VIOLATION"}
    if not token(request_id) or not uint(deadline):
        return {"status": "INVALID"}
    if request_id in channel["requests"]:
        return {"status": "DUPLICATE_REQUEST"}
    channel["requests"][request_id] = {"deadline": int(deadline), "phase": "PENDING"}
    return {"status": "OK"}


def settle(channel, request_id, kind, time):
    if channel["phase"] != "OPEN":
        return {"status": "LIFECYCLE_VIOLATION"}
    if not token(request_id) or kind not in ("complete", "refuse", "expire") or not uint(time):
        return {"status": "INVALID"}
    request = channel["requests"].get(request_id)
    if request is None:
        return {"status": "UNKNOWN_REQUEST"}
    if request["phase"] != "PENDING":
        return {"status": "LIFECYCLE_VIOLATION"}
    if kind == "expire":
        if time <= request["deadline"]:
            return {"status": "NOT_DUE"}
        request["phase"] = "TIMED_OUT"
        return {"status": "OK"}
    if time > request["deadline"]:
        return {"status": "DEADLINE_EXCEEDED"}
    request["phase"] = {"complete": "COMPLETED", "refuse": "REFUSED"}[kind]
    return {"status": "OK"}


def close(channel):
    if channel["phase"] != "OPEN":
        return {"status": "LIFECYCLE_VIOLATION"}
    channel["phase"] = "CLOSED"
    return {"status": "OK"}


def publish(channel, sequence, value):
    if channel["mode"] != "pubsub":
        return {"status": "MODE_NOT_GOVERNED"}
    if channel["phase"] != "OPEN":
        return {"status": "LIFECYCLE_VIOLATION"}
    if not uint(sequence) or not (uint(value) or token(value)):
        return {"status": "INVALID"}
    if channel["last"] is not None and sequence <= channel["last"]:
        return {"status": "DUPLICATE_PUBLICATION"}
    channel["last"] = int(sequence)
    return {"status": "PUBLISHED"}


_CALLS = {"begin": lambda c, a: begin(c, a["request_id"], a["deadline"]),
          "settle": lambda c, a: settle(c, a["request_id"], a["kind"], a["time"]),
          "close": lambda c, a: close(c),
          "publish": lambda c, a: publish(c, a["sequence"], a["value"])}

REFUSALS = {"INVALID", "DUPLICATE_REQUEST", "LIFECYCLE_VIOLATION", "UNKNOWN_REQUEST",
            "NOT_DUE", "DEADLINE_EXCEEDED", "MODE_NOT_GOVERNED", "DUPLICATE_PUBLICATION"}


def verify(fixture):
    """Replay channel vectors; refusals must not mutate the channel."""
    counts = {"channels": 0, "steps": 0, "compatibilityCases": 0}
    for case in fixture.get("compatibility", []):
        got = compatible(case["left"], case["right"])
        if got != case["expected"]:
            raise ValueError(case["id"] + ": " + got)
        counts["compatibilityCases"] += 1
    for case in fixture.get("channels", []):
        channel = open_channel(case["contract"], case["mode"])
        for step in case["steps"]:
            before = copy.deepcopy(channel)
            got = _CALLS[step["call"]["method"]](channel, step["call"]["args"])
            if got != step["expected"]:
                raise ValueError(case["id"] + ": " + str(got))
            if got["status"] in REFUSALS and channel != before:
                raise ValueError(case["id"] + ": refusal mutated channel")
            counts["steps"] += 1
        counts["channels"] += 1
    return counts