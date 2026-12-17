# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Restricted deterministic JSON representation for observation envelopes."""
import json
from conformance.envelope import admit

MAX_BYTES = 4096


def normalize(value):
    if isinstance(value, dict):
        return {key: normalize(child) for key, child in value.items()}
    if type(value) is float:
        return int(value)
    return value


def encode(record):
    if not admit(record):
        raise ValueError("invalid envelope")
    raw = json.dumps(normalize(record), sort_keys=True, separators=(",",":"),
                     ensure_ascii=True, allow_nan=False).encode("ascii")
    if len(raw) > MAX_BYTES:
        raise ValueError("envelope exceeds size limit")
    return raw


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate member")
        result[key] = value
    return result


def decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid representation size")
    try:
        record = json.loads(raw.decode("ascii"), object_pairs_hook=unique)
        if encode(record) != raw:
            raise ValueError("noncanonical envelope")
    except (UnicodeError, RecursionError, OverflowError, TypeError) as error:
        raise ValueError("invalid envelope encoding") from error
    return record
