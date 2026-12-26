"""Locate, read and write the bytes the published candidate surface consists of.

`oaif/status.py` derives the record and `oaif/status_render.py` renders the pages; this module is
the only part of the split that touches a filesystem or the host interpreter. Two directions live
here because they answer one question in opposite directions, namely which bytes are repository
content. A read names a committed file through the single resolver in `oaif/contract.py` rather
than a joined root, so the resolver's refusal of a tree that does not carry the data governs every
byte the surface publishes and an escaping path is answered instead of opened. A write names a
directory outside that tree, refuses a symbolic link whatever it points at, and refuses to overwrite
bytes it did not derive.

The layout the surface serves is declared here for the same reason the reads are: `schemas/`,
`specification/`, the candidate gate record and the candidate freeze manifest are named once, so
the derivation that publishes a path and the provenance claim that cites it cannot end up spelling
one file two ways. The three answers a citation gets -- `directory`, `file`, `absent` -- are
decided here too, so the closure that turns citations into published bytes classifies a path
without opening it.

Nothing here decides what the record says. It records no reviewer, approver, verdict, disposition
or qualification, and it reads no verification result; it moves bytes, refuses to move a byte it
cannot account for, and leaves the judgement to the derivation layer.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import stat
from pathlib import Path, PurePosixPath
from typing import Any

from .baseline import tracked_paths
from .contract import (MAX_BYTES, data_path, fail, load, read_local_schema, repo_root)

GATES_FILE = "governance/release-gates.json"
GOVERNANCE_DIR = "governance"
# The freeze manifest is named after the candidate version it freezes, the same convention
# oaif/baseline.py writes it under. The name is derived from the gate record rather than
# hardcoded, so the published provenance cannot point at a stale version.
BASELINE_NAME = "baseline-{version}.json"
STATUS_FILE = "status.json"
SCHEMA_DIR = "schemas"
SPEC_DIR = "specification"
OBLIGATION_ID_RX = re.compile(r"\AOAIF2-\d{3}\Z")
OBLIGATION_ROW_PREFIX = "| OAIF2-"
CLAUSE_LINE = re.compile(r"^- (OAIF2-\d{3}) [—-] (.+)$", re.M)
REGISTER_HEADING = "## 7. Normative obligation register"


def repository_file(rel: str) -> Path | None:
    """The path of a repository-relative POSIX path, or ``None`` when it names something else.

    Every byte the published surface reads is addressed here rather than by joining the root at
    the call site, so the one resolver that names the tree also rejects the parts that would read
    outside it. An escaping path is answered with ``None`` instead of a refusal because a citation
    is classified by its caller -- recorded as absent, not raised -- while the surface that names
    it stays intact. A path this accepts is the same joined path the call sites built by hand.
    """
    path = PurePosixPath(rel)
    if path.is_absolute() or "\\" in rel or not path.parts:
        return None
    if any(part in ("", ".", "..") for part in path.parts):
        return None
    return data_path(*path.parts)


def read_published(rel: str) -> bytes:
    """Exact bytes of one committed regular file, bounded and never through a link."""
    source = repository_file(rel)
    if source is None:
        fail("status", f"{rel}: not readable (outside the repository root)")
    try:
        info = os.lstat(source)
    except OSError as exc:
        fail("status", f"{rel}: not readable ({exc.strerror})")
    if not stat.S_ISREG(info.st_mode):
        fail("status", f"{rel}: only regular files are publishable")
    if info.st_size > MAX_BYTES:
        fail("status", f"{rel}: exceeds the {MAX_BYTES} byte publication bound")
    with source.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) != info.st_size:
        fail("status", f"{rel}: changed while being read")
    return raw


_CENSUS: dict[str, frozenset[str]] = {}


def repository_census() -> frozenset[str]:
    """The tracked inventory as a set, read once per resolved root and held for the process.

    ``baseline.tracked_paths`` is the repository's one census of its own content, and the surface
    asks it the same question hundreds of times per build -- is this cited path repository content,
    is this directory entry ours -- so the answer is memoised rather than re-shelled. The memo is
    sound because ``git ls-files`` reads the *index*: bytes a run creates under the root, including
    every ``__pycache__`` entry and every installed or generated file, are absent from it whether or
    not the cache is warm, which is precisely the property the published surface has to have. What
    would stale it is a process that mutates the index between two builds; no route here does that,
    and the publishing workflow runs one build per process. The key is the resolved root rather than
    a revision so a copy of the tree answers for its own content, not the copy it was made from.
    """
    key = str(repo_root())
    census = _CENSUS.get(key)
    if census is None:
        census = frozenset(tracked_paths())
        _CENSUS[key] = census
    return census


def committed_file_names(directory: str) -> list[str]:
    """Sorted names of the repository files in a directory, as the publication census lists them.

    A census of names rather than paths, because what a name means is the derivation's decision --
    a schema whose ``$id`` must be served, a document whose citations must resolve -- and that
    decision should not require reaching into the tree.

    The listing is intersected with the census for the same reason ``directory_members`` walks
    tracked paths instead of the filesystem: a directory listing is a claim about the working tree,
    and a working tree is whatever a host build left beside the content. A file the repository does
    not track -- an installed schema, a locally generated document -- would otherwise be published
    with a digest no freeze record pins, and the site built from a worked tree would name files the
    site built from a clean checkout does not.
    """
    prefix = directory.rstrip("/") + "/"
    tracked = repository_census()
    try:
        return sorted(name for name in os.listdir(data_path(directory))
                      if prefix + name in tracked)
    except OSError as exc:
        # The module's own convention for an unreadable path: a recorded refusal naming the
        # directory and the operating-system reason, never an escaping traceback. Both census
        # callers enumerate through here, so one guard covers every listing the surface makes.
        fail("status", f"{directory}/: not readable ({exc.strerror})")


def committed_schema(name: str) -> dict[str, Any]:
    """One document from `schemas/`, read the way the checker reads its own schemas.

    The identity census needs the declared ``$id`` of every schema, which is the only piece of
    committed content the derivation reads besides a directory listing. `oaif/contract.py` holds the
    one schema reader, and it refuses a checkout that does not carry the data rather than answering
    with a missing file, so the request is made here by bare name: the surface publishes the same
    documents the checker validates against, and cannot end up reading a schema by a second path.
    """
    return read_local_schema(name)


SCHEMA_SUFFIX = ".schema.json"


def committed_schema_paths() -> list[str]:
    """Every tracked document the repository shapes as a schema, wherever it lies.

    Widened 2026-12-24 [PRD-140]. The identity census used to enumerate `schemas/` by name, and a
    name-based census cannot see a move: `grammar/contract-manifest.schema.json` left that directory
    on 2026-12-22 with its blob -- and so its declared ``$id`` -- unchanged, and no leg of the
    publisher, the collision scan or the suite could any longer reach an identity that resolves to a
    404. A document is a schema here when the repository says it is: the ``.schema.json`` suffix the
    tree uses, the standalone grammar named `schema.json`, plus the JSON documents under `schemas/` that predate the suffix
    (`schemas/profiles.json`). Census of tracked paths, never of a working-tree walk, so an
    uncommitted draft cannot join the published identity set.
    """
    return sorted(path for path in tracked_paths()
                  if path.endswith(SCHEMA_SUFFIX)
                  or path.rsplit("/", 1)[-1] == "schema.json"
                  or (path.startswith(SCHEMA_DIR + "/") and path.endswith(".json")))


def declared_identity(rel: str) -> str:
    """The ``$id`` one committed schema declares, or an empty string when it declares none.

    Read through `read_published`, the same bounded reader that publishes the bytes, so the census and
    the surface cannot be measuring two documents. A schema whose ``$id`` is absent or is not a
    non-empty string declares no identity and answers ``""``; a file the census names that is not
    JSON at all is a refusal rather than a skip, because a schema nobody can parse is exactly the
    shape an identity census must not pass over in silence.
    """
    try:
        document = json.loads(read_published(rel).decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        fail("status", f"{rel}: declared-identity census cannot parse it as JSON ({exc})")
    if not isinstance(document, dict):
        return ""
    artifact_id = document.get("$id")
    return artifact_id if isinstance(artifact_id, str) else ""


def is_publishable_file(rel: str) -> bool:
    """True when a repository-relative path is a plain file the surface may serve.

    A symlink and a directory are refused rather than recorded as gaps, because the caller is
    enumerating a directory the surface publishes wholesale: what it finds has to be bytes the
    repository holds, not a pointer a host build left beside them.
    """
    source = repository_file(rel)
    return source is not None and source.is_file() and not source.is_symlink()


def citation_state(rel: str) -> str:
    """How a cited path resolves *as repository content*: ``directory``, ``file`` or ``absent``.

    A path outside the root and a path that is present but unreadable both answer ``absent``
    because the citation closure treats them identically: a Markdown link records a gap and an
    inline code span is prose. Naming the state instead of returning a path keeps the filesystem
    out of the derivation that decides what a citation is worth.

    "Keeps the filesystem out" is a promise this function had not yet honoured. Reading the state
    off the directory entry alone made the derivation answer to whatever stood beside the tracked
    content: a directory a finished relocation left behind (the retired ``collection-4.0.0/`` of
    owner decision G-2 is that shape) resolved as a cited directory with no tracked member, so the
    build published nothing for it and recorded a ``DIRECTORY_NOT_PUBLISHED`` row a clean checkout
    never yields; a file an installer left under a cited tree resolved as a citable file and
    entered the surface with a digest no freeze record pins. Both are host state, so both now answer
    ``absent``: a directory counts only when the census holds a file beneath it, a file only when the
    census names it. The operating system is still consulted, but only to confirm that tracked
    content is present and of the expected kind -- never to decide that untracked bytes are ours.
    """
    source = repository_file(rel)
    if source is None:
        return "absent"
    tracked = repository_census()
    if source.is_dir():
        prefix = rel.rstrip("/") + "/"
        return "directory" if any(path.startswith(prefix) for path in tracked) else "absent"
    return "file" if rel in tracked and os.path.isfile(source) else "absent"


def directory_members(rel: str) -> tuple[list[str], list[dict[str, str]]]:
    """Publishable repository files at any depth inside a cited directory, plus what was left out.

    Two bounds make a cited directory fully servable rather than structurally unsatisfiable:
    the walk descends to every depth, so a directory that itself contains directories has
    members, and only paths the repository tracks are considered, so bytes a host build
    created below a cited directory (a compiled cache, for instance) neither enter the
    published surface nor open a citation gap. A tracked path that is a symlink or not a
    regular file is recorded instead of hidden.
    """
    prefix = rel.rstrip("/") + "/"
    files: list[str] = []
    skipped: list[dict[str, str]] = []
    for child in sorted(p for p in repository_census() if p.startswith(prefix)):
        source = repository_file(child)
        if source is None or source.is_symlink():  # git reports relative paths; None is unreachable
            skipped.append({"citation": child, "reason": "SYMLINK_NOT_PUBLISHED"})
        elif not source.is_file():
            skipped.append({"citation": child, "reason": "NOT_A_PLAIN_FILE"})
        else:
            files.append(child)
    return files, skipped


def provenance_files(candidate_version: str) -> tuple[str, ...]:
    """Repository files a reader needs in order to check the published claims verbatim.

    The pair is the gate record and this candidate's freeze manifest: the record states its gate
    values are copied from the first and the candidate state is set by the second. A third kind joins
    when the gate record carries a ``decisions`` entry, as it has since 2026-12-24: the decision
    record that entry names. A surface that publishes a settled gate value must publish the document
    that settles it, or the reader can check the copy but not the claim. The path is taken verbatim
    from the committed entry and only served when the repository has it as a plain file, so a
    malformed or absent record is a record the surface cannot cite rather than a file it invents.
    """
    files = [GATES_FILE, f"{GOVERNANCE_DIR}/{BASELINE_NAME.format(version=candidate_version)}"]
    decisions = gate_record().get("decisions")
    if isinstance(decisions, dict):
        for name in sorted(decisions):
            entry = decisions[name]
            rel = entry.get("record") if isinstance(entry, dict) else None
            if isinstance(rel, str) and rel and citation_state(rel) == "file" and rel not in files:
                files.append(rel)
    return tuple(files)


def gate_record() -> dict[str, Any]:
    """Read the committed candidate gate record with the repository's bounded parser."""
    path = data_path(GATES_FILE)
    if not path.exists():
        fail("status", f"{GATES_FILE} is missing")
    record = load(path)
    for key in ("candidate_version", "status", "gates"):
        value = record.get(key)
        if key == "gates":
            if not isinstance(value, dict) or not value:
                fail("status", f"{GATES_FILE} gates must be a non-empty object")
            if any(not isinstance(item, str) or not item for item in value.values()):
                fail("status", f"{GATES_FILE} gate values must be non-empty strings")
        elif not isinstance(value, str) or not value:
            fail("status", f"{GATES_FILE} has no usable {key!r}")
    return record


def obligation_rows() -> list[dict[str, str]]:
    """The committed obligation register parsed into id, obligation and evidence cells.

    A row that does not carry exactly one identifier and two cells is a build refusal rather than
    a silently dropped obligation: every role view renders this register, so a malformed cell would
    publish a page that reads as complete while omitting an obligation.
    """
    rel = f"{SPEC_DIR}/requirements.md"
    rows: list[dict[str, str]] = []
    for line in read_published(rel).decode("utf-8").splitlines():
        if not line.startswith(OBLIGATION_ROW_PREFIX):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 3 or not OBLIGATION_ID_RX.match(cells[0]):
            fail("status", f"{rel}: obligation row carries neither one identifier nor two cells: "
                           f"{line[:60]}")
        rows.append({"id": cells[0], "obligation": cells[1], "evidence": cells[2]})
    identifiers = [row["id"] for row in rows]
    if not rows:
        fail("status", f"{rel}: no obligation rows were parsed")
    if identifiers != sorted(identifiers) or len(set(identifiers)) != len(identifiers):
        fail("status", f"{rel}: obligation identifiers are not unique and ascending")
    return rows


def normative_clauses(rows: list[dict[str, str]]) -> dict[str, str]:
    """Section 7 of ``specification/core.md``, keyed by obligation identifier.

    The join is only published where it is complete. A clause that names an obligation the register
    does not carry, or a register row with no clause, is a defect in the committed documents and a
    refusal here, never a view that joins an obligation to nothing.
    """
    rel = f"{SPEC_DIR}/core.md"
    text = read_published(rel).decode("utf-8")
    if REGISTER_HEADING not in text:
        fail("status", f"{rel} no longer declares {REGISTER_HEADING!r}; the obligation register "
                       "cannot be joined to a clause it no longer states")
    body = text.split(REGISTER_HEADING, 1)[1]
    clauses = {match[1]: match[2].strip() for match in CLAUSE_LINE.finditer(body)}
    missing = [row["id"] for row in rows if row["id"] not in clauses]
    if missing:
        fail("status", f"{rel} states no clause for {len(missing)} obligations, the first being "
                       f"{missing[0]}")
    unknown = sorted(set(clauses) - {row["id"] for row in rows})
    if unknown:
        fail("status", f"{rel} states a clause for {len(unknown)} identifiers the register does "
                       f"not carry, the first being {unknown[0]}")
    return clauses


def conformance_corpus() -> dict[str, Any]:
    """The published derivation corpus, with the counts it claims checked against its vectors."""
    record = load(data_path("conformance", "manifest.json"))
    counts = record.get("counts")
    vectors = record.get("vectors")
    if not isinstance(counts, dict) or not isinstance(vectors, list) or not vectors:
        fail("status", "conformance/manifest.json carries no counts and vectors")
    outcomes = [vector.get("outcome") for vector in vectors]
    if counts.get("total") != len(vectors):
        fail("status", "conformance/manifest.json total does not match its vector list")
    if counts.get("accept") != outcomes.count("ACCEPT") or counts.get("refuse") != outcomes.count("REFUSE"):
        fail("status", "conformance/manifest.json accept or refuse count does not match its vectors")
    for vector in vectors:
        for field in ("vector", "path", "outcome", "reader", "octets", "sha256"):
            if not isinstance(vector.get(field), (str, int)) or isinstance(vector.get(field), bool):
                fail("status", f"conformance/manifest.json vector is missing {field}")
    rules = record.get("normalization_rules")
    if not isinstance(rules, list) or not rules or any(not isinstance(rule, str) for rule in rules):
        fail("status", "conformance/manifest.json declares no normalization rules")
    for field in ("corpus", "status", "digest_input", "disclaimer"):
        if not isinstance(record.get(field), str) or not record[field]:
            fail("status", f"conformance/manifest.json declares no {field}")
    return record


def binding_catalog() -> dict[str, Any]:
    """The committed binding catalog, with its declared scope and every entry checked for an id."""
    record = load(data_path("bindings", "catalog.json"))
    entries = record.get("entries")
    if not isinstance(entries, list) or not entries:
        fail("status", "bindings/catalog.json carries no entries")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"]:
            fail("status", "bindings/catalog.json carries an entry without an identifier")
    if not isinstance(record.get("scope"), str) or not record["scope"]:
        fail("status", "bindings/catalog.json declares no scope statement")
    return record


def toolchain_identity() -> dict[str, str]:
    """Measure the interpreter that ran the generator, so the publisher is identifiable.

    This is the one value in the record that is not read from a committed file. It names no host,
    path or timestamp, and it attests nothing: it records which interpreter produced the bytes.
    """
    version = platform.python_version()
    return {
        "implementation": platform.python_implementation(),
        "measured_by": "platform.python_version() at generation time; .github/workflows/publish.yml "
                       "pins the same interpreter point release as .github/workflows/verify.yml",
        "not_a": "supply-chain attestation, signature or provenance record; it names the "
                 "interpreter that ran the generator and verifies nothing about it",
        "python_version": version,
        "python_version_banner": f"Python {version}",
    }


def out_dir(dest: str | Path) -> Path:
    """Resolve the output directory and refuse to publish into the repository itself."""
    given = Path(dest)
    # `Path.resolve()` follows links, so a symlinked target would silently verify or overwrite a
    # tree outside the directory the caller named. The refusal is about the named path itself.
    if given.is_symlink():
        fail("status", f"{dest}: the output directory must not be a symbolic link")
    root, target = repo_root().resolve(), given.resolve()
    if target == root or root in target.parents:
        fail("status", f"{dest}: the repository working tree is not a publication target")
    return target


def write_site(dest: str | Path, files: list[tuple[str, bytes]]) -> Path:
    """Write the derived surface into an otherwise empty directory."""
    out = out_dir(dest)
    if out.exists() and any(out.iterdir()):
        fail("status", f"{dest}: refusing a non-empty output directory")
    for rel, raw in files:
        if rel.startswith("/") or ".." in PurePosixPath(rel).parts:
            fail("status", f"{rel}: unpublished path form")
        destination = out / rel
        if out not in destination.parents:
            fail("status", f"{rel}: published path escapes the output directory")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as stream:
            stream.write(raw)
    return out


def verify_site(dest: str | Path, record: dict[str, Any], files: list[tuple[str, bytes]]) -> int:
    """Prove a written surface carries exactly the derived bytes, and that the record describes them."""
    out = out_dir(dest)
    if not out.is_dir():
        fail("status", f"{dest}: no built surface to check")
    expected = {rel: hashlib.sha256(raw).hexdigest() for rel, raw in files}
    present: dict[str, str] = {}
    try:
        walked = sorted(out.rglob("*"))
    except OSError as exc:
        fail("status", f"{dest}: census not readable ({exc.strerror})")
    for path in walked:
        rel = path.relative_to(out).as_posix()
        # Before any is_dir() test: a link is refused whatever it points at, so a symlinked
        # directory cannot hide its contents from the census the record claims to prove.
        if os.path.islink(path):
            fail("status", f"{rel}: only regular files may be published")
        if path.is_dir():
            continue
        try:
            raw = path.read_bytes()
        except OSError as exc:
            fail("status", f"{rel}: not readable ({exc.strerror})")
        present[rel] = hashlib.sha256(raw).hexdigest()
    missing, extra = sorted(set(expected) - set(present)), sorted(set(present) - set(expected))
    if missing or extra:
        fail("status", f"built surface mismatch: missing={missing} unexpected={extra}")
    drifted = sorted(rel for rel in expected if expected[rel] != present[rel])
    if drifted:
        fail("status", f"built surface bytes differ from the derived record: {drifted}")
    recorded = {item["path"]: item["sha256"] for item in record["published"]["files"]}
    if recorded != {rel: expected[rel] for rel in recorded} or set(recorded) | {STATUS_FILE} != set(expected):
        fail("status", "the published record does not describe exactly the built files")
    return len(present)
