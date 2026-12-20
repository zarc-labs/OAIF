"""Offline intake of qualification evidence; this is never an approval authority.

Every field here records what somebody observed. The reference checker refuses
contradictions between those records and never turns one into a claim of
certification, accreditation, compliance, independent review, approval,
acceptance, release eligibility or platform support (specification/assurance.md).
"""
import hashlib
import os
import re
import sys
from pathlib import Path
import stat
from datetime import datetime, timezone
from typing import Any

from . import __version__
from .catalog import entries
from .contract import InvalidContract, check_tree, data_path, digest, fail, load, structural
from .payload import PIN_FIELDS, resolve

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
# A declared digest is only evidence once its bytes have been supplied, hashed and
# re-derived in the same assessment (specification/assurance.md:17).
RESOLVED = "RESOLVED"
UNCORROBORATED = "UNCORROBORATED"
# specification/assurance.md:17 mandates that evidence identify each of these.
# The reference checker records none of them, so a fresh template reports them
# unrecorded and stays blocked instead of implying a measurement that never happened.
IDENTITY_FIELDS = (
    "producer", "consumer", "platform", "compiler_build", "transport",
    "configuration", "test_version", "binding_hashes",
)
MAX_EVIDENCE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
REQUIREMENTS_FILE = "specification/requirements.md"
OBLIGATION_RX = re.compile(r"^\|\s*(OAIF2-[0-9]{3})\s*\|", re.M)
STAMP_RX = re.compile(
    r"^([0-9]{4})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])[Tt]"
    r"([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9]|60)(?:\.[0-9]{1,6})?"
    r"([Zz]|[+-]([01][0-9]|2[0-3]):[0-5][0-9])\Z")
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

# Static typing boundary (OAIF-QA-013), and the one limit on it.
#
# Every definition in this module is annotated and checked by
# ``.github/workflows/verify-typing.yml``. The ``type: ignore`` lines below share a single cause:
# ``contract.fail`` is declared ``-> None`` although its body only ever raises, so calling it proves
# nothing to the checker and the value a guard just rejected is still in the type. The precise
# correction is ``fail(...) -> NoReturn`` in ``oaif/contract.py``, which this lane must not edit (the
# QA-002 lane owns it). A second, smaller cause is ``catalog.entries``, untyped and owned by QA-007.
# Each suppression is annotated with which of the two it belongs to; none hides a hard annotation.


def stamp(value: Any, where: str) -> bool:
    """True when a calendar-valid RFC 3339 instant is recorded; absent evidence stays absent."""
    if value == NOT_RECORDED:
        return False
    match = STAMP_RX.match(value) if isinstance(value, str) else None
    if not match:
        fail(where, "expected an RFC 3339 date-time or NOT_RECORDED")
    # The guard above diverges into ``fail``, which the checker reads as returning; see the note.
    year, month, day = int(match[1]), int(match[2]), int(match[3])  # type: ignore[index]
    leap = month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    if day > MONTH_DAYS[month - 1] + (1 if leap else 0):
        fail(where, "timestamp calendar day is out of range")
    if match[6] == "60":  # type: ignore[index]
        # RFC 3339 §5.6 admits a second value of 60 only as the final second of a UTC day, so the
        # recorded offset must be applied before the rule is read: 23:59:60+01:00 is 22:59:60 UTC
        # and 00:59:60+01:00 is 23:59:60 UTC on the previous day. Which calendar days actually
        # carried a leap second is a table this checker does not consult.
        hour, minute, offset = int(match[4]), int(match[5]), 0  # type: ignore[index]
        designator = match[7]  # type: ignore[index]
        if designator not in ("Z", "z"):
            sign = -1 if designator[0] == "-" else 1
            offset = sign * (int(designator[1:3]) * 60 + int(designator[4:6]))
        if divmod(hour * 60 + minute - offset, 1440)[1] != 23 * 60 + 59:
            fail(where, "a leap second is only admissible as the final second of a UTC day")
    return True


def parse_instant(value: Any, *, where: str, leap_second: str = "refuse") -> datetime:
    """The one RFC 3339 instant grammar, shared so qualification and interop cannot disagree.

    Audit PYP-10: these two modules used to parse an instant with separate grammars, so one
    could accept a string the other refused. The grammar here is the strict qualification form
    with the fraction capped at the six digits both comparisons retain. ``leap_second`` makes
    the policy for a recorded second of 60 explicit instead of an accident of two
    implementations: ``refuse`` rejects it, because a datetime cannot represent a leap second
    and interop compares validity intervals against a real instant, while ``floor`` compares it
    as the second it annotates, which qualification evidence timestamps may legitimately carry
    (RFC 3339 section 5.6; stamp() has already confirmed it is the final second of a UTC day).
    Returns a UTC-aware datetime.
    """
    match = STAMP_RX.match(value) if isinstance(value, str) else None
    if match is None:
        fail(where, "expected an instant of the form YYYY-MM-DDThh:mm:ss[.ffffff] carrying "
                    "a UTC designator or a numeric offset")
    if match[6] == "60":  # type: ignore[index]
        if leap_second == "refuse":
            fail(where, "not a real instant")
        # The strict grammar admits 60 only in the seconds field, so this is that field.
        value = value.replace(":60", ":59", 1)
    try:
        moment = (datetime.fromisoformat(value[:-1] + "+00:00") if value[-1] in "Zz"
                  else datetime.fromisoformat(value))
    except ValueError:
        fail(where, "not a real instant")
    return moment.astimezone(timezone.utc)


def civil_days(year: int, month: int, day: int) -> int:
    """Days since 1970-01-01 for a proleptic Gregorian date, without a host clock."""
    year -= month <= 2
    era = (year if year >= 0 else year - 399) // 400
    year_of_era = year - era * 400
    day_of_year = (153 * (month + (-3 if month > 2 else 9)) + 2) // 5 + day - 1
    day_of_era = year_of_era * 365 + year_of_era // 4 - year_of_era // 100 + day_of_year
    return era * 146097 + day_of_era - 719468


def instant(value: str) -> int:
    """Comparable seconds for an already-validated RFC 3339 instant."""
    match = STAMP_RX.match(value)
    if match is None:
        fail("qualification", "expected an RFC 3339 date-time")
    zone = match[7]  # type: ignore[index]
    if zone in ("Z", "z"):
        offset = 0
    else:
        sign = -1 if zone[0] == "-" else 1
        offset = sign * (int(zone[1:3]) * 3600 + int(zone[4:6]) * 60)
    # A recorded leap second compares as the second it annotates; the intake states no
    # claim about the length of the day.
    return (civil_days(int(match[1]), int(match[2]), int(match[3])) * 86400  # type: ignore[index]
            + int(match[4]) * 3600 + int(match[5]) * 60 + min(int(match[6]), 59) - offset)  # type: ignore[index]


def obligations() -> set[str]:
    """The obligation identifiers this repository actually defines, read from the table."""
    return set(OBLIGATION_RX.findall(data_path(REQUIREMENTS_FILE).read_text(encoding="utf-8")))


def authorised(value: dict[str, Any], where: str, artifacts: dict[str, Any],
               verified: list[str], approver: dict[str, Any]) -> bool:
    """True only when cited, verified bytes from an independent human authorise non-applicability.

    A NOT_APPLICABLE identity is a claim about the evidence, not a measurement of it, so
    it buys nothing unless somebody outside the record authorises it in bytes the report
    declares and this run verified. An authorisation naming an undeclared artifact, or
    resting on a self-recorded or AI-authored approver, is refused outright.
    """
    token = value.get("waiver")
    if token is None:
        return False
    if token not in artifacts:
        fail(f"{where}.waiver", "a not-applicable claim cites an artifact the report never declares")
    if approver["basis"] != "INDEPENDENT_HUMAN":
        fail(f"{where}.waiver", "only an independent human approver can authorise a not-applicable identity")
    return token in verified


def identified(value: dict[str, Any], where: str, waiver: bool) -> bool:
    """True when a mandated identity is recorded, or its non-applicability is authorised.

    specification/assurance.md:17 requires evidence that identifies the platform,
    compiler/build, transport and the rest; free text beside a NOT_APPLICABLE flag does
    not identify anything, so it is counted as unrecorded unless an independent human
    authorised it (see authorised).
    """
    state = value["state"]
    if state == NOT_RECORDED:
        return False
    if state == NOT_APPLICABLE:
        for key in ("name", "version", "sha256"):
            if value.get(key) is not None:
                fail(f"{where}.{key}", "a not-applicable identity cannot also record a value")
        return waiver
    for key in ("name", "version"):
        if value.get(key) == NOT_RECORDED:
            fail(f"{where}.{key}", "recorded identity cannot hold the NOT_RECORDED sentinel")
    return True


def observed(value: Any, where: str) -> Any:
    if value == NOT_RECORDED:
        fail(where, "unrecorded placeholder cannot stand in for an identified value")
    return value


def template(target: str) -> dict[str, Any]:
    entry = next((e for e in entries() if e["id"] == target), None)
    if entry is None:
        fail("qualification", "unknown technology target")
    return {
        "format": f"oaif.qualification-report/{__version__}",
        "catalog_sha256": digest(load(data_path("bindings/catalog.json"))),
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
        # ``entries`` is untyped in the QA-007 lane's file, so the guard above cannot prune None.
        "scope": entry["scope"],  # type: ignore[index]
        "environment": None,
        "next_action": entry["qualification"],  # type: ignore[index]
        "campaigns": {
            name: {"state": "NOT_RUN", "description": "Evidence required",
                   "artifacts": [], "results": []}
            for name in CAMPAIGNS
        },
        "artifacts": {},
        "timestamps": {"evidence_collected": NOT_RECORDED, "record_asserted": NOT_RECORDED},
        # No retention disposition and no trace target is invented for a fresh report;
        # specification/assurance.md:14-15 requires both and the intake reports them as
        # unrecorded rather than letting an empty record imply either.
        "retention": {"state": NOT_RECORDED},
        "trace": {"state": NOT_RECORDED, "items": []},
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


# The ``OSError`` arm ends in ``fail``, which the checker reads as returning, so the fall-through it
# infers is the same ``contract.fail`` artifact as everywhere else in this file. The declared type is
# the true contract -- a dict or a raise -- rather than a widening that would advertise ``None`` as
# an outcome the intake can actually report.
def file_identity(path: str | Path) -> dict[str, Any]:  # type: ignore[return]
    # Explicit caller-supplied files only; never resolve paths from a report.
    # Reject pipes/devices and links before reading, and recheck the descriptor.
    # OAIF-QA-006: this guard is the whole platform boundary of the intake, so the refusal
    # names the missing capability, the detected host and the remedy. It stays a raise: a
    # host without no-follow opens is turned away, never served by a weaker read.
    missing = tuple("os." + flag for flag in ("O_NONBLOCK", "O_NOFOLLOW") if not hasattr(os, flag))
    if missing:
        fail("qualification",
             f"secure artifact intake requires {' and '.join(missing)} (no-follow secure open), "
             f"absent on host platform {sys.platform}; the supported-platform matrix in "
             f"governance/design-freeze.md is the boundary record, and a host joins it as "
             f"measured only through passing intake assurance tests, so run intake on an "
             f"admitted host or record no evidence here")
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            fail("qualification", "only non-symlink regular artifacts allowed")
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_EVIDENCE_BYTES:
                fail("qualification", "invalid artifact type or size")
            h = hashlib.sha256()
            count = 0
            while chunk := stream.read(1024 * 1024):
                count += len(chunk)
                if count > MAX_EVIDENCE_BYTES:
                    fail("qualification", "artifact exceeds size limit")
                h.update(chunk)
            after = os.fstat(stream.fileno())
            if count != info.st_size or after.st_mtime_ns != info.st_mtime_ns:
                fail("qualification", "artifact changed during reading")
            return {"sha256": h.hexdigest(), "size": count}
    except OSError as exc:
        fail("qualification", f"artifact not readable: {exc.strerror}")


def contract_pin_state(report: dict[str, Any], verified: list[str],
                       supplied: dict[str, str | Path]) -> str:
    """RESOLVED only when the pinned contract's own bytes were verified and re-derived.

    The report's catalog pin is checked against the live catalog; the contract pin used
    to be checked against nothing, so an obviously fabricated digest satisfied it. Here a
    pin is corroborated by enumerating the contract bytes as an artifact: the artifact must
    be declared, must be supplied and hashed in this run, and must validate as a contract
    whose identity fields and canonical digest equal the pin. Absent bytes the pin stays
    UNCORROBORATED and is reported as unresolved evidence; disagreeing bytes are refused.
    """
    declared = report["contract"]
    if declared is None:
        return NOT_RECORDED
    token = declared.get("artifact")
    if token is None:
        return UNCORROBORATED
    if token not in report["artifacts"]:
        fail("contract.artifact", "a contract pin cites an artifact the report never declares")
    if token not in verified:
        return UNCORROBORATED
    # The bytes already matched the declared artifact digest when they were verified
    # above; re-reading them resolves identity, and a symlink or device path was refused
    # by file_identity before that hash was taken.
    try:
        resolve({key: declared[key] for key in PIN_FIELDS}, load(supplied[token]))
    except InvalidContract as exc:
        fail("contract.sha256", f"the contract pin is not the contract it cites: {exc}")
    return RESOLVED


def unresolved_binding_hashes(report: dict[str, Any], verified: list[str]) -> list[str]:
    """Each declared binding hash must cite the artifact bytes that carry it."""
    unresolved = []
    for entry in report["binding_hashes"]["entries"]:
        where = f"binding_hashes.{entry['binding_id']}"
        observed(entry["binding_id"], "binding_hashes.entries.binding_id")
        token = entry.get("artifact")
        if token is None:
            fail(f"{where}.artifact", "a declared binding hash must cite the artifact holding its bytes")
        if token not in report["artifacts"]:
            fail(f"{where}.artifact", "a declared binding hash cites an artifact the report never declares")
        if entry["sha256"] != report["artifacts"][token]["sha256"]:
            fail(f"{where}.sha256", "a declared binding hash disagrees with the artifact bytes it cites")
        if token not in verified:
            unresolved.append(f"{where}.sha256")
    return unresolved


def retention_state(report: dict[str, Any]) -> str:
    """Report the recorded retention disposition and refuse a self-contradicting one.

    specification/assurance.md:15 requires provenance, scope and rollback for a release;
    the releasing authority holds those, this intake holds the bytes it was given. What the
    intake can enforce is that a recorded retention names a basis, a locator and an
    explicit horizon that cannot precede the evidence it retains.
    """
    retention = report["retention"]
    if retention["state"] != RECORDED:
        return NOT_RECORDED
    observed(retention["basis"], "retention.basis")
    observed(retention["locator"], "retention.locator")
    until = retention["until"]
    if until == NOT_RECORDED:
        fail("retention.until", "a recorded retention needs an explicit horizon")
    stamp(until, "retention.until")
    collected = report["timestamps"]["evidence_collected"]
    if collected != NOT_RECORDED and instant(until) < instant(collected):
        fail("retention.until", "the retention horizon precedes the evidence it retains")
    return RECORDED


def trace_state(report: dict[str, Any], artifacts: dict[str, Any],
                verified: list[str]) -> tuple[str, list[str]]:
    """Report the recorded trace and refuse a trace that invents an obligation or a reviewer."""
    trace = report["trace"]
    if trace["state"] != RECORDED:
        return NOT_RECORDED, []
    if report["approver"]["basis"] != "INDEPENDENT_HUMAN":
        fail("trace.state", "a recorded trace claims an independent assessment no independent approver supports")
    defined = obligations()
    gaps = []
    for item in trace["items"]:
        token = item["obligation"]
        if token not in defined:
            fail(f"trace.{token}", "the trace cites an obligation this repository does not define")
        cited = item["artifact"]
        if cited is None:
            gaps.append(f"trace.{token}")
            continue
        if cited not in artifacts:
            fail(f"trace.{token}.artifact", "the trace cites an artifact the report never declares")
        if cited not in verified:
            gaps.append(f"trace.{token}")
    return RECORDED, gaps


def assess(report: dict[str, Any], supplied: dict[str, str | Path] | None = None) -> dict[str, Any]:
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
    approver = report["approver"]
    basis = approver["basis"]
    not_applicable = []
    authorised_not_applicable = []
    for key in IDENTITY_FIELDS:
        value = report[key]
        waiver = authorised(value, key, artifacts, verified, approver)
        if value["state"] == NOT_APPLICABLE:
            not_applicable.append(key)
            if waiver:
                authorised_not_applicable.append(key)
        if not identified(value, key, waiver):
            unrecorded.append(key)
    attested = [n for n in ("producer", "consumer")
                if report[n]["state"] == RECORDED and report[n]["self_attested"]]
    for key in ("evidence_collected", "record_asserted"):
        if not stamp(report["timestamps"][key], f"timestamps.{key}"):
            unrecorded.append("timestamps." + key)
    # Both moments are recorded, so an assertion dated before its own evidence is a
    # contradiction in the record rather than a gap to be listed.
    collected, asserted = report["timestamps"]["evidence_collected"], report["timestamps"]["record_asserted"]
    if collected != NOT_RECORDED and asserted != NOT_RECORDED and instant(asserted) < instant(collected):
        fail("timestamps.record_asserted", "a record cannot be asserted before the evidence it cites")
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
    pin_state = contract_pin_state(report, verified, supplied)
    unresolved = unresolved_binding_hashes(report, verified)
    if pin_state == UNCORROBORATED:
        unresolved.append("contract.sha256")
    trace, trace_gaps = trace_state(report, artifacts, verified)
    retention = retention_state(report)
    identities = [k for k in ("target_version", "contract", "implementation", "environment") if report[k] is None]
    unrecorded = sorted(set(unrecorded) | set(unresolved) | set(trace_gaps))
    status = "EVIDENCE_PRESENT_REVIEW_REQUIRED" if not (
        missing or incomplete or identities or unrecorded) else "BLOCKED"
    return {
        "target_id": report["target_id"], "report_sha256": digest(report),
        "status": status, "verified_artifact_ids": verified, "missing_artifact_ids": missing,
        "incomplete_campaigns": sorted(incomplete), "missing_identity_fields": identities,
        "missing_evidence_fields": unrecorded, "not_run_campaigns": sorted(skipped),
        "self_attested_identities": sorted(attested), "approver_basis": basis,
        "contract_pin_state": pin_state, "unresolved_evidence": sorted(set(unresolved)),
        "not_applicable_fields": sorted(not_applicable),
        "authorised_not_applicable": sorted(authorised_not_applicable),
        "retention_state": retention, "trace_state": trace,
        "approval": "NOT_ASSESSED", "release_eligibility": "BLOCKED",
    }
