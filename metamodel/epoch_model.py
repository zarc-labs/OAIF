# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only observation stream model for epochs, restarts, sequence
continuity and clock-domain identity (Programme D track observation-stream).

Draft, non-normative, review proposal only. Python mirror of
``metamodel/epoch_model.mjs``. This module admits synthetic parsed JSON stream
documents against the declared stream header and returns explicit outcomes. It
is not a durable store, a trusted epoch allocator, a clock authority or a
physical qualification claim. Timestamps are only ever compared within one
declared clock domain; cross-domain ordering is never interpreted. Physical
clock accuracy remains target-specific qualification and is out of scope.
"""
import math
import re

CONTRACT = "draft.oaif.observation-stream/1"
REVISION = "1.0.0"
MAX = 2**53 - 1
QUALITIES = ("synchronized", "holdover", "local", "lost")

DOCUMENT_FIELDS = ("contract", "revision", "producer", "stream", "clock_domains", "first_epoch", "records")
BASE_RECORD_FIELDS = ("epoch", "sequence", "clock_domain", "quality")


def _object(value):
    return isinstance(value, dict)


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", value) is not None


def _uint(value, maximum):
    if type(value) is int:
        return 0 <= value <= maximum
    return (type(value) is float and math.isfinite(value)
            and value.is_integer() and 0 <= value <= maximum)


def _exact(value, fields):
    return _object(value) and set(value) == set(fields)


def _refuse(outcome):
    return {"status": "REFUSED", "outcome": outcome}


def _structure(document):
    if not _exact(document, DOCUMENT_FIELDS):
        return "INVALID_DOCUMENT"
    if document["contract"] != CONTRACT or document["revision"] != REVISION:
        return "INVALID_DOCUMENT"
    if not all(_identifier(document[key]) for key in ("producer", "stream", "first_epoch")):
        return "INVALID_DOCUMENT"
    clock_domains = document["clock_domains"]
    records = document["records"]
    if (not isinstance(clock_domains, list) or not clock_domains
            or not all(_identifier(value) for value in clock_domains)
            or len(set(clock_domains)) != len(clock_domains)):
        return "INVALID_DOCUMENT"
    if (not isinstance(records, list) or not records
            or not all(_object(value) for value in records)):
        return "INVALID_DOCUMENT"
    for record in records:
        keys = set(record)
        if not set(BASE_RECORD_FIELDS) <= keys:
            return "INVALID_DOCUMENT"
        if keys - set(BASE_RECORD_FIELDS) - {"timestamp_ms", "uncertainty_us", "restart"}:
            return "INVALID_DOCUMENT"
        quality = record["quality"]
        if quality not in QUALITIES:
            return "INVALID_CLOCK_ANNOTATION"
        if quality == "lost":
            if "timestamp_ms" in record or "uncertainty_us" in record:
                return "INVALID_CLOCK_ANNOTATION"
        elif quality == "local":
            if not _uint(record.get("timestamp_ms"), MAX) or "uncertainty_us" in record:
                return "INVALID_CLOCK_ANNOTATION"
        elif not _uint(record.get("timestamp_ms"), MAX) or not _uint(record.get("uncertainty_us"), MAX):
            return "INVALID_CLOCK_ANNOTATION"
        if not _identifier(record["epoch"]) or not _identifier(record["clock_domain"]):
            return "INVALID_DOCUMENT"
        if not _uint(record["sequence"], MAX):
            return "INVALID_DOCUMENT"
        if "restart" in record:
            if not _exact(record["restart"], ("previous_epoch", "restart_id")):
                return "INVALID_DOCUMENT"
            if not all(_identifier(record["restart"][key]) for key in ("previous_epoch", "restart_id")):
                return "INVALID_DOCUMENT"
    return None


def admit(document):
    """Return admission of a parsed stream document without modifying it."""
    structural = _structure(document)
    if structural is not None:
        return _refuse(structural)
    declared = set(document["clock_domains"])
    last_timestamps = {}
    retired_epochs = set()
    current_epoch = None
    last_sequence = None
    fresh_run = False
    for index, record in enumerate(document["records"]):
        if record["clock_domain"] not in declared:
            return _refuse("UNKNOWN_CLOCK_DOMAIN")
        if index == 0:
            if "restart" in record:
                return _refuse("RESTART_WITHOUT_PREDECESSOR")
            if record["epoch"] != document["first_epoch"]:
                return _refuse("FIRST_EPOCH_MISMATCH")
            current_epoch = record["epoch"]
            fresh_run = True
            last_sequence = None
        else:
            if record["epoch"] == current_epoch:
                if "restart" in record:
                    return _refuse("RESTART_SAME_EPOCH")
            else:
                if record["epoch"] in retired_epochs:
                    return _refuse("EPOCH_REGRESSION")
                if "restart" not in record:
                    return _refuse("UNANNOTATED_EPOCH_TRANSITION")
                if record["restart"]["previous_epoch"] != current_epoch:
                    return _refuse("RESTART_EPOCH_MISMATCH")
                retired_epochs.add(current_epoch)
                current_epoch = record["epoch"]
                fresh_run = True
                last_sequence = None
        if fresh_run:
            if record["sequence"] != 0:
                return _refuse("SEQUENCE_NOT_INITIAL")
            fresh_run = False
        else:
            if record["sequence"] == last_sequence:
                return _refuse("DUPLICATE_SEQUENCE_ID")
            if record["sequence"] < last_sequence:
                return _refuse("SEQUENCE_REGRESSION")
            if record["sequence"] > last_sequence + 1:
                return _refuse("SEQUENCE_GAP")
        last_sequence = record["sequence"]
        if record["quality"] != "lost":
            # Clock-domain identity: timestamps are compared only within one domain.
            previous = last_timestamps.get(record["clock_domain"])
            if previous is not None and record["timestamp_ms"] < previous:
                return _refuse("TIMESTAMP_REGRESSION")
            last_timestamps[record["clock_domain"]] = record["timestamp_ms"]
    return {"status": "ACCEPTED", "record_count": len(document["records"])}