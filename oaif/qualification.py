"""Offline intake of qualification evidence; this is never an approval authority."""
import hashlib
import os
import stat

from .catalog import entries
from .contract import ROOT, check_tree, digest, fail, load, structural

CAMPAIGNS = (
    "edition_and_rights", "native_implementations", "data_semantics",
    "interaction_behavior", "negative_and_evolution", "timing_and_resources",
    "trust_and_safety", "deployment_and_devices", "independent_review",
)
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024


def template(target):
    entry = next((e for e in entries() if e["id"] == target), None)
    if entry is None:
        fail("qualification", "unknown technology target")
    return {
        "format": "oaif.qualification-report/2.0.0",
        "catalog_sha256": digest(load(ROOT / "bindings/catalog.json")),
        "target_id": target,
        "target_version": None,
        "contract": None,
        "implementation": None,
        "scope": entry["scope"],
        "environment": None,
        "next_action": entry["qualification"],
        "campaigns": {
            name: {"state": "NOT_RUN", "description": "Evidence required", "artifacts": []}
            for name in CAMPAIGNS
        },
        "artifacts": {},
    }


def file_identity(path):
    # Explicit caller-supplied files only; never resolve paths from a report.
    # Reject pipes/devices and links before reading, and recheck the descriptor.
    if not all(hasattr(os, flag) for flag in ("O_NONBLOCK", "O_NOFOLLOW")):
        fail("qualification", "secure artifact intake requires platform no-follow support")
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            fail("qualification", "only non-symlink regular artifacts allowed")
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ARTIFACT_BYTES:
                fail("qualification", "invalid artifact type or size")
            h = hashlib.sha256()
            count = 0
            while chunk := stream.read(1024 * 1024):
                count += len(chunk)
                if count > MAX_ARTIFACT_BYTES:
                    fail("qualification", "artifact exceeds size limit")
                h.update(chunk)
            after = os.fstat(stream.fileno())
            if count != info.st_size or after.st_mtime_ns != info.st_mtime_ns:
                fail("qualification", "artifact changed during reading")
            return {"sha256": h.hexdigest(), "size": count}
    except OSError as exc:
        fail("qualification", f"artifact not readable: {exc.strerror}")


def assess(report, supplied=None):
    check_tree(report)
    structural(report, "qualification.schema.json")
    expected = template(report["target_id"])
    if report["catalog_sha256"] != expected["catalog_sha256"]:
        fail("qualification", "report refers to a different catalog")
    if report["next_action"] != expected["next_action"]:
        fail("qualification", "catalog action does not match")
    supplied = supplied or {}
    artifacts = report["artifacts"]
    referenced = {ref for c in report["campaigns"].values() for ref in c["artifacts"]}
    if referenced != set(artifacts) or set(supplied) - set(artifacts):
        fail("qualification", "artifact declarations, references or input IDs do not match")
    if sum(a["size"] for a in artifacts.values()) > MAX_TOTAL_BYTES:
        fail("qualification", "total artifact size exceeds limit")
    verified = []
    for key, path in sorted(supplied.items()):
        if file_identity(path) != artifacts[key]:
            fail("qualification", "artifact identity mismatch")
        verified.append(key)
    missing = sorted(set(artifacts) - set(verified))
    incomplete = sorted(k for k, c in report["campaigns"].items() if c["state"] != "PASS")
    identities = [k for k in ("target_version", "contract", "implementation", "environment") if report[k] is None]
    status = "EVIDENCE_PRESENT_REVIEW_REQUIRED" if not (missing or incomplete or identities) else "BLOCKED"
    return {
        "target_id": report["target_id"], "report_sha256": digest(report),
        "status": status, "verified_artifact_ids": verified, "missing_artifact_ids": missing,
        "incomplete_campaigns": incomplete, "missing_identity_fields": identities,
        "approval": "NOT_ASSESSED", "release_eligibility": "BLOCKED",
    }
