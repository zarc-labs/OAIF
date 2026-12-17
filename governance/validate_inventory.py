# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Consistency gate for OAIF's non-normative source inventory."""
from collections import Counter
import re

HEX40 = re.compile(r"^[0-9a-f]{40}$")
ALLOWED = {
    "PACKAGE_METADATA_CANDIDATE",
    "PUBLIC_CONTRACT_CANDIDATE",
    "API_ABI_REVIEW_CANDIDATE",
    "GENERATED_CANDIDATE",
    "REVIEW_ANCHOR",
}


def valid_digest(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def valid_path(value):
    return (isinstance(value, str) and bool(value)
            and "\\" not in value and "\x00" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")))


def validate_inventory(data):
    if not isinstance(data, dict):
        return ["inventory must be an object"]
    errors = []
    if data.get("format") != "oaif.transition-inventory.draft/1":
        errors.append("unexpected inventory format")
    if data.get("status") != "NON_NORMATIVE_REVIEW_INPUT":
        errors.append("inventory must remain non-normative")
    revisions = data.get("source_revisions", {})
    if (not isinstance(revisions, dict) or set(revisions) != {"ZARC", "ZARC-Studio"}
            or any(not valid_digest(value, HEX40) for value in revisions.values())):
        errors.append("source revisions must identify both authorized repositories with full Git commit IDs")
        revisions = {}
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        return errors + ["entries must be a non-empty list"]
    actual = Counter()
    seen = set()
    for i, row in enumerate(entries):
        prefix = f"entry {i}"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        category = row.get("category")
        if not isinstance(category, str) or category not in ALLOWED:
            errors.append(f"{prefix}: unknown category")
        else:
            actual[category] += 1
        repository = row.get("repository")
        owner = {"zarc-labs/ZARC": "ZARC", "zarc-labs/ZARC-Studio": "ZARC-Studio"}.get(repository) if isinstance(repository, str) else None
        expected_revision = revisions.get(owner)
        if expected_revision is None or row.get("revision") != expected_revision:
            errors.append(f"{prefix}: revision does not match declared source repository")
        path = row.get("path")
        if not valid_path(path) or owner is None:
            errors.append(f"{prefix}: invalid repository-relative path")
        else:
            key = (repository, path)
            if key in seen:
                errors.append(f"{prefix}: duplicate repository path")
            seen.add(key)
        if not valid_digest(row.get("git_blob"), HEX40):
            errors.append(f"{prefix}: invalid Git blob identity")
        if row.get("disposition") != "REVIEW_REQUIRED":
            errors.append(f"{prefix}: review disposition was changed without an approved decision")
        if row.get("rights_clearance") != "NOT_RECORDED":
            errors.append(f"{prefix}: rights status must not be inferred by this inventory")
        if row.get("normative_admission") is not False:
            errors.append(f"{prefix}: inventory must not admit a normative contract")
        if category == "PUBLIC_CONTRACT_CANDIDATE":
            digest = row.get("declared_sha256")
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                errors.append(f"{prefix}: public-contract candidate requires a SHA-256 pin")
        copy = row.get("studio_copy")
        if copy is not None:
            if (not isinstance(copy, dict) or not valid_digest(copy.get("git_blob"), HEX40)
                    or not valid_path(copy.get("path")) or owner != "ZARC"):
                errors.append(f"{prefix}: malformed consumer-copy identity")
            elif type(copy.get("identical")) is not bool:
                errors.append(f"{prefix}: consumer-copy identity comparison must be explicit")
            elif copy["identical"] != (copy["git_blob"] == row.get("git_blob")):
                errors.append(f"{prefix}: consumer-copy comparison contradicts blob identities")
    counts = data.get("counts")
    if (not isinstance(counts, dict) or any(type(value) is not int for value in counts.values())
            or counts != dict(actual)):
        errors.append("declared category counts do not match entries")
    return errors
