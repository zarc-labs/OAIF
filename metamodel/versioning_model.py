# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Provider-independent version policy review model; draft only.

Pure comparison and classification of three-component versions under review
rules: major changes break compatibility, minor changes are additive, patch
changes are editorial, and a published sequence never decreases. No provider,
toolchain or package-manager technology is assumed. Review-only proposal.

Version domain (OAIF-CL-VDM-001, OAIF-CL-VDM-002): each component is an
unsigned integer 0..65535 written with at most five digits and no leading zero.
This is the single domain every evaluator in this repository applies; the
machine-readable contract is ``idl/version-domain-v1.json``. Malformed input is
INVALID everywhere and is never coerced.
"""
import re

# Single source of truth for the version component domain. Kept module-level so
# tests/test_versioning_model.py can compare it against every other enforcing
# module without executing any of them.
MAX_COMPONENT = 65535
MAX_COMPONENT_DIGITS = 5
# Literal, not assembled from the constants above, so the accepted grammar is
# grep-visible and comparable against idl/version-domain-v1.json by source text.
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})")
MAX_SEQUENCE = 64


def parse(value):
    if type(value) is not str or VERSION.fullmatch(value) is None:
        return None
    parts = tuple(int(part) for part in value.split("."))
    return parts if all(part <= MAX_COMPONENT for part in parts) else None


def compare(before, after):
    left, right = parse(before), parse(after)
    if left is None or right is None:
        return "INVALID"
    if left == right:
        return "EQUAL"
    return "LESS" if left < right else "GREATER"


def classify(before, after):
    left, right = parse(before), parse(after)
    if left is None or right is None:
        return "INVALID"
    if left == right:
        return "UNCHANGED"
    if right < left:
        return "NON_MONOTONIC"
    if right[0] > left[0]:
        return "BREAKING_MAJOR"
    if right[1] > left[1]:
        return "COMPATIBLE_MINOR"
    return "COMPATIBLE_PATCH"


def compatible(before, after):
    left, right = parse(before), parse(after)
    if left is None or right is None:
        return "INVALID"
    if left[0] != right[0]:
        return "INCOMPATIBLE"
    return "COMPATIBLE" if right >= left else "INCOMPATIBLE"


def admit_sequence(versions):
    if type(versions) is not list or len(versions) > MAX_SEQUENCE:
        return {"status": "INVALID"}
    parsed = []
    for value in versions:
        item = parse(value)
        if item is None:
            return {"status": "INVALID"}
        parsed.append(item)
    for index in range(1, len(parsed)):
        if parsed[index] < parsed[index - 1]:
            return {"status": "NON_MONOTONIC", "index": index}
    return {"status": "OK"}