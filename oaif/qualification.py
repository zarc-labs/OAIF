"""Offline intake of qualification evidence; this is never an approval authority.

Every field here records what somebody observed. The reference checker refuses
contradictions between those records and never turns one into a claim of
certification, accreditation, compliance, independent review, approval,
acceptance, release eligibility or platform support (specification/assurance.md).
"""
import hashlib
import os
import re
import stat

from .catalog import entries
from .contract import ROOT, check_tree, digest, fail, load, structural

CAMPAIGNS = (
    "edition_and_rights", "native_implementations", "data_semantics",
    "interaction_behavior", "negative_and_evolution", "timing_and_resources",
    "trust_and_safety", "deployment_and_devices", "independent_review",
)
# specification/assurance.md:41 requires planned, measured and not run to stay
# distinguishable; PASS and FAIL are the only executed-and-observed states.
CAMPAIGN_STATES = ("PASS", "FAIL", "NOT_RUN", "PLANNED")
EXECUTED_STATES = ("PASS", "FAIL")
PENDING_STATES = ("NOT_RUN", "PLANNED")
RECORDED = "RECORDED"
NOT_RECORDED = "NOT_RECORDED"
NOT_APPLICABLE = "NOT_APPLICABLE"
# specification/assurance.md:17 mandates that evidence identify each of these.
# The reference checker records none of them, so a fresh template reports them
# unrecorded and stays blocked instead of implying a measurement that never happened.
IDENTITY_FIELDS = (
    "producer", "consumer", "platform", "compiler_build", "transport",
    "configuration", "test_version", "binding_hashes",
)
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
STAMP_RX = re.compile(
    r"^([0-9]{4})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])[Tt]"
    r"([01][0-9]|2[0-3]):[0-5][0-9]:([0-5][0-9]|60)(?:\.[0-9]+)?"
    r"([Zz]|[+-]([01][0-9]|2[0-3]):[0-5][0-9])\Z")
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def stamp(value, where):
    """True when a real RFC 3339 instant is recorded; absent evidence stays absent."""
    if value == NOT_RECORDED:
        return False
    match = STAMP_RX.match(value) if isinstance(value, str) else None
    if not match:
        fail(where, "expected an RFC 3339 date-time or NOT_RECORDED")
    year, month, day = int(match[1]), int(match[2]), int(match[3])
    leap = month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    if day > MONTH_DAYS[month - 1] + (1 if leap else 0):
        fail(where, "timestamp calendar day is out of range")
    return True


def identified(value, where):
    """True when a mandated identity is recorded, or explicitly not applicable."""
    if value["state"] == NOT_RECORDED:
        return False
    for key in ("name", "version"):
        if value.get(key) == NOT_RECORDED:
            fail(f"{where}.{key}", "recorded identity cannot hold the NOT_RECORDED sentinel")
    return True


def observed(value, where):
    if value == NOT_RECORDED:
        fail(where, "unrecorded placeholder cannot stand in for an identified value")
    return value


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
        "producer": {"state": NOT_RECORDED, "kind": NOT_RECORDED},
        "consumer": {"state": NOT_RECORDED, "kind": NOT_RECORDED},
        "platform": {"state": NOT_RECORDED},
        "compiler_build": {"state": NOT_RECORDED},
        "transport": {"state": NOT_RECORDED},
        "configuration": {"state": NOT_RECORDED},
        "test_version": {"state": NOT_RECORDED},
        "binding_hashes": {"state": NOT_RECORDED, "entries": []},
        "scope": entry["scope"],
        "environment": None,
        "next_action": entry["qualification"],
        "campaigns": {
            name: {"state": "NOT_RUN", "description": "Evidence required",
                   "artifacts": [], "results": []}
            for name in CAMPAIGNS
        },
        "artifacts": {},
        "timestamps": {"evidence_collected": NOT_RECORDED, "record_asserted": NOT_RECORDED},
        "failures": [],
        # Nothing has run yet, so every campaign is enumerated as a not-run check
        # rather than left implied.
        "not_run_checks": [
            {"campaign": name, "check": name, "reason": "No evidence recorded for this campaign"}
            for name in CAMPAIGNS
        ],
        # No signature, reviewer or approval moment is invented for a fresh report.
        "approver": {
            "identity": NOT_RECORDED, "role": NOT_RECORDED, "basis": "NOT_RECORDED",
            "authorization": "NOT_GRANTED", "timestamp": NOT_RECORDED, "statement_artifact": None,
        },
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
    campaigns = report["campaigns"]
    referenced = {ref for c in campaigns.values() for ref in c["artifacts"]}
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
    # A check that did not run is enumerated, never implied by absence.
    skipped = set()
    for item in report["not_run_checks"]:
        observed(item["check"], "not_run_checks.check")
        observed(item["reason"], "not_run_checks.reason")
        if campaigns[item["campaign"]]["state"] not in PENDING_STATES:
            fail("qualification", f"{item['campaign']}: a not-run check cannot cite an executed campaign")
        skipped.add(item["campaign"])
    incomplete = []
    unrecorded = []
    failed = set()
    for item in report["failures"]:
        name = item["campaign"]
        observed(item["check"], "failures.check")
        observed(item["detail"], "failures.detail")
        if campaigns[name]["state"] != "FAIL":
            fail("qualification", f"{name}: a recorded failure requires a failed campaign")
        if item["artifact"] is not None and item["artifact"] not in artifacts:
            fail("qualification", f"{name}: failure artifact is not declared")
        if not stamp(item["observed_at"], f"failures.{name}.observed_at"):
            unrecorded.append(f"failures.{name}.observed_at")
        failed.add(name)
    for name, campaign in campaigns.items():
        state = campaign["state"]
        observed(campaign["description"], f"campaigns.{name}.description")
        if state != "PASS":
            incomplete.append(name)
        if state in PENDING_STATES and name not in skipped:
            fail("qualification", f"{name}: unenumerated " + ("planned" if state == "PLANNED" else "not-run") + " check")
        if state in PENDING_STATES and campaign["results"]:
            fail("qualification", f"{name}: an unexecuted campaign cannot carry measured results")
        if state == "FAIL" and name not in failed:
            fail("qualification", f"{name}: a failed campaign needs an enumerated failure record")
        for result in campaign["results"]:
            for key in ("metric", "value", "unit"):
                observed(result[key], f"campaigns.{name}.results.{key}")
            # specification/assurance.md:17 requires timestamps alongside measured results.
            if state in EXECUTED_STATES and not stamp(result["observed_at"],
                                                      f"campaigns.{name}.results.observed_at"):
                unrecorded.append(f"campaigns.{name}.results.observed_at")
    unrecorded += [k for k in IDENTITY_FIELDS if not identified(report[k], k)]
    for entry in report["binding_hashes"]["entries"]:
        observed(entry["binding_id"], "binding_hashes.entries.binding_id")
    attested = [n for n in ("producer", "consumer")
                if report[n]["state"] == RECORDED and report[n]["self_attested"]]
    for key in ("evidence_collected", "record_asserted"):
        if not stamp(report["timestamps"][key], f"timestamps.{key}"):
            unrecorded.append("timestamps." + key)
    approver = report["approver"]
    basis = approver["basis"]
    if basis != NOT_RECORDED:
        observed(approver["identity"], "approver.identity")
        observed(approver["role"], "approver.role")
        for name in ("producer", "consumer"):
            if report[name]["state"] == RECORDED and report[name]["name"] == approver["identity"]:
                fail("qualification", f"approver cannot be the report's own {name}")
        if approver["statement_artifact"] is not None and approver["statement_artifact"] not in artifacts:
            fail("qualification", "approver statement artifact is not declared")
        if basis == "INDEPENDENT_HUMAN" and not stamp(approver["timestamp"], "approver.timestamp"):
            fail("qualification", "an independent human approval needs a recorded moment")
    if basis == NOT_RECORDED or approver["timestamp"] == NOT_RECORDED:
        unrecorded.append("approver")
    if campaigns["independent_review"]["state"] == "PASS" and basis != "INDEPENDENT_HUMAN":
        fail("qualification", "independent review cannot pass without a named independent human approver")
    identities = [k for k in ("target_version", "contract", "implementation", "environment") if report[k] is None]
    unrecorded = sorted(set(unrecorded))
    status = "EVIDENCE_PRESENT_REVIEW_REQUIRED" if not (
        missing or incomplete or identities or unrecorded) else "BLOCKED"
    return {
        "target_id": report["target_id"], "report_sha256": digest(report),
        "status": status, "verified_artifact_ids": verified, "missing_artifact_ids": missing,
        "incomplete_campaigns": sorted(incomplete), "missing_identity_fields": identities,
        "missing_evidence_fields": unrecorded, "not_run_campaigns": sorted(skipped),
        "self_attested_identities": sorted(attested), "approver_basis": basis,
        "approval": "NOT_ASSESSED", "release_eligibility": "BLOCKED",
    }
