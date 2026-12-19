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
from .contract import InvalidContract, MAX_BYTES, ROOT, canonical, fail, load, read_local_schema

PAGES_BASE_URL = "https://zarc-labs.github.io/OAIF"
SITE_FORMAT = "oaif.site-status/2"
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
    path = ROOT / GATES_FILE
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


def read_published(rel: str) -> bytes:
    """Exact bytes of one committed regular file, bounded and never through a link."""
    source = ROOT / rel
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
    for name in sorted(os.listdir(ROOT / SCHEMA_DIR)):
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
        source = ROOT / PurePosixPath(child)
        if source.is_symlink():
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
        for name in sorted(os.listdir(ROOT / directory)):
            rel = f"{directory}/{name}"
            if not (ROOT / rel).is_file() or (ROOT / rel).is_symlink():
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
            source = ROOT / rel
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
            if source.is_dir():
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
            if not os.path.isfile(source):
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
            "background:#fff4f4}</style>\n</head>\n<body>\n")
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
    return (head + title + note + gates + profiles + artifacts + limits + "</body>\n</html>\n"
            ).encode("utf-8")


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
    root, target = ROOT.resolve(), given.resolve()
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
    for path in sorted(out.rglob("*")):
        rel = path.relative_to(out).as_posix()
        # Before any is_dir() test: a link is refused whatever it points at, so a symlinked
        # directory cannot hide its contents from the census the record claims to prove.
        if os.path.islink(path):
            fail("status", f"{rel}: only regular files may be published")
        if path.is_dir():
            continue
        present[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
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


if __name__ == "__main__":
    raise SystemExit(main())
