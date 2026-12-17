# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Synthetic local publication/subscription review: bounded broker, no transport.

Mutable in-memory broker fixture: one topic log per name, one subscription
pair per (subscriber, topic), FIFO delivery, bounded total undelivered entries.
Duplicate or regressing sequence on a topic is refused. Closing a subscriber is
terminal. Acceptance means local enqueue only; no remote delivery, retry,
durable storage or exactly-once claim.
"""
import copy
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
MAX = (1 << 53) - 1


def token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def uint(value):
    return type(value) is int and 0 <= value <= MAX


def new_broker(capacity):
    if not uint(capacity) or capacity == 0:
        raise ValueError("capacity")
    return {"capacity": int(capacity), "topics": {}, "subscribers": {}}


def _pending_for(broker, subscriber):
    sub = broker["subscribers"][subscriber]
    if sub["state"] != "ACTIVE":
        return 0
    return sum(len(broker["topics"][topic]["entries"]) - position
               for topic, position in sub["topics"].items())


def subscribe(broker, topic, subscriber):
    if not token(topic) or not token(subscriber):
        return {"status": "INVALID"}
    sub = broker["subscribers"].get(subscriber)
    if sub is not None:
        if sub["state"] == "CLOSED":
            return {"status": "LIFECYCLE_VIOLATION"}
        if topic in sub["topics"]:
            return {"status": "DUPLICATE_SUBSCRIPTION"}
    log = broker["topics"].get(topic)
    if log is None:
        log = broker["topics"][topic] = {"last": None, "entries": [], "subscribers": []}
    broker["subscribers"].setdefault(subscriber, {"topics": {}, "state": "ACTIVE"})
    broker["subscribers"][subscriber]["topics"][topic] = len(log["entries"])
    log["subscribers"].append(subscriber)
    return {"status": "SUBSCRIBED"}


def publish(broker, topic, sequence, value):
    if not token(topic) or not uint(sequence) or not (uint(value) or token(value)):
        return {"status": "INVALID"}
    log = broker["topics"].get(topic)
    if log is not None and log["last"] is not None and sequence <= log["last"]:
        return {"status": "DUPLICATE_PUBLICATION"}
    delivered = sum(1 for name in (log["subscribers"] if log else [])
                    if broker["subscribers"][name]["state"] == "ACTIVE")
    if sum(_pending_for(broker, name) for name in broker["subscribers"]) + delivered > broker["capacity"]:
        return {"status": "FULL"}
    if log is None:
        log = broker["topics"][topic] = {"last": None, "entries": [], "subscribers": []}
    log["entries"].append({"sequence": int(sequence), "value": value})
    log["last"] = int(sequence)
    return {"status": "PUBLISHED"}


def poll(broker, subscriber):
    sub = broker["subscribers"].get(subscriber)
    if sub is None:
        return {"status": "UNKNOWN_SUBSCRIBER"}
    if sub["state"] == "CLOSED":
        return {"status": "SUBSCRIBER_CLOSED"}
    messages = []
    for topic, position in sub["topics"].items():
        log = broker["topics"][topic]
        messages.extend({"topic": topic, "sequence": entry["sequence"], "value": entry["value"]}
                        for entry in log["entries"][position:])
        sub["topics"][topic] = len(log["entries"])
    return {"status": "OK", "messages": messages}


def close(broker, subscriber):
    sub = broker["subscribers"].get(subscriber)
    if sub is None:
        return {"status": "UNKNOWN_SUBSCRIBER"}
    if sub["state"] == "CLOSED":
        return {"status": "LIFECYCLE_VIOLATION"}
    discarded = _pending_for(broker, subscriber)
    sub["state"] = "CLOSED"
    return {"status": "CLOSED", "discarded": discarded}


REFUSALS = {"INVALID", "DUPLICATE_SUBSCRIPTION", "LIFECYCLE_VIOLATION",
            "DUPLICATE_PUBLICATION", "FULL", "UNKNOWN_SUBSCRIBER", "SUBSCRIBER_CLOSED"}

_CALLS = {"subscribe": lambda b, a: subscribe(b, a["topic"], a["subscriber"]),
          "publish": lambda b, a: publish(b, a["topic"], a["sequence"], a["value"]),
          "poll": lambda b, a: poll(b, a["subscriber"]),
          "close": lambda b, a: close(b, a["subscriber"])}


def verify(fixture):
    """Replay broker vectors; refusals must not mutate the broker."""
    counts = {"brokers": 0, "steps": 0, "invalidInitializations": 0}
    for case in fixture.get("brokers", []):
        broker = new_broker(case["capacity"])
        for step in case["steps"]:
            before = copy.deepcopy(broker)
            call = _CALLS[step["action"]["kind"]]
            got = call(broker, step["action"])
            if got != step["expected"]:
                raise ValueError(case["id"] + ": " + str(got))
            if got["status"] in REFUSALS and broker != before:
                raise ValueError(case["id"] + ": refusal mutated broker")
            counts["steps"] += 1
        counts["brokers"] += 1
    for case in fixture.get("invalidInitializations", []):
        refused = False
        try:
            new_broker(case["capacity"])
        except ValueError:
            refused = True
        if not refused:
            raise ValueError(case["id"])
        counts["invalidInitializations"] += 1
    return counts