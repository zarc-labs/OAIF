# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only observation envelope extension for provenance chains, restart
annotations and clock uncertainty annotation (Programme D track observation-stream).

Draft, non-normative, review proposal only. Python mirror of
``conformance/observation_extensions.mjs``. Extends the identity and clock
semantics of draft.oaif.observation-envelope/1 without editing it: adds a
required provenance chain and an optional restart annotation. This is not an
authentication, trust or durability claim; digests are syntactic only and no
expected-pin comparison is made. Physical clock accuracy remains
target-specific qualification and is out of scope here.
"""
import math
import re

CONTRACT = "draft.oaif.observation-envelope-extension/1"
REVISION = "1.0.0"
MAX = 2**53 - 1
VALUE_MAX = 1_000_000
CHAIN_MAX = 16

REQUIRED = ("contract", "revision", "producer", "stream", "quantity", "build",
            "configuration", "epoch", "clock_domain", "sequence", "clock",
            "status", "unit", "provenance")
OPTIONAL = ("restart", "value_ppm")
IDENTITY = ("producer", "stream", "quantity", "build", "configuration", "epoch", "clock_domain")


def _object(value):
    return isinstance(value, dict)


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", value) is not None


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _uint(value, maximum):
    if type(value) is int:
        return 0 <= value <= maximum
    return (type(value) is float and math.isfinite(value)
            and value.is_integer() and 0 <= value <= maximum)


def _exact(value, fields):
    return _object(value) and set(value) == set(fields)


def _refuse(outcome):
    return {"status": "REFUSED", "outcome": outcome}


def _valid_clock(clock):
    if not _object(clock):
        return False
    quality = clock.get("quality")
    if quality == "lost":
        return set(clock) == {"quality"}
    if quality == "local":
        return _exact(clock, ("quality", "timestamp_ms")) and _uint(clock["timestamp_ms"], MAX)
    if quality in ("synchronized", "holdover"):
        return (_exact(clock, ("quality", "timestamp_ms", "uncertainty_us"))
                and _uint(clock["timestamp_ms"], MAX) and _uint(clock["uncertainty_us"], MAX))
    return False


def admit(record):
    """Return admission of a parsed envelope extension record without modifying it."""
    if not _object(record):
        return _refuse("INVALID_STRUCTURE")
    keys = set(record)
    if keys - set(REQUIRED) - set(OPTIONAL):
        return _refuse("INVALID_STRUCTURE")
    if not set(REQUIRED) <= keys:
        return _refuse("INVALID_STRUCTURE")
    if record["contract"] != CONTRACT or record["revision"] != REVISION:
        return _refuse("INVALID_STRUCTURE")
    if not all(_identifier(record[key]) for key in IDENTITY):
        return _refuse("INVALID_STRUCTURE")
    if not _uint(record["sequence"], MAX) or record["unit"] != "1":
        return _refuse("INVALID_STRUCTURE")
    if record["status"] not in ("available", "unavailable"):
        return _refuse("INVALID_STRUCTURE")
    if "restart" in record:
        if not _exact(record["restart"], ("previous_epoch", "restart_id")):
            return _refuse("INVALID_STRUCTURE")
        if not all(_identifier(record["restart"][key]) for key in ("previous_epoch", "restart_id")):
            return _refuse("INVALID_STRUCTURE")
    if not _valid_clock(record["clock"]):
        return _refuse("INVALID_CLOCK_ANNOTATION")
    provenance = record["provenance"]
    if not _exact(provenance, ("producer", "configuration_sha256", "upstream")):
        return _refuse("PROVENANCE_MALFORMED")
    if not _identifier(provenance["producer"]) or not _digest(provenance["configuration_sha256"]):
        return _refuse("PROVENANCE_MALFORMED")
    upstream = provenance["upstream"]
    if not isinstance(upstream, list) or len(upstream) > CHAIN_MAX - 1:
        return _refuse("PROVENANCE_MALFORMED")
    links = [(provenance["producer"], provenance["configuration_sha256"])]
    for link in upstream:
        if not _exact(link, ("producer", "configuration_sha256")):
            return _refuse("PROVENANCE_MALFORMED")
        if not _identifier(link["producer"]) or not _digest(link["configuration_sha256"]):
            return _refuse("PROVENANCE_MALFORMED")
        links.append((link["producer"], link["configuration_sha256"]))
    if len(set(links)) != len(links):
        return _refuse("PROVENANCE_CYCLE")
    if record["status"] == "available":
        if record["clock"]["quality"] == "lost" or not _uint(record.get("value_ppm"), VALUE_MAX):
            return _refuse("INVALID_VALUE")
    elif "value_ppm" in record:
        return _refuse("INVALID_VALUE")
    if "restart" in record and record["restart"]["previous_epoch"] == record["epoch"]:
        return _refuse("RESTART_EPOCH_MISMATCH")
    return {"status": "VALID_ENVELOPE_EXTENSION"}