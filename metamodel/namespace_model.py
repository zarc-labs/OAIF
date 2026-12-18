# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Provider-independent namespace and identifier review model; draft only.

Serialized review model of qualified identifiers inside explicitly declared
namespaces. No registry service, transport, storage or provider technology is
assumed. Nothing here is normative; review-only proposal.
"""
import json
import re

MAX = (1 << 53) - 1
# Tightened label grammar; see idl/namespace-authority-v1.json label_grammar.
# The dot is the hierarchy separator, so every separator must be followed by at
# least one alphanumeric character and none may end the token. The old character
# class accepted a..b, a. and a--b, which made prefix comparison undefined.
TOKEN = re.compile(r"^(?:[A-Za-z][A-Za-z0-9]*(?:[._-][A-Za-z0-9]+)*)$")
MAX_TOKEN = 64
PRINTABLE = re.compile(r"[\x20-\x7e]*")
MAX_EVENTS = 128
MAX_BODY = 256

_OK = "OK"


def _token(value):
    return (type(value) is str and len(value) <= MAX_TOKEN
            and TOKEN.fullmatch(value) is not None)


def _revision(value):
    return type(value) is int and 1 <= value <= MAX


def _body(value):
    return type(value) is str and len(value) <= MAX_BODY and PRINTABLE.fullmatch(value) is not None


def _fields(value, expected):
    return type(value) is dict and set(value) == set(expected)


def replay(query):
    """No mutation of the query; explicit refusal statuses; review-only."""
    if not _fields(query, ("events",)) or type(query["events"]) is not list \
            or len(query["events"]) > MAX_EVENTS:
        return {"status": "INVALID"}
    namespaces = set()
    entries = {}
    steps = []
    for event in query["events"]:
        kind = event.get("kind") if type(event) is dict else None
        status = "INVALID"
        extra = {}
        if kind == "declare":
            if _fields(event, ("kind", "namespace")) and _token(event["namespace"]):
                if event["namespace"] in namespaces:
                    status = "DUPLICATE"
                else:
                    namespaces.add(event["namespace"])
                    status = _OK
        elif kind == "define":
            if (_fields(event, ("kind", "namespace", "identifier", "revision", "body"))
                    and _token(event["namespace"]) and _token(event["identifier"])
                    and _revision(event["revision"]) and _body(event["body"])):
                if event["namespace"] not in namespaces:
                    status = "UNKNOWN_NAMESPACE"
                else:
                    key = (event["namespace"], event["identifier"])
                    entry = entries.get(key)
                    if entry is not None and entry["retired"]:
                        status = "RETIRED"
                    elif entry is None:
                        if event["revision"] != 1:
                            status = "BAD_FIRST_REVISION"
                        else:
                            entries[key] = {"revision": 1, "body": event["body"],
                                            "retired": False}
                            extra = {"revision": 1}
                            status = _OK
                    elif event["revision"] < entry["revision"]:
                        status = "STALE_REVISION"
                    elif event["revision"] == entry["revision"]:
                        status = "DUPLICATE_REVISION"
                    else:
                        entries[key] = {"revision": event["revision"],
                                        "body": event["body"], "retired": False}
                        extra = {"revision": event["revision"]}
                        status = _OK
        elif kind == "resolve":
            exact = _fields(event, ("kind", "namespace", "identifier", "revision"))
            latest = _fields(event, ("kind", "namespace", "identifier"))
            if ((exact or latest) and _token(event["namespace"])
                    and _token(event["identifier"])
                    and (not exact or _revision(event["revision"]))):
                if event["namespace"] not in namespaces:
                    status = "UNKNOWN_NAMESPACE"
                else:
                    key = (event["namespace"], event["identifier"])
                    entry = entries.get(key)
                    if entry is None:
                        status = "UNDEFINED"
                    elif entry["retired"]:
                        status = "RETIRED"
                    elif exact and event["revision"] != entry["revision"]:
                        status = "REVISION_MISMATCH"
                    else:
                        extra = {"value": {"revision": entry["revision"],
                                           "body": entry["body"]}}
                        status = _OK
        elif kind == "retire":
            if _fields(event, ("kind", "namespace", "identifier")) \
                    and _token(event["namespace"]) and _token(event["identifier"]):
                if event["namespace"] not in namespaces:
                    status = "UNKNOWN_NAMESPACE"
                else:
                    key = (event["namespace"], event["identifier"])
                    entry = entries.get(key)
                    if entry is None:
                        status = "UNDEFINED"
                    elif entry["retired"]:
                        status = "RETIRED"
                    else:
                        entry["retired"] = True
                        extra = {"revision": entry["revision"]}
                        status = _OK
        step = {"status": status}
        step.update(extra)
        steps.append(step)
    return {"status": _OK, "steps": steps}


def load_vectors(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)