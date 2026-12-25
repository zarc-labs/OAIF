"""The OAIF Technology Compatibility Kit: one executable case per mission section 18 activity.

What this module is
-------------------
``governance/missions/oaif-3.0.0-global-sdv-mission.md`` section 18 names twenty conformance
activities, then demands "an extensive conformance program" and "an OAIF Technology Compatibility
Kit that independent implementers can execute without depending on OAIF's own internal
implementation as the sole oracle". ``tck/`` is that kit and this module is its runner: it reads
the case records, checks that the kit still describes the tree it ships in, executes each case's
pass side and its matched refusal side, and emits a report.

What a report may say
---------------------
The same section keeps "a strict distinction" between seven evidence rungs and ends with "Never
promote evidence automatically from one level to another." ``oaif/register.py`` holds those rungs
as ``EVIDENCE_LEVELS`` and refuses, for this repository, any rung above the third that does not
name who outside it reached it. A TCK report is built so that the same refusal is structural
rather than a rule to remember:

* ``CHECK_RUNGS`` is the first three rungs, and ``rungs_reached`` of a report MUST be a prefix of
  it. There is no field a report can place an external rung in as a claim, and ``verify_report``
  refuses one by name if it appears anyway.
* ``rungs_reached`` is not authored by hand. A case record asks for rungs, ``DISCHARGES`` records
  what each named check earns, and ``run_side`` compares that against what the check itself
  reports while running, so a case cannot hold SEMANTICALLY_VALIDATED without the semantic
  validator having run, or REFERENCE_IMPLEMENTATION_EXECUTED without an artifact or a measurement
  having come out of the other end.
* What the run cannot reach is reported too: ``rungs_unreachable`` carries the rung the case defers
  and the thing it needs, and the summary carries all four external rungs as unreachable from
  inside this tree. A case whose activity names a relation to a second implementation, a native
  target or an executing system reports ``activity_closed: false`` even when both of its sides
  behaved exactly as declared. Passing a case and closing an activity are different sentences, and
  the format keeps them apart.

Determinism
-----------
No network, no clock, no host name, no toolchain probe. Nothing here asks the machine what is
installed: an external requirement is declared by the case record and refused from the record, so
two machines with different toolchains emit the same report bytes. That is deliberate. A runner
that probed for a compiler would answer differently on a reviewer's laptop than on a CI image, and
the difference would read as a change in the specification rather than a change of host. Where an
activity genuinely needs something outside this repository, the honest output is the refusal that
names it -- never a pass, and never a silent skip. Every message a report carries is built from a
kit-relative path or a rule, never from an absolute path, so the bytes of a report do not move
when the checkout moves.

Limits of this kit
------------------
The pass side of every case is a pass of this repository's checker over a fixture this repository
authored. It shows that the rules in this tree fire on these bytes. It is not evidence that
another implementation agrees, that a binding is accurate, that a target honours a bound, or that
anybody approved anything, and no case in ``tck/cases/`` claims otherwise. ``approval`` is
``NOT_ASSESSED`` on every report and on the summary, and a record that grows a field this module
does not declare is refused rather than passed through.

Run it with ``python -m oaif.tck``.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from . import GRAMMAR_IDENTITY
from .contract import (InvalidContract, canonical, compare, data_path, digest, fail, load,
                       structural, validate, validate_binding)
from .models import native_object, plan as model_plan
from .payload import pack, pin, resolve, unpack
from .register import EVIDENCE_LEVELS, EXTERNAL_RUNGS, section_bullets, slug
from .value import numeric_value, validate_value

# The one rung ceiling a report may claim. Everything above belongs to somebody outside this
# repository: oaif/register.py refuses an unattributed claim of it in the completion register, and
# a report format that cannot even spell one is the same rule stated in the format instead of in
# prose somebody has to remember.
CHECK_RUNGS = EVIDENCE_LEVELS[:3]
KIT_DIR = "tck"
KIT_FILE = "kit.json"
CASE_DIR = "cases"
FIXTURE_DIR = "fixtures"
KIT_ID = "org.oaif.tck"
MISSION_SECTION = "governance/missions/oaif-3.0.0-global-sdv-mission.md section 18"
KIT_FORMAT = f"oaif.tck.kit/{GRAMMAR_IDENTITY}"
CASE_FORMAT = f"oaif.tck.case/{GRAMMAR_IDENTITY}"
REPORT_FORMAT = f"oaif.tck.report/{GRAMMAR_IDENTITY}"
CENSUS_FORMAT = f"oaif.tck.census/{GRAMMAR_IDENTITY}"
SUMMARY_FORMAT = f"oaif.tck.summary/{GRAMMAR_IDENTITY}"
NOT_ASSESSED = "NOT_ASSESSED"
# Closed field sets. A record format that tolerates an extra key tolerates a timestamp, then a host
# name, then a toolchain version, and the determinism claim above stops being true one useful field
# at a time; refusing the unknown key is what keeps it checkable.
KIT_FIELDS = frozenset({"format", "id", "activity_source", "activities", "cases", "ladder"})
CASE_FIELDS = frozenset({"format", "id", "activity", "activity_index", "activity_source", "check",
                         "demonstrates", "does_not_demonstrate", "difference", "expected_refusal",
                         "inputs", "rungs", "external"})
INPUT_FIELDS = frozenset({"role", "side", "path", "sha256", "encoding"})
EXTERNAL_FIELDS = frozenset({"level", "requires"})
REPORT_FIELDS = frozenset({"format", "kit", "case_id", "activity", "outcome", "observations",
                           "measurements", "rungs_reached", "rungs_unreachable", "activity_closed",
                           "approval"})
OBSERVATION_FIELDS = frozenset({"side", "role", "fixture", "verdict", "message"})
SIDES = ("pass", "refusal")
# A fixture is either handed to the strict document reader the kit exists to exercise, or kept as
# the bytes a check measures: the round-trip case is about a stored envelope, so it needs them.
ENCODINGS = ("document", "bytes")
# PASSED says both sides did what the case declared. FAILED_PASS_SIDE says the checker refused an
# input the case publishes as accepted. FORGED_PASS says the checker accepted, or refused for some
# other reason, an input the case publishes as refused -- which is the report's name for a case
# whose stated rule is not the rule in force. NOT_EXECUTED says the case named a check this runner
# does not have.
OUTCOMES = ("PASSED", "FAILED_PASS_SIDE", "FORGED_PASS", "NOT_EXECUTED")
VERDICTS = ("ACCEPTED", "REFUSED", "REFUSED_FOR_ANOTHER_REASON", "UNEXPECTED_ERROR",
            "NOT_EXECUTED")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
# The five fields a published interoperability claim carries. They are enumerated here because that
# claim is the one fixture in this kit whose purpose is to be read by somebody who did not write
# it, and a silently widened claim would stop being checkable by that reader.
CLAIM_FIELDS = frozenset({"artifact", "file_sha256", "canonical_sha256", "canonical_octets",
                          "reader"})


def kit_parts(rel: str) -> tuple[str, ...]:
    """Kit-relative POSIX segments, refusing anything that could leave the kit tree."""
    if not isinstance(rel, str) or "\\" in rel:
        fail("tck", f"{rel!r} is not a POSIX kit-relative path")
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts):
        fail(f"tck: {rel}", "a kit-relative path must be normalized and stay inside the kit tree")
    return tuple(parts)


def kit_file(rel: str, root: Path | str | None = None) -> Path:
    """One file inside the kit tree, through the resolver unless a tree under review is named.

    The default ``None`` read goes through ``contract.data_path``, so an installed package directory
    holding no content tree refuses with the absent directories named instead of handing back a path
    to a file nobody chose. A root handed in by a caller is taken as given: forging a copy of the kit
    under a temporary directory is how the tamper tests reach these refusals, and a reviewer
    comparing a kit against a candidate tree is doing the same thing deliberately.
    """
    parts = kit_parts(rel)
    if root is None:
        return data_path(KIT_DIR, *parts)
    return Path(root).joinpath(KIT_DIR, *parts)


def canonical_file_bytes(document: Any) -> bytes:
    """The stored form of a kit record: canonical JSON plus one final LF as the file delimiter.

    ``specification/core.md`` section 2 fixes the bytes and names the trailing LF as a delimiter
    outside the digest input, and ``conformance/`` uses the same shape, so a kit record is diffable
    and its file digest and its canonical digest are two different published numbers on purpose.
    """
    return canonical(document) + b"\n"


def read_fixture_bytes(rel: str, root: Path | str | None = None) -> bytes:
    """One committed fixture, as bytes and as a digest, with no parse attempted.

    A fixture is data under test, not a kit record: the malformed ones exist precisely so that the
    shipped reader refuses them, so a census step that parsed them would report the kit's own
    evidence as a defect. What the census may require of a fixture is that it is committed, pinned
    and text, and nothing about whether it is well formed.
    """
    path = kit_file(rel, root)
    if not path.is_file():
        fail("tck", f"{rel} is absent from the kit tree; the Technology Compatibility Kit is "
                    "content of this repository, so run it from a full checkout")
    return path.read_bytes()


def read_kit_document(rel: str, root: Path | str | None = None) -> dict[str, Any]:
    """A kit record, with the published bytes and the parse kept together.

    The document arrives through ``contract.load``, the one strict reader this repository ships: a
    kit record with a repeated key or an out-of-range token is refused by the same rules the kit
    itself certifies, so the register cannot quietly become ambiguous while the cases stay clean.
    ``file_sha256`` is over the stored bytes rather than over a re-canonicalisation, because the pin
    an independent implementer checks against is the pin over what is committed.
    """
    path = kit_file(rel, root)
    if not path.is_file():
        fail("tck", f"{rel} is absent from the kit tree; the Technology Compatibility Kit is "
                    "content of this repository, so run it from a full checkout")
    blob = path.read_bytes()
    try:
        document = load(path)
    except InvalidContract as exc:
        fail("tck", f"{rel}: {exc}")
    if not isinstance(document, dict):
        fail("tck", f"{rel} is not a JSON object")
    return {"path": rel, "bytes": blob, "file_sha256": hashlib.sha256(blob).hexdigest(),
            "document": document}


def fields(document: Any, allowed: frozenset[str], where: str) -> None:
    """Refuse a record that is missing a declared field or carries one nobody declared."""
    if not isinstance(document, dict):
        fail(where, "expected an object record")
    missing = sorted(allowed - set(document))
    extra = sorted(set(document) - allowed)
    if missing:
        fail(where, "missing required field(s): " + ", ".join(missing))
    if extra:
        fail(where, "unknown field(s) " + ", ".join(extra)
             + "; a kit record states only what this module declares it may state")


def kit_activities() -> list[str]:
    """The section 18 bullets, read from the mission rather than restated in this module.

    The kit's authority for what it must cover is the same text ``oaif/register.py`` derives the
    ``verification_activity`` rows from, so a bullet added to the mission widens the kit in the same
    commit, and a case covering nothing stops being a case the register can cite.
    """
    return section_bullets(18)


def check_external(document: dict[str, Any], rungs: list[str], where: str) -> list[str]:
    """A case's deferred stage: absent, or a real external rung with a real named need."""
    external = document["external"]
    if external is None:
        return []
    if not isinstance(external, dict):
        return [f"{where}: external must be null or an object"]
    try:
        fields(external, EXTERNAL_FIELDS, f"{where} external")
    except InvalidContract as exc:
        return [f"{where}: {exc}"]
    problems: list[str] = []
    level = external["level"]
    if level not in EXTERNAL_RUNGS:
        problems.append(f"{where}: external.level {level!r} is not a rung belonging outside this "
                        "repository, so the case must not defer it")
    elif level in rungs:
        problems.append(f"{where}: claims {level!r} and defers it in the same record")
    if not isinstance(external["requires"], str) or not external["requires"].strip():
        problems.append(f"{where}: a deferred stage must name the thing it requires")
    return problems


def check_case(document: Any, authority: list[str], where: str) -> list[str]:
    """Every rule a case record must satisfy, returned as a problem list instead of one exception.

    Reporting rather than aborting is the point: a reviewer needs the whole list of what drifted,
    not whichever item the reader happened to reach first.
    """
    problems: list[str] = []
    try:
        fields(document, CASE_FIELDS, where)
    except InvalidContract as exc:
        return [f"{where}: {exc}"]
    if document["format"] != CASE_FORMAT:
        problems.append(f"{where}: format is {document['format']!r}, not {CASE_FORMAT!r}")
    activity, index = document["activity"], document["activity_index"]
    if not isinstance(index, int) or isinstance(index, bool) or not 1 <= index <= len(authority):
        problems.append(f"{where}: activity_index {index!r} names no section 18 bullet")
        return problems
    if authority[index - 1] != activity:
        problems.append(f"{where}: activity {activity!r} is not section 18 bullet {index} "
                        f"({authority[index - 1]!r})")
    if document["id"] != f"TCK-{slug(activity)}":
        problems.append(f"{where}: id does not follow the register's TCK-<slug> derivation")
    if document["activity_source"] != MISSION_SECTION:
        problems.append(f"{where}: activity_source does not name the mission section 18 text")
    if document["check"] not in CHECKS:
        problems.append(f"{where}: check {document['check']!r} is not a check this runner has")
        return problems
    rungs = document["rungs"] if isinstance(document["rungs"], list) else []
    if not rungs or rungs != list(CHECK_RUNGS[:len(rungs)]):
        problems.append(f"{where}: rungs must be a non-empty prefix of " + ", ".join(CHECK_RUNGS)
                        + f", got {document['rungs']!r}")
    discharges = DISCHARGES[document["check"]]
    if rungs and rungs != discharges:
        problems.append(f"{where}: the case claims {rungs} but {document['check']} discharges "
                        f"{discharges}; a rung is earned by the code that runs, not by the record "
                        "that asks for it")
    for key in ("demonstrates", "difference", "expected_refusal"):
        if not isinstance(document[key], str) or not document[key].strip():
            problems.append(f"{where}: {key} must be a non-empty statement")
    limits = document["does_not_demonstrate"]
    if not isinstance(limits, list) or len(limits) < 2 or not all(
            isinstance(line, str) and line.strip() for line in limits):
        problems.append(f"{where}: does_not_demonstrate must state at least two limits, so a case "
                        "cannot be read as wider than it is")
    problems.extend(check_external(document, rungs, where))
    sides = {input_["side"] for input_ in document["inputs"]
             if isinstance(input_, dict) and input_.get("side") in SIDES}
    if sides != set(SIDES):
        problems.append(f"{where}: inputs must carry both a pass side and a refusal side, got "
                        + (", ".join(sorted(sides)) or "neither"))
    seen: set[tuple[str, str]] = set()
    for input_ in document["inputs"]:
        if not isinstance(input_, dict):
            problems.append(f"{where}: an input is not an object")
            continue
        try:
            fields(input_, INPUT_FIELDS, f"{where} input")
        except InvalidContract as exc:
            problems.append(f"{where}: {exc}")
            continue
        input_key = (input_["side"], input_["role"])
        if input_["side"] not in SIDES:
            problems.append(f"{where}: input side {input_['side']!r} is not pass or refusal")
        if input_["encoding"] not in ENCODINGS:
            problems.append(f"{where}: input encoding {input_['encoding']!r} is not declared")
        if not HEX64.fullmatch(str(input_["sha256"])):
            problems.append(f"{where}: input {input_['path']!r} pins no lowercase SHA-256")
        if input_key in seen:
            problems.append(f"{where}: role {input_['role']!r} is declared twice on side "
                            f"{input_['side']!r}")
        seen.add(input_key)
    return problems


def case_fixture_dir(document: dict[str, Any]) -> str:
    return f"{FIXTURE_DIR}/{document['id']}"


def check_fixtures(document: dict[str, Any], root: Path | str | None, where: str) -> list[str]:
    """Pin every declared fixture byte, and refuse both directions of drift against the tree.

    A file in the fixture tree that no input names is a fixture nobody certifies, and an input
    naming a file outside the case's own tree is an evidence pointer that left the case. Both are
    refusals, and neither is repaired by editing the record until it matches.
    """
    problems: list[str] = []
    base = case_fixture_dir(document)
    declared: dict[str, str] = {}
    for input_ in document["inputs"]:
        if not isinstance(input_, dict) or "path" not in input_ or "sha256" not in input_:
            continue
        rel = input_["path"]
        prefix = f"{base}/"
        if not isinstance(rel, str) or not rel.startswith(prefix):
            problems.append(f"{where}: input path {rel!r} does not live under {prefix}")
            continue
        if rel in declared and declared[rel] != input_["sha256"]:
            problems.append(f"{where}: {rel} is pinned twice with two different digests")
        declared[rel] = str(input_["sha256"])
        try:
            blob = read_fixture_bytes(rel, root)
        except InvalidContract as exc:
            problems.append(f"{where}: {exc}")
            continue
        if hashlib.sha256(blob).hexdigest() != input_["sha256"]:
            problems.append(f"{where}: {rel} is {hashlib.sha256(blob).hexdigest()} on disk, the "
                            f"case pins {input_['sha256']}")
        if b"\0" in blob:
            problems.append(f"{where}: {rel} is not a text fixture")
    directory = kit_file(base, root)
    present = {f"{base}/{path.relative_to(directory).as_posix()}"
               for path in directory.rglob("*") if path.is_file()} if directory.is_dir() else set()
    if unlisted := sorted(present - set(declared)):
        problems.append(f"{where}: fixture files no input names: " + ", ".join(unlisted))
    if absent := sorted(set(declared) - present):
        problems.append(f"{where}: inputs name fixture files that are absent: " + ", ".join(absent))
    pass_paths = {input_["path"] for input_ in document["inputs"] if isinstance(input_, dict)
                  and input_.get("side") == "pass" and isinstance(input_.get("path"), str)}
    new_inputs = [input_["path"] for input_ in document["inputs"] if isinstance(input_, dict)
                  and input_.get("side") == "refusal" and isinstance(input_.get("path"), str)
                  and input_["path"] not in pass_paths]
    if not new_inputs:
        problems.append(f"{where}: every refusal-side input is a pass fixture under another name, so "
                        "the case changes nothing and proves nothing by refusing it")
    for rel in new_inputs:
        if not rel.startswith(f"{base}/{SIDES[1]}/"):
            problems.append(f"{where}: {rel} is new on the refusal side but lives outside "
                            f"{base}/{SIDES[1]}/, so the near-miss fixture sits where a reader of the "
                            "record would not look for it")
    return problems


def verify_kit(root: Path | str | None = None) -> dict[str, Any]:
    """Check the kit register against the tree, and every case record against the register.

    Answers a census rather than a flag: what was found, plus the full problem list. A tree with no
    case in it is refused as covering nothing, never reported as zero problems.
    """
    problems: list[str] = []
    kit = read_kit_document(KIT_FILE, root)
    document = kit["document"]
    try:
        fields(document, KIT_FIELDS, KIT_FILE)
    except InvalidContract as exc:
        fail(KIT_FILE, str(exc))
    if document["format"] != KIT_FORMAT:
        problems.append(f"{KIT_FILE}: format is {document['format']!r}, not {KIT_FORMAT!r}")
    if canonical_file_bytes(document) != kit["bytes"]:
        problems.append(f"{KIT_FILE}: the stored bytes are not the canonical form of the document")
    if document["id"] != KIT_ID:
        problems.append(f"{KIT_FILE}: kit id is {document['id']!r}, not {KIT_ID!r}")
    if document["ladder"] != list(EVIDENCE_LEVELS):
        problems.append(f"{KIT_FILE}: the ladder is not the seven rungs oaif/register.py declares")
    if document["activity_source"] != MISSION_SECTION:
        problems.append(f"{KIT_FILE}: activity_source does not name the mission section 18 text")
    declared = document["activities"] if isinstance(document["activities"], list) else []
    try:
        authority = kit_activities()
    except InvalidContract as exc:
        problems.append(f"{KIT_FILE}: the mission section 18 bullets cannot be derived ({exc})")
        authority = []
    if declared != authority:
        problems.append(f"{KIT_FILE}: the activity list drifted from the mission bullets: declared "
                        f"{len(declared)}, derived {len(authority)}")
    if not isinstance(document["cases"], list) or not document["cases"]:
        fail(KIT_FILE, "the kit register declares no cases, which is not a conformance program")
    known: set[str] = set()
    listed: set[str] = set()
    homes: set[str] = set()
    cases: list[dict[str, Any]] = []
    for entry in document["cases"]:
        if not isinstance(entry, dict) or set(entry) != {"id", "path", "sha256"}:
            problems.append(f"{KIT_FILE}: a case row is not an id/path/sha256 object")
            continue
        where = f"case {entry['id']}"
        if entry["id"] in known:
            problems.append(f"{where}: case id repeated in the kit register")
            continue
        known.add(entry["id"])
        if isinstance(entry["path"], str):
            listed.add(entry["path"])
        if isinstance(entry["id"], str):
            homes.add(f"{FIXTURE_DIR}/{entry['id']}")
        if entry["path"] != f"{CASE_DIR}/{entry['id']}.json":
            problems.append(f"{where}: case file {entry['path']!r} is not named after the case id")
        try:
            record = read_kit_document(entry["path"], root)
        except InvalidContract as exc:
            problems.append(f"{where}: {exc}")
            continue
        if record["file_sha256"] != entry["sha256"]:
            problems.append(f"{where}: the case file is {record['file_sha256']} on disk, the kit "
                            f"register pins {entry['sha256']}")
            continue
        if canonical_file_bytes(record["document"]) != record["bytes"]:
            problems.append(f"{where}: the stored case bytes are not canonical JSON plus one LF")
        problems.extend(check_case(record["document"], authority, where))
        problems.extend(check_fixtures(record["document"], root, where))
        cases.append(record["document"])
    # The register is a claim about a tree, so the tree is read back at it. A case file sitting in
    # ``cases/`` that no row lists is a case nothing pins, no digest covers and no run executes, and
    # a fixture tree no registered case owns is evidence no record cites. Either one left standing
    # makes "the kit describes this tree" false while every listed row still reads clean, which is
    # the same hazard ``check_fixtures`` refuses one level down, at the level of the whole kit.
    case_dir = kit_file(CASE_DIR, root)
    if case_dir.is_dir():
        on_disk = {f"{CASE_DIR}/{path.name}" for path in sorted(case_dir.glob("*.json"))
                   if path.is_file()}
        if unlisted := sorted(on_disk - listed):
            problems.append(f"{KIT_FILE}: case files are committed that the register does not list: "
                            + ", ".join(unlisted) + "; nothing pins them and no run executes them")
    fixture_dir = kit_file(FIXTURE_DIR, root)
    if fixture_dir.is_dir():
        owners = {f"{FIXTURE_DIR}/{path.relative_to(fixture_dir).parts[0]}"
                  for path in fixture_dir.rglob("*")
                  if path.is_file() and path.relative_to(fixture_dir).parts}
        if orphan := sorted(owners - homes):
            problems.append(f"{KIT_FILE}: fixture trees are committed that no registered case names: "
                            + ", ".join(orphan) + "; evidence outside a case record certifies nothing")
    expected = {f"TCK-{slug(activity)}" for activity in authority}
    if known != expected:
        problems.append(f"{KIT_FILE}: cases cover {len(known)} activities where the mission names "
                        f"{len(expected)}; missing "
                        + (", ".join(sorted(expected - known)) or "none") + "; unlisted "
                        + (", ".join(sorted(known - expected)) or "none"))
    return {"format": CENSUS_FORMAT, "kit": digest(document), "kit_id": document["id"],
            "activities_declared": len(declared), "cases_found": len(cases),
            "checks_declared": len(CHECKS),
            "status": "CONSISTENT" if not problems else "DRIFT", "problems": problems,
            "approval": NOT_ASSESSED}


def case_inputs(document: dict[str, Any], side: str) -> list[dict[str, Any]]:
    return sorted((input_ for input_ in document["inputs"] if input_["side"] == side),
                  key=lambda input_: input_["role"])


def load_side(document: dict[str, Any], side: str,
              root: Path | str | None = None) -> tuple[dict[str, Path], dict[str, Any]]:
    """Load the fixture set one side of a case runs on, after re-pinning its bytes.

    ``verify_kit`` pinned these digests when the run started and the run refuses a drifted register
    before executing anything; the digest is re-checked here because the pass side of a case is what
    a report calls evidence, and evidence is only evidence if the bytes that produced it are the
    bytes on record. A document fixture is read through ``contract.load``, which is the reader the
    invalid-input, cross-language and deterministic cases exist to exercise: an adversarial fixture
    is supposed to raise here, and it raises for the reason the case names.

    The strict read is ``read_kit_document``'s, and it happens before the digest is compared, so the
    fixture set is parsed once per side and not twice. That is not a substitution of a laxer reader
    for the strict one: ``read_kit_document`` calls ``contract.load`` and nothing else decides whether
    a document fixture is well formed, so by the time the digest has matched, the parse this function
    needs has already either succeeded or raised. A fixture that fails to parse has therefore already
    been refused here, with the ``tck: <path>:`` prefix the report records today, and the second
    ``load`` of the same path could only ever re-derive a value that was already in hand -- which is
    what one run measured: 154 ``load`` calls for 69 fixture paths, i.e. 65 documents read, bounded,
    depth-scanned, uniqueness-checked and parsed a second time for nothing.
    """
    paths: dict[str, Path] = {}
    values: dict[str, Any] = {}
    for input_ in case_inputs(document, side):
        rel = input_["path"]
        record = read_kit_document(rel, root)
        if record["file_sha256"] != input_["sha256"]:
            fail(f"tck: {rel}", f"the fixture bytes are {record['file_sha256']} on disk, the case "
                 f"pins {input_['sha256']}; the case no longer describes the file it certifies")
        path = kit_file(rel, root)
        paths[input_["role"]] = path
        values[input_["role"]] = (record["bytes"] if input_["encoding"] == "bytes"
                                  else record["document"])
    return paths, values


# ---------------------------------------------------------------------------
# The checks. Each runs the reference capability its activity names and answers a measurement set
# plus the rungs it discharged. `execute` compares that list against DISCHARGES below, so a check
# that quietly started doing less than its case claims cannot keep the claim.
# ---------------------------------------------------------------------------
def schema_structural(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Schema conformance: the structural layer alone, with no semantic rule reached."""
    structural(values["contract"], "interface.schema.json")
    return {"declared_members": len(values["contract"]["members"])}, [CHECK_RUNGS[0]]


def semantic_rules(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Semantic validation: reference resolution and the declared-range rules, no artifact out."""
    document = validate(values["contract"])
    return {"named_types": len(document.get("types", {})),
            "declared_profiles": len(document.get("profiles") or [])}, list(CHECK_RUNGS[:2])


def binding_record(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Binding conformance: a mapping record against the exact contract bytes it cites."""
    outcome = validate_binding(values["contract"], values["binding"])
    return {"status": outcome["status"], "disposition": outcome["disposition"],
            "rights_pinned": outcome["rights_pinned"],
            "licence_clearance": outcome["licence_clearance"],
            "wire_equivalence": outcome["wire_equivalence"]}, list(CHECK_RUNGS)


def native_projection(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Native technology integration: the projection this tree can derive, which is not a compile."""
    document = values["contract"]
    member = sorted(document["members"])[0]
    plan = model_plan(document, member, "omg_idl_property_u32")
    artifact = native_object(document, plan)
    blob = artifact.encode("utf-8")
    return {"member": member, "technology": plan["technology"], "idl_octets": len(blob),
            "idl_sha256": hashlib.sha256(blob).hexdigest()}, list(CHECK_RUNGS)


def interchange_reader(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Cross-language interchange: the strict reader in, the exact published bytes back out."""
    document = validate(values["record"])
    blob = canonical_file_bytes(document)
    if blob != paths["record"].read_bytes():
        fail("tck", "re-serialising the record does not reproduce the published interchange bytes")
    return {"canonical_octets": len(canonical(document)),
            "canonical_sha256": digest(document)}, list(CHECK_RUNGS)


def published_digest(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Cross-implementation interoperability: a published claim checked against the bytes.

    The claim carries three numbers a reader can recompute with nothing but SHA-256 and a JSON
    reader: the digest of the file as stored, the digest of the canonical object, and the octet
    count of the canonical object. That is what lets this case be scored by somebody not running
    OAIF's own code, which is the oracle-independence half of mission section 18. What it cannot
    show is that a second implementation produced the claim, and the case defers that rung.
    """
    record = validate(values["record"])
    claim = values["claim"]
    fields(claim, CLAIM_FIELDS, "claim")
    canonical_blob = canonical(record)
    observed = hashlib.sha256(paths["record"].read_bytes()).hexdigest()
    if claim["file_sha256"] != observed:
        fail("tck", "the published file digest does not match the stored bytes it names")
    if claim["canonical_sha256"] != digest(record):
        fail("tck", "the published canonical digest does not match the canonical bytes it names")
    if claim["canonical_octets"] != len(canonical_blob):
        fail("tck", "the published canonical length does not match the canonical bytes it names")
    return {"canonical_octets": len(canonical_blob), "claim_reader": claim["reader"]}, \
        list(CHECK_RUNGS)


def envelope_round_trip(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Round-trip preservation: pack, unpack, and require the original document back."""
    document = unpack(values["contract"], values["envelope"])
    if document != values["value"]:
        fail("tck", "the unpacked document is not the value document that was packed")
    return {"envelope_octets": len(values["envelope"]),
            "restored_member": document["member"]}, list(CHECK_RUNGS)


def value_range(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Boundary conditions: the declared endpoint itself, and the first value past it."""
    member = values["endpoint"]["member"]
    validate_value(values["contract"], values["endpoint"])
    exact = numeric_value(values["contract"]["members"][member]["type"],
                          values["endpoint"]["value"], "$.value")
    return {"member": member, "declared_endpoint": values["endpoint"]["value"],
            "exact": f"{exact}"}, list(CHECK_RUNGS)


def lexical_source(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Invalid inputs: reader and schema over a source written to be ambiguous, then refused."""
    document = validate(values["source"])
    return {"declared_members": len(document["members"])}, list(CHECK_RUNGS[:2])


def pinned_evolution(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Version evolution: a description-and-version change is one, and an old pin is no licence."""
    outcome = compare(values["prior"], values["successor"])
    if outcome["status"] != "SAME_DECLARATION":
        fail("tck", f"the declared evolution reads {outcome['status']}, not SAME_DECLARATION")
    resolve(pin(values["prior"]), values["cited"])
    return {"declaration_change": outcome["status"], "old_sha256": outcome["old_sha256"],
            "new_sha256": outcome["new_sha256"]}, list(CHECK_RUNGS)


def transition_table(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """State transitions: the declared table is read back as a function, or the case stops."""
    document = validate(values["contract"])
    state = document["facets"]["state"]
    pairs = [(row["from"], row["trigger"]) for row in state["transitions"]]
    if len(pairs) != len(set(pairs)):
        fail("tck", "the declared table maps one trigger in one state to two outcomes")
    return {"mode": state["mode"], "states": len(state["states"]), "transitions": len(pairs),
            "declared_outcomes": ";".join(f"{start}+{trigger}" for start, trigger in pairs)}, \
        list(CHECK_RUNGS[:2])


def clock_agreement(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Time domains: the declared clock and the declared simulation mode have to agree."""
    document = validate(values["contract"])
    timing = document["facets"]["timing"]
    return {"timing_class": timing["class"], "clock_kind": timing["clock"]["kind"],
            "time_mode": document["facets"]["simulation"]["time_mode"]}, list(CHECK_RUNGS[:2])


def allocation_policy(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Resource constraints: an embedded declaration may not license unbounded allocation."""
    document = validate(values["contract"])
    resource = document["facets"]["resource"]
    return {"declared_profiles": ";".join(sorted(document["profiles"])),
            "allocation": resource["allocation"],
            "max_memory_bytes": resource["max_memory_bytes"],
            "max_payload_bytes": resource["max_payload_bytes"]}, list(CHECK_RUNGS[:2])


def outage_disposition(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Interrupted interactions: an intermittent link declares a fallback, not a rejection."""
    document = validate(values["contract"])
    distribution = document["facets"]["distribution"]
    delivery = document["facets"]["delivery"]
    return {"connectivity": distribution["connectivity"],
            "partition": distribution["partition"], "overflow": delivery["overflow"],
            "deduplication": delivery["deduplication"]}, list(CHECK_RUNGS[:2])


def recovery_persistence(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Recovery behaviour: a restore promise needs durable persistence to restore from."""
    document = validate(values["contract"])
    state = document["facets"]["state"]
    return {"recovery": state["recovery"], "persistence": state["persistence"],
            "initial": state["initial"]}, list(CHECK_RUNGS[:2])


def effect_declaration(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Concurrency: the pass side is readable-only; fork F-7 left no writable access to declare."""
    document = validate(values["contract"])
    effects = {name: member.get("effect", "undeclared")
               for name, member in sorted(document["members"].items())}
    return {"declared_members": len(effects),
            "effects": ";".join(f"{name}={effect}" for name, effect in effects.items())}, \
        list(CHECK_RUNGS[:2])


def exact_rational(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Precision preservation: the declared rational stays a rational, reduced, never a float."""
    member = values["value"]["member"]
    validate_value(values["contract"], values["value"])
    declared = values["value"]["value"]
    exact: Fraction = numeric_value(values["contract"]["members"][member]["type"], declared,
                                    "$.value")
    return {"member": member, "declared_value": declared,
            "exact": f"{exact.numerator}/{exact.denominator}", "float_used": "NO",
            "rounding": "NONE_ON_EXACT_RATIONAL"}, list(CHECK_RUNGS)


def canonical_repeat(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Deterministic results: read, re-emit, and require the published bytes to come back out."""
    document = validate(values["source"])
    blob = canonical_file_bytes(document)
    if blob != paths["source"].read_bytes():
        fail("tck", "the published source is not the canonical form of the document it holds, so "
                    "two conforming readers would emit different bytes for one contract")
    return {"canonical_octets": len(canonical(document)), "canonical_sha256": digest(document),
            "repeated_read": "IDENTICAL", "byte_stability": "IDENTICAL"}, list(CHECK_RUNGS)


def agent_exposure(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Defensive authorization: a read-only agent declaration cannot expose an effectful member."""
    document = validate(values["contract"])
    agent = document["facets"]["agent"]
    exposed = sorted(agent["exposed_members"])
    effects = {name: document["members"][name].get("effect", "none") for name in exposed}
    return {"approval": agent["approval"], "exposed_members": ";".join(exposed),
            "exposed_effects": ";".join(f"{name}={effects[name]}" for name in exposed)}, \
        list(CHECK_RUNGS[:2])


def measured_envelope(paths: dict[str, Path], values: dict[str, Any]) -> tuple[dict, list[str]]:
    """Performance measurement: the octets the reference actually produces against its budget.

    This measures the width of the review envelope the reference encoder emits for a declared value.
    It is a measurement, and it is not throughput, latency, heap or a target: a budget below the
    width the only producer inside this repository generates is a declaration that cannot be
    honoured here, which is the strongest performance statement available on this side of a target.
    """
    document = validate(values["contract"])
    blob = pack(document, values["value"])
    budget = document["facets"]["resource"]["max_payload_bytes"]
    if len(blob) > budget:
        fail("tck", f"the measured envelope of {len(blob)} octets exceeds the declared "
                    f"max_payload_bytes of {budget}")
    return {"envelope_octets": len(blob), "declared_max_payload_bytes": budget,
            "measurement": "CANONICAL_OCTETS_OF_PACKED_REVIEW_ENVELOPE"}, list(CHECK_RUNGS)


CHECKS: dict[str, Any] = {
    "schema_structural": schema_structural,
    "semantic_rules": semantic_rules,
    "binding_record": binding_record,
    "native_projection": native_projection,
    "interchange_reader": interchange_reader,
    "published_digest": published_digest,
    "envelope_round_trip": envelope_round_trip,
    "value_range": value_range,
    "lexical_source": lexical_source,
    "pinned_evolution": pinned_evolution,
    "transition_table": transition_table,
    "clock_agreement": clock_agreement,
    "allocation_policy": allocation_policy,
    "outage_disposition": outage_disposition,
    "recovery_persistence": recovery_persistence,
    "effect_declaration": effect_declaration,
    "exact_rational": exact_rational,
    "canonical_repeat": canonical_repeat,
    "agent_exposure": agent_exposure,
    "measured_envelope": measured_envelope,
}
# The rung ceiling each named check earns, declared next to the code that earns it and checked
# twice: check_case refuses a case record asking for more, and run_side refuses a check that stops
# delivering what this table says it does.
DISCHARGES: dict[str, list[str]] = {
    "schema_structural": [CHECK_RUNGS[0]],
    "semantic_rules": list(CHECK_RUNGS[:2]),
    "binding_record": list(CHECK_RUNGS),
    "native_projection": list(CHECK_RUNGS),
    "interchange_reader": list(CHECK_RUNGS),
    "published_digest": list(CHECK_RUNGS),
    "envelope_round_trip": list(CHECK_RUNGS),
    "value_range": list(CHECK_RUNGS),
    "lexical_source": list(CHECK_RUNGS[:2]),
    "pinned_evolution": list(CHECK_RUNGS),
    "transition_table": list(CHECK_RUNGS[:2]),
    "clock_agreement": list(CHECK_RUNGS[:2]),
    "allocation_policy": list(CHECK_RUNGS[:2]),
    "outage_disposition": list(CHECK_RUNGS[:2]),
    "recovery_persistence": list(CHECK_RUNGS[:2]),
    "effect_declaration": list(CHECK_RUNGS[:2]),
    "exact_rational": list(CHECK_RUNGS),
    "canonical_repeat": list(CHECK_RUNGS),
    "agent_exposure": list(CHECK_RUNGS[:2]),
    "measured_envelope": list(CHECK_RUNGS),
}


def run_side(document: dict[str, Any], side: str,
             root: Path | str | None = None) -> tuple[str, str, dict[str, Any]]:
    """One side of one case: the verdict, the message that produced it, and the measurements.

    Nothing here propagates an exception. A case that raises is a result of the case, and a kit run
    that dies on the third of twenty fixtures reports less than it knows.
    """
    try:
        paths, values = load_side(document, side, root)
        measurements, discharges = CHECKS[document["check"]](paths, values)
    except InvalidContract as exc:
        return "REFUSED", str(exc), {}
    except Exception as exc:  # a missing role or an unexpected type is a finding, not a crash
        return "UNEXPECTED_ERROR", f"{type(exc).__name__}: {exc}", {}
    if discharges != DISCHARGES[document["check"]]:
        return ("UNEXPECTED_ERROR",
                f"{document['check']} reports discharging {discharges} where the runner declares "
                f"{DISCHARGES[document['check']]}; the rung table and the code have come apart", {})
    return "ACCEPTED", "", measurements


def execute(document: dict[str, Any], root: Path | str | None = None) -> dict[str, Any]:
    """Run one case: its declared pass side and its matched refusal side, each for the named reason."""
    if document["check"] not in CHECKS:
        observations = [observation(document, side, "NOT_EXECUTED",
                                    f"no check named {document['check']!r}") for side in SIDES]
        return build_report(document, "NOT_EXECUTED", observations, {})
    observed: dict[str, tuple[str, str, dict]] = {}
    for side in SIDES:
        verdict, message, measurements = run_side(document, side, root)
        if side == "refusal" and verdict == "REFUSED" and \
                document["expected_refusal"] not in message:
            # Refusing for some other reason is not the demonstration the case claims: the near-miss
            # was supposed to be refused by the rule named in the record.
            verdict = "REFUSED_FOR_ANOTHER_REASON"
        observed[side] = (verdict, message, measurements)
    pass_verdict, pass_message, pass_measurements = observed["pass"]
    refusal_verdict, refusal_message, _ = observed["refusal"]
    if pass_verdict != "ACCEPTED":
        outcome = "FAILED_PASS_SIDE"
    elif refusal_verdict != "REFUSED":
        outcome = "FORGED_PASS"
    else:
        outcome = "PASSED"
    observations = [observation(document, "pass", pass_verdict, pass_message),
                    observation(document, "refusal", refusal_verdict, refusal_message)]
    if outcome == "FORGED_PASS" and refusal_verdict == "ACCEPTED":
        observations[1] = observation(
            document, "refusal", refusal_verdict,
            "the refusal fixture was accepted, so this case refuses nothing it claims to refuse")
    return build_report(document, outcome, observations,
                        dict(pass_measurements) if outcome == "PASSED" else {})


def observation(document: dict[str, Any], side: str, verdict: str, message: str) -> dict[str, Any]:
    """One side's result, naming every fixture the verdict was reached on by kit-relative path."""
    inputs = case_inputs(document, side)
    return {"side": side, "role": ";".join(input_["role"] for input_ in inputs),
            "fixture": ";".join(f"{input_['role']}={input_['path']}" for input_ in inputs),
            "verdict": verdict, "message": message}


def build_report(document: dict[str, Any], outcome: str, observations: list[dict[str, Any]],
                 measurements: dict[str, Any]) -> dict[str, Any]:
    """The report skeleton, with the two honesty rules already applied.

    Nothing is listed as reached when the case did not pass, and nothing is listed as unreachable
    that the case does not defer: an empty ``rungs_unreachable`` on a case that defers an external
    rung would be the automatic promotion this kit exists to refuse.
    """
    external = document["external"]
    unreachable = ([{"level": external["level"], "requires": external["requires"]}]
                   if isinstance(external, dict) else [])
    return {"format": REPORT_FORMAT, "kit": "", "case_id": document["id"],
            "activity": document["activity"], "outcome": outcome, "observations": observations,
            "measurements": measurements,
            "rungs_reached": list(document["rungs"]) if outcome == "PASSED" else [],
            "rungs_unreachable": unreachable,
            "activity_closed": bool(outcome == "PASSED" and external is None),
            "approval": NOT_ASSESSED}


def verify_report(case: dict[str, Any], report: Any, kit: str | None = None) -> dict[str, Any]:
    """Refuse a report that says more than the case it reports on can show.

    This is mission section 18's "Never promote evidence automatically from one level to another"
    in executable form, and it runs before a report is trusted. The gap between a schema existing,
    the reference checker having run, and an independent implementation agreeing has to survive a
    check here rather than rest on a reader remembering a sentence.
    """
    where = f"report {case['id']}"
    fields(report, REPORT_FIELDS, where)
    for entry in report["observations"]:
        fields(entry, OBSERVATION_FIELDS, f"{where} observation")
        if entry["verdict"] not in VERDICTS or entry["side"] not in SIDES:
            fail(where, f"an observation carries verdict {entry['verdict']!r} on side "
                        f"{entry['side']!r}, which this kit does not emit")
    problems: list[str] = []
    if report["format"] != REPORT_FORMAT:
        problems.append(f"{where}: format is {report['format']!r}")
    if report["case_id"] != case["id"] or report["activity"] != case["activity"]:
        problems.append(f"{where}: reports {report['case_id']!r} / {report['activity']!r} against "
                        f"case {case['id']}")
    if report["outcome"] not in OUTCOMES:
        problems.append(f"{where}: outcome {report['outcome']!r} is not a verdict this kit emits")
    if report["approval"] != NOT_ASSESSED:
        problems.append(f"{where}: a compatibility-kit report cannot carry approval")
    if kit is not None and not HEX64.fullmatch(str(report["kit"])):
        problems.append(f"{where}: carries no kit digest, so it cannot be tied to a kit")
    if kit is not None and report["kit"] != kit:
        problems.append(f"{where}: is pinned to kit {report['kit']!r}, not to the kit under review "
                        f"{kit}")
    reached = list(report["rungs_reached"]) if isinstance(report["rungs_reached"], list) else []
    for level in reached:
        if level in EXTERNAL_RUNGS:
            problems.append(
                f"{where}: claims {level}, an evidence rung belonging outside this repository. A run "
                "inside this tree cannot reach it and this format has no field for one; report it "
                "as unreachable instead")
        elif level not in CHECK_RUNGS:
            problems.append(f"{where}: names {level!r}, which is no rung of the declared ladder")
    if reached != list(CHECK_RUNGS[:len(reached)]):
        problems.append(f"{where}: rungs_reached must be a prefix of the ladder, got {reached}")
    if len(reached) > len(case["rungs"]):
        problems.append(f"{where}: claims {len(reached)} rungs where the case earns "
                        f"{len(case['rungs'])}")
    declared_fixtures = {input_["path"] for input_ in case["inputs"]}
    for entry in report["observations"]:
        for part in entry["fixture"].split(";"):
            fixture = part.split("=", 1)[1] if "=" in part else part
            if fixture and fixture not in declared_fixtures:
                problems.append(f"{where}: an observation names {fixture}, which the case does not "
                                "declare as evidence")
    sides = sorted(entry["side"] for entry in report["observations"])
    if sides != sorted(SIDES):
        problems.append(f"{where}: reports sides {sides}, not both pass and refusal")
    external = case["external"]
    unreachable = report["rungs_unreachable"] if isinstance(report["rungs_unreachable"], list) else []
    if isinstance(external, dict):
        if unreachable != [{"level": external["level"], "requires": external["requires"]}]:
            problems.append(f"{where}: does not report the deferred stage {external['level']} the "
                            "case declares, which is the only honest way to say the activity stays "
                            "open")
    elif unreachable:
        problems.append(f"{where}: reports an unreachable rung for a case that defers none")
    if report["outcome"] == "PASSED":
        by_side = {entry["side"]: entry for entry in report["observations"]}
        # A report that left a side out is refused, not indexed: reaching for ``by_side["refusal"]``
        # on a one-sided report raised KeyError out of the gate that exists to answer with a
        # verdict, so the reader saw a crash where the honest answer was a named refusal.
        if set(by_side) != set(SIDES):
            problems.append(f"{where}: outcome PASSED is answered on sides {sorted(by_side)}, which "
                            "is not the pass side and the refusal side this kit runs")
        elif by_side["pass"]["verdict"] != "ACCEPTED":
            problems.append(f"{where}: outcome PASSED without an accepted pass side")
        elif by_side["refusal"]["verdict"] != "REFUSED" or \
                case["expected_refusal"] not in by_side["refusal"]["message"]:
            problems.append(f"{where}: outcome PASSED without the named refusal having fired")
        if reached != list(case["rungs"]):
            problems.append(f"{where}: a PASSED report claims {reached} where the case earns "
                            f"{list(case['rungs'])}")
    elif reached:
        problems.append(f"{where}: outcome {report['outcome']} cannot claim any reached rung")
    closed = bool(report["outcome"] == "PASSED" and not isinstance(external, dict))
    if report["activity_closed"] != closed:
        problems.append(f"{where}: activity_closed is {report['activity_closed']} where the case "
                        f"and the outcome together answer {closed}"
                        + ("" if not isinstance(external, dict) else
                           f", because {external['level']} needs: {external['requires']}"))
    return {"status": "SUPPORTED" if not problems else "REFUSED", "problems": problems,
            "approval": NOT_ASSESSED}


def run(root: Path | str | None = None) -> dict[str, Any]:
    """Verify the kit, execute every case it declares, and report what this run reached.

    A register that no longer describes the tree stops the run. Executing cases against a kit whose
    digests, activity list or case files have drifted would produce something that looks like a
    conformance result and is actually a measurement of files nobody pinned.
    """
    census = verify_kit(root)
    if census["status"] != "CONSISTENT":
        fail("tck", "the kit register does not describe this tree: "
             + " | ".join(census["problems"])[:1500])
    kit = read_kit_document(KIT_FILE, root)["document"]
    pinned = digest(kit)
    reports: list[dict[str, Any]] = []
    for entry in kit["cases"]:
        case = read_kit_document(entry["path"], root)["document"]
        report = execute(case, root)
        report["kit"] = pinned
        verdict = verify_report(case, report, pinned)
        if verdict["status"] != "SUPPORTED":
            fail("tck", f"{case['id']}: the report this run produced is not supportable: "
                 + " | ".join(verdict["problems"]))
        reports.append(report)
    outcomes: dict[str, int] = {}
    for report in reports:
        outcomes[report["outcome"]] = outcomes.get(report["outcome"], 0) + 1
    deferred = sorted(report["case_id"] for report in reports if report["rungs_unreachable"])
    return {"format": SUMMARY_FORMAT, "kit": pinned, "cases": len(reports),
            "outcomes": {key: outcomes[key] for key in sorted(outcomes)},
            "activities_closed_at_reference": sum(1 for report in reports
                                                  if report["activity_closed"]),
            "activities_deferring_external_evidence": len(deferred), "deferred_cases": deferred,
            "external_rungs_unreachable_from_here": list(EXTERNAL_RUNGS),
            "why_external_rungs_stay_unreachable":
                "rungs four to seven name a second implementation, a native target, hardware or an "
                "approver outside this repository. oaif/register.py refuses this tree a claim of "
                "them unless it names who outside reached them, and executing a fixture authored "
                "here is not that name.",
            "reports": reports, "approval": NOT_ASSESSED}


def summary(answer: dict[str, Any]) -> dict[str, Any]:
    """The figures of a run without the per-case body, so a count can be quoted without a report."""
    return {key: answer[key] for key in ("format", "kit", "cases", "outcomes",
                                         "activities_closed_at_reference",
                                         "activities_deferring_external_evidence",
                                         "external_rungs_unreachable_from_here", "approval")}


def execute_case(case_id: str, root: Path | str | None = None) -> dict[str, Any]:
    """One case, with this run's verdict on whether its own report is supportable.

    The command answers for a single case so an implementer chasing one activity need not read
    twenty; the census still has to be consistent first, because a case whose fixtures no longer
    match its pins is not evidence about anything.
    """
    census = verify_kit(root)
    if census["status"] != "CONSISTENT":
        fail("tck", "the kit register does not describe this tree: "
             + " | ".join(census["problems"])[:800])
    kit = read_kit_document(KIT_FILE, root)["document"]
    entry = next((row for row in kit["cases"] if row["id"] == case_id), None)
    if entry is None:
        fail("tck", f"the kit declares no case {case_id!r}")
    case = read_kit_document(entry["path"], root)["document"]
    pinned = digest(kit)
    report = execute(case, root)
    report["kit"] = pinned
    verdict = verify_report(case, report, pinned)
    if verdict["status"] != "SUPPORTED":
        fail("tck", f"{case_id}: the report this run produced is not supportable: "
             + " | ".join(verdict["problems"]))
    if report["outcome"] != "PASSED":
        fail("tck", f"{case_id}: the case did not pass, outcome {report['outcome']}")
    return report


def emit(document: Any) -> None:
    """Write one canonical record, plus the single file-delimiting LF."""
    sys.stdout.buffer.write(canonical_file_bytes(document))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oaif.tck",
        description="Verify and execute the OAIF Technology Compatibility Kit: one case per mission "
                    "section 18 conformance activity, each with a pass fixture and a matched "
                    "near-miss refusal fixture. Reports which evidence rungs this run reached and "
                    "which cannot be reached from inside this repository. Asserts no approval, no "
                    "independent verification, no interoperability and no hardware qualification of "
                    "anything.")
    parser.add_argument("command", choices=("verify", "run", "case"), nargs="?", default="run",
                        help="verify checks the kit against the tree, run executes every case, "
                             "case executes one case by its TCK-<slug> id")
    parser.add_argument("case_id", nargs="?", default="", help="with case: the activity case to run")
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            census = verify_kit()
            emit(census)
            return 0 if census["status"] == "CONSISTENT" else 2
        if args.command == "case":
            emit(execute_case(args.case_id))
            return 0
        answer = run()
    except InvalidContract as exc:
        print(f"OAIF Technology Compatibility Kit refused: {exc}", file=sys.stderr)
        return 2
    emit(answer)
    return 0 if answer["outcomes"].get("PASSED", 0) == answer["cases"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
