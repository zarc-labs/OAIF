# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Provider-independent capability and quality review model; draft only.

Serialized review model of declared provider capabilities with a review-status
quality ladder (UNREVIEWED -> SELF_DECLARED -> QUALIFIED). Quality labels
describe review standing only; they are not certifications, measurements or
admission decisions. Provider-independent: no runtime, transport or vendor
assumptions. Review-only, non-normative proposal.
"""
import json
import re

MODES = ("read", "write", "configure", "diagnose")
QUALITY_LADDER = ("UNREVIEWED", "SELF_DECLARED", "QUALIFIED")
MAX_EVENTS = 128
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")


def _token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def _fields(value, expected):
    return type(value) is dict and set(value) == set(expected)


def replay(query):
    """No mutation of the query; explicit refusal statuses; review-only."""
    if not _fields(query, ("events",)) or type(query["events"]) is not list \
            or len(query["events"]) > MAX_EVENTS:
        return {"status": "INVALID"}
    capabilities = {}
    steps = []
    for event in query["events"]:
        kind = event.get("kind") if type(event) is dict else None
        status = "INVALID"
        extra = {}
        if kind == "declare":
            if _fields(event, ("kind", "capability", "mode")) \
                    and _token(event["capability"]) and event["mode"] in MODES:
                if event["capability"] in capabilities:
                    status = "DUPLICATE"
                else:
                    capabilities[event["capability"]] = {
                        "mode": event["mode"], "quality": "UNREVIEWED",
                        "retired": False}
                    status = "OK"
        elif kind == "annotate":
            if _fields(event, ("kind", "capability", "quality")) \
                    and _token(event["capability"]) and event["quality"] in QUALITY_LADDER:
                entry = capabilities.get(event["capability"])
                if entry is None:
                    status = "UNDEFINED"
                elif entry["retired"]:
                    status = "RETIRED"
                else:
                    current = QUALITY_LADDER.index(entry["quality"])
                    requested = QUALITY_LADDER.index(event["quality"])
                    if requested == current:
                        status = "NO_CHANGE"
                    elif requested < current:
                        status = "DOWNGRADE_REFUSED"
                    else:
                        entry["quality"] = event["quality"]
                        extra = {"quality": event["quality"]}
                        status = "OK"
        elif kind == "invoke":
            if _fields(event, ("kind", "capability", "mode")) \
                    and _token(event["capability"]) and event["mode"] in MODES:
                entry = capabilities.get(event["capability"])
                if entry is None:
                    status = "UNDEFINED"
                elif entry["retired"]:
                    status = "RETIRED"
                elif entry["mode"] != event["mode"]:
                    status = "MODE_MISMATCH"
                else:
                    extra = {"mode": event["mode"]}
                    status = "OK"
        elif kind == "retire":
            if _fields(event, ("kind", "capability")) and _token(event["capability"]):
                entry = capabilities.get(event["capability"])
                if entry is None:
                    status = "UNDEFINED"
                elif entry["retired"]:
                    status = "RETIRED"
                else:
                    entry["retired"] = True
                    status = "OK"
        step = {"status": status}
        step.update(extra)
        steps.append(step)
    return {"status": "OK", "steps": steps}


def load_vectors(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)