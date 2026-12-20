"""Derive the published candidate status record from committed repository state.

The public OAIF surface is generated at build time from committed repository state and
nothing else: the declared reference-implementation version
(``oaif.__version__``), the candidate gate record
(``governance/release-gates.json``), the profile and binding-catalog counts
(``oaif.catalog``) and the exact commit the publishing workflow passes in. A cited
directory is enumerated through the repository's tracked-file census
(``oaif.baseline.tracked_paths``), so host-created bytes such as a compiled cache are
not repository content and never reach the surface. Every
governance value is a verbatim copy of a committed gate string, so a recorded
``NOT_APPROVED``, ``NOT_GRANTED``, ``NOT_RUN``, ``NOT_RECORDED``,
``NOT_AUTHORIZED`` or ``BLOCKED`` reaches the published site unchanged.

This module grants nothing and proves nothing about approval. It records no
reviewer, approver or decision date, and it does not read the verification
verdict; a green CI run means the consolidated tests passed on one revision, which
admits nothing normative. Those limits are stated inside the emitted record.

The site layout is derived as well, so the published surface cannot drift from the
declared identity scheme:

* every file in ``schemas/`` is published at its repository-relative path, and a
  schema that declares ``$id`` is additionally published at the site path that
  ``$id`` addresses under ``PAGES_BASE_URL``. An ``$id`` that does not address
  that exact file under the published base is a build refusal, not a silent 404,
  so the site cannot advertise an identity it does not serve;
* the governance records the published claim rests on are served beside it: the
  candidate gate record named by ``statements`` and the freeze manifest for the
  candidate version. A reader can therefore compare the published gate values with
  the file the record says they were copied verbatim from;
* every repository file that an already-published document cites is published too,
  so the candidate specification is not served with dead references. Citations are
  read in both forms the documents use: a relative Markdown link, resolved against
  the citing document, and an inline code path, resolved against the repository
  root. A Markdown link to a missing path or a path outside the repository is
  listed under ``document_citations`` instead of being dropped silently; a citation
  to a directory is served file by file at every depth, considering only paths the
  repository tracks, and any tracked member that could not be published is recorded
  rather than hidden;
* ``index.html`` is generated from that same derived state so the site has a landing
  page, and it is listed in the record like any other published artifact.
* under ``views/`` one generated page per audience is rendered from that same state:
  the obligation register, the gate distribution, the obligation-to-clause join, the
  derivation corpus, the binding catalog as delivered, and the single suggestion lane.
  Each is a derived reading that cites the committed file it renders and links to the
  others, so a fact is published once; every internal link is resolved against the
  paths the surface serves, and a dead one refuses the build.
* nothing else reaches the artifact, and each published file is pinned by
  SHA-256 in the record published beside it. A generated file carries
  ``generated`` instead of a repository ``source``.

For a given commit and interpreter the output is deterministic and byte-identical
across runs: no timestamp, host or path value is included. The one value not read
from a committed file is the interpreter version named by the publishing workflow,
recorded so the publisher of the surface is identifiable.

Usage:
    python -m oaif.status --commit <40-hex>                     # record to stdout
    python -m oaif.status --commit <40-hex> --site <dir>        # write the surface
    python -m oaif.status --commit <40-hex> --check-site <dir>  # prove a written surface
"""
from __future__ import annotations

import argparse
import hashlib
import html
import os
import platform
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from posixpath import normpath
from typing import Any

from . import __version__
from .baseline import tracked_paths
from .catalog import ALL_PROFILES, PROFILE_GROUPS, summary as catalog_summary
from .contract import (InvalidContract, MAX_BYTES, canonical, data_path, fail, load,
                       read_local_schema, repo_root)

PAGES_BASE_URL = "https://zarc-labs.github.io/OAIF"
SITE_FORMAT = "oaif.site-status/" + __version__.split(".")[0]
GATES_FILE = "governance/release-gates.json"
GOVERNANCE_DIR = "governance"
# The freeze manifest is named after the candidate version it freezes, the same convention
# oaif/baseline.py writes it under. The name is derived from the gate record rather than
# hardcoded, so the published provenance cannot point at a stale version.
BASELINE_NAME = "baseline-{version}.json"
STATUS_FILE = "status.json"
INDEX_FILE = "index.html"
SCHEMA_DIR = "schemas"
SPEC_DIR = "specification"
MAX_SITE_BYTES = 8 * MAX_BYTES
MAX_SITE_FILES = 512
COMMIT_RX = re.compile(r"\A[0-9a-f]{40}\Z")
LINK_RX = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# A document also names repository files in inline code spans, e.g. `requirements.txt`.
# Those are identifiers of a path in the repository, not document-relative links, so they
# are resolved against the repository root. Only a conservative path shape is considered,
# and a shape that names no committed file is treated as prose rather than a dead link.
CODE_RX = re.compile(r"`([^`\n]+)`")
PATHISH_RX = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._/-]*\Z")
# Role views are generated pages, not committed files: the surface keeps one generator and the
# record keeps its declared shape, so a new audience is a new path in the manifest rather than a
# new top-level record key or a new tracked source.
VIEWS_DIR = "views"
ROLE_VIEWS = ("register.html", "managers.html", "architects.html",
              "engineers.html", "suppliers.html", "suggest.html")
VIEW_NAV = (("index.html", "surface"), ("views/register.html", "register"),
            ("views/managers.html", "managers"), ("views/architects.html", "architects"),
            ("views/engineers.html", "engineers"), ("views/suppliers.html", "suppliers"),
            ("views/suggest.html", "suggest"))
REPOSITORY_URL = "https://github.com/zarc-labs/OAIF"
VIEW_LINK_RX = re.compile(r"href=['\"]([^'\"]+)['\"]")
OBLIGATION_ID_RX = re.compile(r"\AOAIF2-\d{3}\Z")
OBLIGATION_ROW_PREFIX = "| OAIF2-"
CLAUSE_LINE = re.compile(r"^- (OAIF2-\d{3}) [—-] (.+)$", re.M)
REGISTER_HEADING = "## 7. Normative obligation register"
EVIDENCE_TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
VIEW_STYLE = ("body{font:15px/1.5 system-ui,sans-serif;margin:2rem auto;max-width:68rem;"
              "padding:0 1rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;"
              "padding:.25rem .5rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,"
              "monospace}h2{margin-top:2rem}.note{border-left:4px solid #b00;padding:.5rem 1rem;"
              "background:#fff4f4}nav{border-bottom:1px solid #ccc;padding-bottom:.5rem;"
              "margin-bottom:1rem;font-size:.9em}")
NOT_ASSERTED = (
    "approval", "acceptance", "certification", "conformance", "independent review",
    "normative admission", "production qualification", "release authorization",
    "signing or provenance",
)


def require_commit(commit: str) -> str:
    """Accept only a full lowercase object ID, so the record names one exact revision."""
    if not isinstance(commit, str) or not COMMIT_RX.match(commit):
        fail("status", "commit must be a 40-character lowercase hexadecimal revision")
    return commit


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


def profile_counts() -> dict[str, Any]:
    """Profile names and counts, derived from the catalog's exercise groups."""
    groups = {kind: sorted(names) for kind, names in PROFILE_GROUPS.items()}
    if len(ALL_PROFILES) != sum(len(names) for names in groups.values()):
        fail("status", "one profile name is declared in two exercise categories")
    return {
        "groups": groups,
        "group_counts": {kind: len(names) for kind, names in groups.items()},
        "total": len(ALL_PROFILES),
        "meaning": "Declared candidate profile names per exercise category. A listed name is an "
                   "exercised reference slice of the checker; it is not a qualified, admitted or "
                   "certified binding.",
    }


def binding_counts() -> dict[str, Any]:
    """Global catalog counts, derived from oaif.catalog.summary() over bindings/catalog.json."""
    summary = catalog_summary()
    counts = {key: summary[key] for key in ("catalog_entries", "executable_slices",
                                            "planned_not_tested", "fully_qualified",
                                            "completion", "qualification")}
    counts["unqualified_entries"] = len(summary["unqualified_ids"])
    return counts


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


def gate_value_counts(gates: dict[str, Any]) -> dict[str, int]:
    """How many gates carry each recorded value, measured rather than restated."""
    counts: dict[str, int] = {}
    for value in gates.values():
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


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


def site_path_for_identity(artifact_id: str, file_name: str) -> str:
    """Map a declared ``$id`` to the site path that must serve it, or refuse."""
    prefix = PAGES_BASE_URL + "/"
    if not artifact_id.startswith(prefix):
        fail("status", f"canonical identity {artifact_id!r} is outside the published base")
    rel = PurePosixPath(artifact_id[len(prefix):]).as_posix()
    parts = rel.split("/")
    if parts[-1] != file_name or any(part in ("", ".", "..") for part in parts):
        fail("status", f"canonical identity {artifact_id!r} does not address {file_name}")
    return rel


def declared_identities() -> list[tuple[str, str, str]]:
    """(repository path, site path, identity) for every schema that declares an ``$id``."""
    found = []
    try:
        names = sorted(os.listdir(data_path(SCHEMA_DIR)))
    except OSError as exc:
        # The module's own convention for an unreadable path: a recorded refusal naming the
        # directory and the operating-system reason, never an escaping traceback.
        fail("status", f"{SCHEMA_DIR}/: not readable ({exc.strerror})")
    for name in names:
        if not name.endswith(".json"):
            continue
        artifact_id = read_local_schema(name).get("$id")
        if not isinstance(artifact_id, str) or not artifact_id:
            continue
        source_rel = f"{SCHEMA_DIR}/{name}"
        found.append((source_rel, site_path_for_identity(artifact_id, name), artifact_id))
    return found


def document_citations(raw: bytes, doc_rel: str) -> list[str]:
    """Repository paths cited by relative Markdown link, normalised against the document."""
    base = PurePosixPath(doc_rel).parent
    seen: list[str] = []
    for target in LINK_RX.findall(raw.decode("utf-8", errors="replace")):
        if "://" in target or target.startswith(("#", "/", "mailto:", "data:")):
            continue
        bare = target.split("#", 1)[0].split("?", 1)[0]
        if not bare:
            continue
        rel = normpath(str(base / bare))
        if rel not in seen:
            seen.append(rel)
    return seen


def inline_code_citations(raw: bytes) -> list[str]:
    """Repository-relative paths named by inline code spans, resolved against the root.

    An inline code span is a path identifier, not a link: ``bindings/README.md`` writing
    `requirements.txt` means the repository-root file, not ``bindings/requirements.txt``.
    Only path-shaped tokens are considered and each is checked for existence by the caller,
    so prose such as `opc.tcp` or `127.0.0.1` neither publishes a file nor reports a gap.
    """
    found: list[str] = []
    for token in CODE_RX.findall(raw.decode("utf-8", errors="replace")):
        token = token.strip()
        if not PATHISH_RX.match(token) or "://" in token:
            continue
        if "/" not in token and "." not in token:
            continue
        rel = normpath(token)
        if rel.startswith("..") or rel.split("/")[0].startswith("."):
            continue
        if rel not in found:
            found.append(rel)
    return found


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
    for child in (p for p in tracked_paths() if p.startswith(prefix)):
        source = repository_file(child)
        if source is None or source.is_symlink():  # git reports relative paths; None is unreachable
            skipped.append({"citation": child, "reason": "SYMLINK_NOT_PUBLISHED"})
        elif not source.is_file():
            skipped.append({"citation": child, "reason": "NOT_A_PLAIN_FILE"})
        else:
            files.append(child)
    return files, skipped


def provenance_files(candidate_version: str) -> tuple[str, ...]:
    """Repository files a reader needs in order to check the published claims verbatim."""
    return (GATES_FILE, f"{GOVERNANCE_DIR}/{BASELINE_NAME.format(version=candidate_version)}")


def surface(candidate_version: str) -> tuple[list[dict[str, Any]], dict[str, bytes], dict[str, str], dict[str, list[dict[str, str]]]]:
    """Derive the publishable manifest, its exact bytes and the declared identities."""
    entries: dict[str, dict[str, Any]] = {}
    blobs: dict[str, bytes] = {}
    identities: dict[str, str] = {}
    citations: dict[str, list[dict[str, str]]] = {"published": [], "not_published": []}
    total = 0

    def publish(site_rel: str, source_rel: str, raw: bytes, artifact_id: str | None = None) -> bool:
        nonlocal total
        known = entries.get(site_rel)
        if known is not None:
            if known["source"] != source_rel:
                fail("status", f"{site_rel}: two repository files claim one published path")
            return False
        if len(entries) + 1 > MAX_SITE_FILES:
            fail("status", f"published file count exceeds {MAX_SITE_FILES}")
        if total + len(raw) > MAX_SITE_BYTES:
            fail("status", f"published surface exceeds {MAX_SITE_BYTES} bytes")
        total += len(raw)
        blobs[site_rel] = raw
        entry = {"path": site_rel, "source": source_rel, "bytes": len(raw),
                 "sha256": hashlib.sha256(raw).hexdigest()}
        if artifact_id:
            entry["canonical_id"] = artifact_id
        entries[site_rel] = entry
        return True

    for directory in (SCHEMA_DIR, SPEC_DIR):
        try:
            names = sorted(os.listdir(data_path(directory)))
        except OSError as exc:
            fail("status", f"{directory}/: not readable ({exc.strerror})")
        for name in names:
            rel = f"{directory}/{name}"
            listed = repository_file(rel)
            if listed is None or not listed.is_file() or listed.is_symlink():
                fail("status", f"{rel}: only plain files in {directory}/ are publishable")
            publish(rel, rel, read_published(rel))

    # The record states its gate values are copied verbatim from the gate record, so the gate
    # record and the freeze manifest it points at are published beside it: a reader can compare
    # them instead of taking the claim on trust. Named files, never a directory wildcard.
    for rel in provenance_files(candidate_version):
        publish(rel, rel, read_published(rel))

    for source_rel, site_rel, artifact_id in declared_identities():
        if publish(site_rel, source_rel, blobs[source_rel], artifact_id):
            identities[site_rel] = artifact_id

    queue = sorted(path for path in entries if path.endswith(".md"))
    scanned = 0
    seen_pairs: set[tuple[str, str]] = set()
    while queue:
        doc_rel = queue.pop(0)
        scanned += 1
        if scanned > MAX_SITE_FILES:
            fail("status", "document citation closure did not settle")
        text = blobs[doc_rel]
        # Markdown links are document-relative and a dead one is a gap. Inline code spans name
        # repository paths from the root and a shape that matches no file is prose, not a gap.
        targets = [(rel, True) for rel in document_citations(text, doc_rel)]
        targets += [(rel, False) for rel in inline_code_citations(text)]
        for rel, strict in targets:
            if (doc_rel, rel) in seen_pairs:
                continue
            source = repository_file(rel)
            if strict and (rel.startswith("..") or rel.split("/")[0].startswith(".")):
                seen_pairs.add((doc_rel, rel))
                reason = "OUTSIDE_REPOSITORY" if rel.startswith("..") else "HIDDEN_PATH"
                citations["not_published"].append(
                    {"cited_from": doc_rel, "citation": rel, "reason": reason})
                continue
            if rel in blobs:
                seen_pairs.add((doc_rel, rel))
                citations["published"].append({"cited_from": doc_rel, "citation": rel,
                                               "sha256": entries[rel]["sha256"]})
                continue
            if source is not None and source.is_dir():
                # A cited directory is served file by file, at every depth. The recorded exception
                # disappears only because every tracked member is published, never because the
                # exception was suppressed.
                members, skipped = directory_members(rel)
                seen_pairs.add((doc_rel, rel))
                for item in skipped:
                    citations["not_published"].append({"cited_from": doc_rel, **item})
                if not members:
                    citations["not_published"].append(
                        {"cited_from": doc_rel, "citation": rel,
                         "reason": "DIRECTORY_NOT_PUBLISHED"})
                    continue
                for child in members:
                    publish(child, child, read_published(child))
                    if child.endswith(".md"):
                        queue.append(child)
                    citations["published"].append({"cited_from": doc_rel, "citation": child,
                                                   "via_directory": rel,
                                                   "sha256": entries[child]["sha256"]})
                continue
            if source is None or not os.path.isfile(source):
                if strict:
                    seen_pairs.add((doc_rel, rel))
                    citations["not_published"].append(
                        {"cited_from": doc_rel, "citation": rel,
                         "reason": "MISSING_IN_REPOSITORY"})
                continue
            publish(rel, rel, read_published(rel))
            if rel.endswith(".md"):
                queue.append(rel)
            seen_pairs.add((doc_rel, rel))
            citations["published"].append({"cited_from": doc_rel, "citation": rel,
                                           "sha256": entries[rel]["sha256"]})
    return [entries[path] for path in sorted(entries)], blobs, identities, citations


def landing_page(record: dict[str, Any]) -> bytes:
    """Render the site landing page from derived state, so the surface has one entry point.

    Every number on the page is measured from the record it is generated from: nothing here is a
    hand-written count, and no timestamp, host or branch value is emitted, so a second generation
    at the same revision on the same interpreter is byte-identical. The page carries the same
    unresolved gate values as ``status.json`` and states its own limits; it asserts no approval.
    """
    published = record["published"]
    derived = [item for item in published["files"] if item["path"] != INDEX_FILE]
    counts = {"artifacts": len(derived), "bytes": sum(item["bytes"] for item in derived),
              "gates": len(record["gates"]), "profiles": record["profiles"]["total"],
              "identities": len(published["canonical_schema_ids"])}
    this = record["this_record"]
    esc = html.escape
    gate_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{esc(str(v))}</td></tr>"
                        for k, v in sorted(record["gates"].items()))
    artifact_rows = "".join(
        f"<tr><td><a href='/{esc(i['path'])}'><code>{esc(i['path'])}</code></a></td>"
        f"<td><code>{esc(i['sha256'])}</code></td><td>{i['bytes']}</td></tr>" for i in derived)
    identity_items = "".join(f"<li><code>{esc(str(a))}</code></li>"
                             for a in published["canonical_schema_ids"])
    group_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{len(v)}</td></tr>"
                         for k, v in sorted(record["profiles"]["groups"].items()))
    binding_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{esc(str(v))}</td></tr>"
                           for k, v in sorted(record["bindings"].items()))
    statement_items = "".join(f"<li>{esc(str(s))}</li>" for s in record["statements"])
    baseline_file = provenance_files(record["candidate_version"])[1]
    head = ("<!DOCTYPE html>\n<html lang='en'>\n<head>\n<meta charset='utf-8'>\n"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
            f"<title>OAIF {esc(str(record['candidate_version']))} candidate surface</title>\n"
            "<style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem auto;max-width:62rem;"
            "padding:0 1rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;"
            "padding:.25rem .5rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,"
            "monospace}h2{margin-top:2rem}.note{border-left:4px solid #b00;padding:.5rem 1rem;"
            "background:#fff4f4}nav{border-bottom:1px solid #ccc;padding-bottom:.5rem;"
            "margin-bottom:1rem;font-size:.9em}</style>\n</head>\n<body>\n")
    title = (f"<h1>OAIF {esc(str(record['candidate_version']))} candidate surface</h1>\n"
             f"<p>Candidate state <strong>{esc(str(record['candidate_state']))}</strong>; reference "
             f"implementation version <code>{esc(str(record['oaif_version']))}</code>; published "
             f"revision <code>{esc(str(record['commit']))}</code>. Generated by "
             f"<code>{esc(str(this['generated_by']))}</code> with Python "
             f"<code>{esc(this['toolchain']['python_version_banner'])}</code>. Machine-readable "
             "form: <a href='/status.json'><code>status.json</code></a>.</p>\n")
    note = ("<div class='note'><p>This surface records no approval. It names no reviewer, approver "
            f"or decision date (<code>human_decision: {esc(str(this['human_decision']))}</code>) and "
            "does not evaluate the verification verdict "
            f"(<code>{esc(str(this['verification_verdict']))}</code>).</p></div>\n")
    gates = (f"<h2>Gate record ({counts['gates']} gates, copied verbatim)</h2>\n<p>Values are copied "
             f"unchanged from <a href='/{esc(GATES_FILE)}'><code>{esc(GATES_FILE)}</code></a> at the "
             "published revision. The freeze manifest is served at "
             f"<a href='/{esc(baseline_file)}'><code>{esc(baseline_file)}</code></a>.</p>\n"
             f"<table><thead><tr><th>gate</th><th>value</th></tr></thead><tbody>{gate_rows}"
             "</tbody></table>\n")
    profiles = (f"<h2>Reference implementation ({counts['profiles']} declared profiles)</h2>\n"
                f"<table><thead><tr><th>exercise category</th><th>declared names</th></tr></thead>"
                f"<tbody>{group_rows}</tbody></table>\n"
                "<h2>Binding catalog counts</h2>\n<table><thead><tr><th>measure</th>"
                f"<th>value</th></tr></thead><tbody>{binding_rows}</tbody></table>\n")
    artifacts = (f"<h2>Published artifacts ({counts['artifacts']} repository files, "
                 f"{counts['bytes']} bytes)</h2>\n<p>Each file is pinned by SHA-256 here and in "
                 "<a href='/status.json'><code>status.json</code></a>. A generated file carries "
                 "<code>generated</code> instead of a repository source.</p>\n"
                 "<table><thead><tr><th>site path</th><th>sha256</th><th>bytes</th></tr></thead>"
                 f"<tbody>{artifact_rows}</tbody></table>\n"
                 f"<h2>Canonical schema identities ({counts['identities']})</h2>\n<p>Each declared "
                 "<code>$id</code> is served at the exact address it names:</p>\n"
                 f"<ul>{identity_items}</ul>\n")
    limits = ("<h2>What this record does not assert</h2>\n<p>Nothing published here is: "
              + ", ".join(esc(str(s)) for s in this["records_no"]) + ".</p>\n"
              "<h2>Statements carried by the record</h2>\n<ul>" + statement_items + "</ul>\n")
    # One navigation for the whole surface, so a reader reaches any audience's view from the entry
    # point. The pages themselves are listed with their digests in the artifact table above.
    nav = ("<nav>" + " &middot; ".join(f"<a href='/{esc(path)}'>{esc(label)}</a>"
                                       for path, label in VIEW_NAV) + "</nav>\n")
    return (head + nav + title + note + gates + profiles + artifacts + limits
            + "</body>\n</html>\n").encode("utf-8")


def view_shell(title: str, audience: str, body: str, record: dict[str, Any]) -> bytes:
    """Render one role view inside the shared surface shell.

    The shell carries the navigation, the revision the view was derived from and the record's own
    limits, so no role page can be read as an approval and no page restates another's navigation.
    Every value is escaped and every number is measured, so a second generation at the same
    revision on the same interpreter is byte-identical.
    """
    esc = html.escape
    this = record["this_record"]
    nav = " &middot; ".join(f"<a href='/{esc(path)}'>{esc(label)}</a>" for path, label in VIEW_NAV)
    limits = ", ".join(esc(str(s)) for s in this["records_no"])
    return (
        "<!DOCTYPE html>\n<html lang='en'>\n<head>\n<meta charset='utf-8'>\n"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
        f"<title>OAIF {esc(str(record['candidate_version']))} &mdash; {esc(title)}</title>\n"
        f"<style>{VIEW_STYLE}</style>\n</head>\n<body>\n"
        f"<nav>{nav}</nav>\n"
        f"<h1>{esc(title)}</h1>\n"
        f"<p>{esc(audience)}</p>\n"
        f"<p>OAIF {esc(str(record['candidate_version']))} candidate; candidate state "
        f"<strong>{esc(str(record['candidate_state']))}</strong>; derived from published revision "
        f"<code>{esc(str(record['commit']))}</code> by "
        f"<code>{esc(str(this['generated_by']))}</code>.</p>\n"
        "<div class='note'><p>This view records no approval. It names no reviewer, approver or "
        f"decision date (<code>human_decision: {esc(str(this['human_decision']))}</code>) and does "
        "not evaluate the verification verdict "
        f"(<code>{esc(str(this['verification_verdict']))}</code>).</p></div>\n"
        f"{body}"
        f"<h2>What this record does not assert</h2>\n<p>Nothing published here is: {limits}.</p>\n"
        "</body>\n</html>\n").encode("utf-8")


def register_view(record: dict[str, Any], rows: list[dict[str, str]]) -> bytes:
    """The whole committed obligation register, rendered once and deep-linked by every other view."""
    esc = html.escape
    table = "".join(
        f"<tr id='{esc(row['id'])}'><td><code>{esc(row['id'])}</code></td>"
        f"<td>{esc(row['obligation'])}</td><td>{esc(row['evidence'])}</td></tr>"
        for row in rows)
    body = (
        "<p>This is the entire committed obligation register rendered as a table: "
        f"<strong>{len(rows)}</strong> obligations, each carrying its identifier, its proposed "
        "obligation and its evidence column. The source is "
        "<a href='/specification/requirements.md'><code>specification/requirements.md</code></a>, "
        "which stays authoritative; this page restates nothing and adds no obligation.</p>"
        "<p>The evidence column describes evidence scope, never product acceptance. Where that "
        "column records independent or target-level qualification as pending or not run, this view "
        "carries the same words and widens them nowhere.</p>"
        "<p>What an obligation normatively requires is stated separately, as one clause per "
        "identifier, in <a href='/specification/core.md'><code>specification/core.md</code></a> "
        "section 7. <a href='/views/architects.html'>The architect view</a> publishes that join; "
        "<a href='/views/managers.html'>the manager view</a> publishes the gate distribution; "
        "<a href='/views/engineers.html'>the engineer view</a> publishes the derivation corpus; "
        "<a href='/views/suppliers.html'>the supplier view</a> publishes the binding catalog.</p>"
        f"<h2>Obligation register ({len(rows)} rows)</h2>\n"
        "<table><thead><tr><th>identifier</th><th>proposed obligation</th>"
        f"<th>evidence / assessment</th></tr></thead><tbody>{table}</tbody></table>")
    return view_shell("Obligation register",
                      "For every reader: OEM, supplier, vendor, engineer, architect and manager.",
                      body, record)


def managers_view(record: dict[str, Any]) -> bytes:
    """Gate record as a measured distribution, which no committed file states.

    The verbatim gate table and the catalog and profile counts are already on the surface page and
    are not repeated here. This view adds only how many gates carry each recorded value and how
    many of those record no satisfied state.
    """
    esc = html.escape
    gates = record["gates"]
    counts = gate_value_counts(gates)
    distribution = "".join(f"<tr><td><code>{esc(value)}</code></td><td>{count}</td></tr>"
                           for value, count in counts.items())
    unsatisfied = sum(count for value, count in counts.items()
                      if value.startswith("NOT_") or value == "BLOCKED")
    body = (
        f"<p>The candidate carries <strong>{len(gates)}</strong> gates. Their values are copied "
        "verbatim from "
        "<a href='/governance/release-gates.json'><code>governance/release-gates.json</code></a> "
        "and tabled in full on the <a href='/index.html'>surface page</a>. This view states only "
        "the distribution of those values.</p>"
        f"<p><strong>{unsatisfied}</strong> of {len(gates)} gates carry a value beginning with "
        f"<code>NOT_</code> or equal to <code>BLOCKED</code>. The remaining "
        f"<strong>{len(gates) - unsatisfied}</strong> carry a recorded value. Neither figure is an "
        "approval, a normative admission or a release authorization.</p>"
        "<table><thead><tr><th>recorded value</th><th>gates carrying it</th></tr></thead>"
        f"<tbody>{distribution}</tbody></table>"
        "<h2>What a reader should take from this</h2>"
        "<p>Nothing in this repository admits, certifies or authorizes a release. Admission "
        "requires the documented gates and a decision record made outside this repository. A green "
        "consolidated verification run records only that the repository tests passed on one "
        "revision; it is not independent review, normative admission, production qualification or "
        "release authorization.</p>"
        "<p>Catalog and profile counts are on the <a href='/index.html'>surface page</a>. To read "
        "what the obligations require, start at "
        "<a href='/views/register.html'>the obligation register</a>.</p>")
    return view_shell("Gate record and adoption",
                      "For managers and OEM executives: what is recorded, and what is still open.",
                      body, record)


def architects_view(record: dict[str, Any], rows: list[dict[str, str]],
                    clauses: dict[str, str]) -> bytes:
    """The join of the obligation register to the normative clause that states it."""
    esc = html.escape
    join = "".join(
        "<tr><td><a href='/views/register.html#"
        f"{esc(row['id'])}'><code>{esc(row['id'])}</code></a></td>"
        f"<td>{esc(clauses[row['id']])}</td>"
        f"<td>{len(EVIDENCE_TOKEN.findall(row['evidence']))}</td></tr>"
        for row in rows)
    modal_counts = {token: sum(1 for clause in clauses.values() if token in clause)
                    for token in ("MUST NOT", "MUST", "MAY")}
    modal_rows = "".join(f"<tr><td><code>{esc(token)}</code></td><td>{count}</td></tr>"
                         for token, count in modal_counts.items())
    body = (
        "<p>Section 7 of <a href='/specification/core.md'>"
        "<code>specification/core.md</code></a> states one normative clause per obligation "
        "identifier, and <a href='/specification/requirements.md'>"
        "<code>specification/requirements.md</code></a> records one evidence column per "
        "identifier. This view publishes the join, which neither file publishes: clause against "
        "identifier against the number of test functions the evidence column cites.</p>"
        "<table><thead><tr><th>identifier</th><th>normative clause</th>"
        "<th>test functions cited as evidence</th></tr></thead>"
        f"<tbody>{join}</tbody></table>"
        "<h2>Modal vocabulary in the clause register</h2>"
        "<p>Counted over the clauses above. A clause containing <code>MUST NOT</code> also "
        "contains <code>MUST</code>, so those two rows are not disjoint.</p>"
        "<table><thead><tr><th>token</th><th>clauses containing it</th></tr></thead>"
        f"<tbody>{modal_rows}</tbody></table>"
        "<p>Meeting a clause is not established by this repository's exit code. Profile "
        "composition and seam rules are stated in "
        "<a href='/specification/profiles.md'><code>specification/profiles.md</code></a> and are "
        "not restated here.</p>"
        "<p>The full evidence column is not reproduced on this page; the register carries it in "
        "full, and each identifier above links to its row.</p>")
    return view_shell("Obligation to clause join",
                      "For architects: what each obligation normatively requires, and what "
                      "evidences it.",
                      body, record)


def engineers_view(record: dict[str, Any]) -> bytes:
    """The derivation corpus and how an implementation is scored against it offline."""
    esc = html.escape
    corpus = conformance_corpus()
    counts = corpus["counts"]
    vectors = "".join(
        f"<tr><td><code>{esc(vector['vector'])}</code></td>"
        f"<td><a href='/conformance/{esc(vector['path'])}'>{esc(vector['outcome'])}</a></td>"
        f"<td><code>{esc(vector['reader'])}</code></td><td>{vector['octets']}</td>"
        f"<td><code>{esc(vector['sha256'])}</code></td></tr>"
        for vector in sorted(corpus["vectors"], key=lambda item: item["vector"]))
    rules = "".join(f"<li>{esc(str(rule))}</li>" for rule in corpus["normalization_rules"])
    body = (
        "<p>Everything here is offline and needs nothing from this repository but the published "
        "bytes. The corpus is "
        "<a href='/conformance/manifest.json'><code>conformance/manifest.json</code></a>, served "
        "with its own README and every vector.</p>"
        f"<p>Corpus <code>{esc(corpus['corpus'])}</code>; status "
        f"<code>{esc(corpus['status'])}</code>; <strong>{counts['total']}</strong> vectors, "
        f"<strong>{counts['accept']}</strong> accepted and <strong>{counts['refuse']}</strong> "
        "refused.</p>"
        f"<p>Digest input is {esc(corpus['digest_input'])}.</p>"
        f"<h2>Normalization rules</h2>\n<ul>{rules}</ul>"
        f"<h2>Disclaimer carried verbatim</h2>\n<p>{esc(corpus['disclaimer'])}</p>"
        f"<h2>Vectors ({counts['total']})</h2>\n"
        "<table><thead><tr><th>vector</th><th>outcome</th><th>reader</th><th>octets</th>"
        f"<th>sha256</th></tr></thead><tbody>{vectors}</tbody></table>"
        "<h2>Where the rest lives</h2>"
        "<p>The authoring checker's command surface is documented in "
        "<a href='/specification/engineering-guide.md'>"
        "<code>specification/engineering-guide.md</code></a>. Review-value validation rules are in "
        "<a href='/specification/review-values.md'>"
        "<code>specification/review-values.md</code></a>. Canonical schema identities and the "
        "SHA-256 of every published artifact are on the <a href='/index.html'>surface page</a> and "
        "are not repeated here.</p>"
        "<p>This view renders the corpus. It scores nothing and asserts that no implementation "
        "conforms to it.</p>")
    return view_shell("Checking an implementation offline",
                      "For engineers and integrators: the published derivation corpus and the "
                      "rules it pins.",
                      body, record)


def view_cell(value: Any) -> str:
    """Render one committed value, carrying a JSON null through verbatim.

    The binding catalog declares ``profile: null`` for entries that are planned and not tested.
    Rendering that as an empty cell would read as an omission the reader cannot see, so the
    committed value is shown instead of being blanked or replaced by an invented label.
    """
    return "<code>null</code>" if value is None else html.escape(str(value))


def suppliers_view(record: dict[str, Any]) -> bytes:
    """The committed binding catalog as delivered, unfiltered, each entry carrying its own state."""
    catalog = binding_catalog()
    rows = "".join(
        "<tr>"
        f"<td><code>{view_cell(entry['id'])}</code></td><td>{view_cell(entry['name'])}</td>"
        f"<td>{view_cell(entry['layer'])}</td><td>{view_cell(entry['state'])}</td>"
        f"<td>{view_cell(entry['evidence_basis'])}</td><td>{view_cell(entry['profile'])}</td>"
        f"<td>{view_cell(entry['qualification_state'])}</td>"
        f"<td>{view_cell(entry['scope'])}</td></tr>"
        for entry in sorted(catalog["entries"], key=lambda item: item["id"]))
    esc = html.escape
    body = (
        f"<p>Scope, carried verbatim: {esc(catalog['scope'])}</p>"
        f"<p>Every one of the <strong>{len(catalog['entries'])}</strong> committed entries is "
        "rendered below. No filtering is applied: a subset chosen by region, layer or profile "
        "would silently drop an obligation a given supplier may own, so the whole register is "
        "published and each entry carries its own state.</p>"
        "<p>A <code>null</code> profile is the value the committed entry carries, shown as "
        "recorded; it is not an omission and no label is substituted for it.</p>"
        "<h2>Binding catalog</h2>\n"
        "<table><thead><tr><th>identifier</th><th>name</th><th>layer</th><th>state</th>"
        "<th>evidence basis</th><th>profile</th><th>qualification state</th><th>scope</th>"
        f"</tr></thead><tbody>{rows}</tbody></table>"
        "<h2>What a supplier is asked to do</h2>"
        "<p>Aggregate catalog counts, including completion and the fully qualified count, are on "
        "the <a href='/index.html'>surface page</a> and are not repeated here. The qualification "
        "and review-value procedures are documented in "
        "<a href='/specification/engineering-guide.md'>"
        "<code>specification/engineering-guide.md</code></a> and "
        "<a href='/specification/review-values.md'>"
        "<code>specification/review-values.md</code></a>. An independent implementation can be "
        "scored against the corpus in <a href='/views/engineers.html'>the engineer view</a>.</p>"
        "<p>No row here implies production certification, and no row is a qualification.</p>")
    return view_shell("What a supplier is expected to deliver",
                      "For suppliers, vendors and tiers: the binding register as committed.",
                      body, record)


def suggest_view(record: dict[str, Any]) -> bytes:
    """The single participation lane: a suggestion is a proposal, never an edit."""
    esc = html.escape
    baseline_file = provenance_files(record["candidate_version"])[1]
    body = (
        "<p>A suggestion is a proposal, not an edit. Every tracked file is pinned by SHA-256 in "
        f"<a href='/{esc(baseline_file)}'><code>{esc(baseline_file)}</code></a> and in "
        "<a href='/status.json'><code>status.json</code></a>, so changing a published file changes "
        "the inventory the freeze record pins; the record must be regenerated in the same change "
        "and the surface republished. Nothing is admitted by publishing a page, by commenting on "
        "an issue or by submitting a suggestion.</p>"
        "<h2>How to propose</h2>"
        f"<p>Open an issue at <a href='{esc(REPOSITORY_URL)}/issues'>"
        f"{esc(REPOSITORY_URL)}/issues</a>, or send a pull request against the integration branch. "
        "Use the template below so a reviewer can see which obligation, if any, the proposal "
        "touches.</p>"
        "<h2>Intake template</h2>\n"
        "<pre>role: OEM | supplier | vendor | engineer | architect | manager\n"
        "obligation: OAIF2-NNN, or 'new obligation proposed'\n"
        "proposal: what should change, stated as one obligation\n"
        "rationale: the use case that requires it\n"
        "evidence offered: what you can measure, and on what target\n"
        "impact: which published files, schemas or gates this would touch</pre>"
        "<h2>What happens to a suggestion</h2>"
        "<p>It enters the governance queue. Admission requires the documented gates and a decision "
        "record made outside this repository; an obligation is not admitted because it was "
        "proposed, and a page on this site is not a route to admission.</p>"
        "<p>Nothing submitted here is reviewed, approved or adopted by submitting it.</p>")
    return view_shell("Proposing a change",
                      "For every reader: one lane for suggestions, whatever the role.",
                      body, record)


def role_views(record: dict[str, Any], rows: list[dict[str, str]],
               clauses: dict[str, str], published: set[str]) -> dict[str, bytes]:
    """Render every role view, and refuse a link to a path the surface does not serve.

    A role view is only useful if a reader can follow it. Each internal link is resolved against
    the paths the surface actually publishes, so a renamed or unpublished target fails the build
    instead of publishing a dead reference.
    """
    views = {
        f"{VIEWS_DIR}/register.html": register_view(record, rows),
        f"{VIEWS_DIR}/managers.html": managers_view(record),
        f"{VIEWS_DIR}/architects.html": architects_view(record, rows, clauses),
        f"{VIEWS_DIR}/engineers.html": engineers_view(record),
        f"{VIEWS_DIR}/suppliers.html": suppliers_view(record),
        f"{VIEWS_DIR}/suggest.html": suggest_view(record),
    }
    if sorted(views) != sorted(f"{VIEWS_DIR}/{name}" for name in ROLE_VIEWS):
        fail("status", "the rendered role views are not the declared set")
    for rel, raw in sorted(views.items()):
        for target in VIEW_LINK_RX.findall(raw.decode("utf-8")):
            if not target.startswith("/"):
                continue
            path = target[1:].split("#", 1)[0].split("?", 1)[0]
            if path and path not in published:
                fail("status", f"{rel}: link to /{path}, which the surface does not serve")
    return views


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


def build(commit: str) -> tuple[dict[str, Any], list[tuple[str, bytes]]]:
    """Return (status record, [(published path, exact bytes)]) for one revision."""
    require_commit(commit)
    gates = gate_record()
    files, blobs, identities, citations = surface(gates["candidate_version"])
    record = {
        "format": SITE_FORMAT,
        "oaif_version": __version__,
        "candidate_version": gates["candidate_version"],
        "candidate_state": gates["status"],
        "commit": commit,
        "gates": gates["gates"],
        "profiles": profile_counts(),
        "bindings": binding_counts(),
        "published": {
            "base_url": PAGES_BASE_URL + "/",
            "canonical_schema_ids": [identities[path] for path in sorted(identities)],
            "files": files,
            "file_count": len(files),
            "index_path": INDEX_FILE,
            "status_path": STATUS_FILE,
            "total_bytes": sum(item["bytes"] for item in files),
        },
        "document_citations": citations,
        "this_record": {
            "derived_from": ["oaif/__init__.py", GATES_FILE,
                             provenance_files(gates["candidate_version"])[1], "oaif/catalog.py",
                             "bindings/catalog.json", "schemas/", "specification/"],
            "generated_by": "oaif/status.py from committed repository state at build time",
            "human_decision": "NONE_RECORDED",
            "records_no": list(NOT_ASSERTED),
            "revision_source": "commit supplied by the publishing workflow",
            "toolchain": toolchain_identity(),
            "verification_verdict": "NOT_EVALUATED_BY_THIS_RECORD",
        },
        "statements": [
            f"OAIF {__version__} is a review candidate; the gate values above are copied "
            f"verbatim from {GATES_FILE} at commit {commit} and are not restated, softened or "
            "reinterpreted here.",
            "A passing consolidated verification verdict records only that the repository tests "
            "ran green on one revision. It is not independent review, normative admission, "
            "production qualification or release authorization.",
            "Dependency and SDK versions named by this repository are exact-pinned test inputs, "
            "not a supply-chain qualification of any package.",
            "No artifact published here is signed, and nothing published here is an approval.",
        ],
    }
    # The landing page is generated rather than committed, so it carries no repository source.
    # It is rendered from the record above, then added to the manifest before serialisation so
    # status.json describes exactly the built surface, including the page itself.
    # Role views are rendered from the same derived state and joined to the obligation register
    # and the clause register, so a reader reaches every audience's page from one build. They are
    # added to the manifest before the landing page renders, because that page lists every
    # published artifact by path and SHA-256 and must therefore describe the views it links to.
    # The link check runs against the paths this surface will actually serve.
    rows = obligation_rows()
    clauses = normative_clauses(rows)
    published = set(blobs) | {INDEX_FILE, STATUS_FILE} | {f"{VIEWS_DIR}/{name}" for name in ROLE_VIEWS}
    for rel, raw in role_views(record, rows, clauses, published).items():
        blobs[rel] = raw
        files.append({"bytes": len(raw), "generated": "oaif/status.py", "path": rel,
                      "sha256": hashlib.sha256(raw).hexdigest()})
    index_raw = landing_page(record)
    blobs[INDEX_FILE] = index_raw
    files.append({"bytes": len(index_raw), "generated": "oaif/status.py", "path": INDEX_FILE,
                  "sha256": hashlib.sha256(index_raw).hexdigest()})
    files.sort(key=lambda item: item["path"])
    total_bytes = sum(item["bytes"] for item in files)
    if len(files) > MAX_SITE_FILES:
        fail("status", f"published file count exceeds {MAX_SITE_FILES}")
    if total_bytes > MAX_SITE_BYTES:
        fail("status", f"published surface exceeds {MAX_SITE_BYTES} bytes")
    record["published"]["file_count"] = len(files)
    record["published"]["total_bytes"] = total_bytes
    payload = canonical(record) + b"\n"
    return record, [(item["path"], blobs[item["path"]]) for item in files] + [(STATUS_FILE, payload)]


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oaif.status",
        description="Generate the OAIF candidate status record and Pages surface from committed "
                    "repository state. This asserts no approval of anything.")
    parser.add_argument("--commit", required=True, help="40-hex revision being published")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--site", metavar="DIR", help="write the derived surface into DIR")
    mode.add_argument("--check-site", metavar="DIR", help="prove DIR matches the derived surface")
    args = parser.parse_args(argv)
    try:
        record, files = build(args.commit)
        if args.site:
            write_site(args.site, files)
            print(f"OAIF surface built for {args.commit}: {len(files)} files under {args.site}")
        elif args.check_site:
            count = verify_site(args.check_site, record, files)
            print(f"OAIF surface verified for {args.commit}: {count} files match the record")
        else:
            sys.stdout.buffer.write(canonical(record) + b"\n")
        return 0
    except InvalidContract as exc:
        print(f"OAIF status generation refused: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        # Every site this CLI touches is a filesystem path the caller or the repository
        # supplied, so an unreadable directory, a write into a full or read-only destination
        # and a census that cannot be walked are all reachable here. They are refusals like
        # any other: the documented prefix on stderr and exit 2, never an interpreter
        # traceback that buries the reason under frames.
        print(f"OAIF status generation refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    # A refusal message quotes filesystem error text and caller-supplied paths, which the
    # console's locale encoding may not be able to render; the record itself is written to
    # sys.stdout.buffer as bytes and is unaffected. Reconfigure both text streams so a
    # refusal can always be printed instead of raising UnicodeEncodeError from the message.
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
