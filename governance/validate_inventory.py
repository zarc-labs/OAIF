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


def validate_inventory(data):
    errors = []
    if data.get("format") != "oaif.transition-inventory.draft/1":
        errors.append("unexpected inventory format")
    if data.get("status") != "NON_NORMATIVE_REVIEW_INPUT":
        errors.append("inventory must remain non-normative")
    revisions = data.get("source_revisions", {})
    if not revisions or any(not HEX40.fullmatch(value or "") for value in revisions.values()):
        errors.append("source revisions must be full Git commit IDs")
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        return errors + ["entries must be a non-empty list"]
    actual = Counter()
    seen = set()
    for i, row in enumerate(entries):
        prefix = f"entry {i}"
        category = row.get("category")
        actual[category] += 1
        if category not in ALLOWED:
            errors.append(f"{prefix}: unknown category")
        repository = row.get("repository")
        owner = repository.rsplit("/", 1)[-1] if isinstance(repository, str) else None
        expected_revision = revisions.get(owner)
        if expected_revision is None or row.get("revision") != expected_revision:
            errors.append(f"{prefix}: revision does not match declared source repository")
        path = row.get("path")
        if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/"):
            errors.append(f"{prefix}: invalid repository-relative path")
        else:
            key = (repository, path)
            if key in seen:
                errors.append(f"{prefix}: duplicate repository path")
            seen.add(key)
        if not HEX40.fullmatch(row.get("git_blob") or ""):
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
            if not isinstance(copy, dict) or not HEX40.fullmatch(copy.get("git_blob") or ""):
                errors.append(f"{prefix}: malformed consumer-copy identity")
            elif type(copy.get("identical")) is not bool:
                errors.append(f"{prefix}: consumer-copy identity comparison must be explicit")
    if data.get("counts") != dict(actual):
        errors.append("declared category counts do not match entries")
    return errors
