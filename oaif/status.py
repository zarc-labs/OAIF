"""Derive the published candidate status record from committed repository state.

The public OAIF surface is generated at build time from four real inputs and
nothing else: the declared reference-implementation version
(``oaif.__version__``), the candidate gate record
(``governance/release-gates.json``), the profile and binding-catalog counts
(``oaif.catalog``) and the exact commit the publishing workflow passes in. Every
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
* every repository file that an already-published document cites by relative
  Markdown path is published too, so the candidate specification is not served
  with dead references; a citation to a directory, a missing path or a path
  outside the repository is listed under ``document_citations`` instead of being
  dropped silently;
* nothing else reaches the artifact, and each published file is pinned by
  SHA-256 in the record published beside it.

For a given commit the output is deterministic and byte-identical across runs: no
timestamp, host or environment value is included.

Usage:
    python -m oaif.status --commit <40-hex>                     # record to stdout
    python -m oaif.status --commit <40-hex> --site <dir>        # write the surface
    python -m oaif.status --commit <40-hex> --check-site <dir>  # prove a written surface
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from posixpath import normpath
from typing import Any

from . import __version__
from .catalog import ALL_PROFILES, PROFILE_GROUPS, summary as catalog_summary
from .contract import InvalidContract, MAX_BYTES, ROOT, canonical, fail, load, read_local_schema

PAGES_BASE_URL = "https://zarc-labs.github.io/OAIF"
SITE_FORMAT = "oaif.site-status/2"
GATES_FILE = "governance/release-gates.json"
STATUS_FILE = "status.json"
SCHEMA_DIR = "schemas"
SPEC_DIR = "specification"
MAX_SITE_BYTES = 8 * MAX_BYTES
MAX_SITE_FILES = 512
COMMIT_RX = re.compile(r"\A[0-9a-f]{40}\Z")
LINK_RX = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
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


def surface() -> tuple[list[dict[str, Any]], dict[str, bytes], dict[str, str], dict[str, list[dict[str, str]]]]:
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

    for source_rel, site_rel, artifact_id in declared_identities():
        if publish(site_rel, source_rel, blobs[source_rel], artifact_id):
            identities[site_rel] = artifact_id

    queue = sorted(path for path in entries if path.endswith(".md"))
    scanned = 0
    while queue:
        doc_rel = queue.pop(0)
        scanned += 1
        if scanned > MAX_SITE_FILES:
            fail("status", "document citation closure did not settle")
        for rel in document_citations(blobs[doc_rel], doc_rel):
            source = ROOT / rel
            if rel.startswith("..") or rel.split("/")[0].startswith("."):
                reason = "OUTSIDE_REPOSITORY" if rel.startswith("..") else "HIDDEN_PATH"
                citations["not_published"].append(
                    {"cited_from": doc_rel, "citation": rel, "reason": reason})
                continue
            if rel not in blobs and source.is_dir():
                citations["not_published"].append(
                    {"cited_from": doc_rel, "citation": rel, "reason": "DIRECTORY_NOT_PUBLISHED"})
                continue
            if rel not in blobs and not os.path.isfile(source):
                citations["not_published"].append(
                    {"cited_from": doc_rel, "citation": rel, "reason": "MISSING_IN_REPOSITORY"})
                continue
            if rel not in blobs:
                publish(rel, rel, read_published(rel))
                if rel.endswith(".md"):
                    queue.append(rel)
            citations["published"].append({"cited_from": doc_rel, "citation": rel,
                                           "sha256": entries[rel]["sha256"]})
    return [entries[path] for path in sorted(entries)], blobs, identities, citations


def build(commit: str) -> tuple[dict[str, Any], list[tuple[str, bytes]]]:
    """Return (status record, [(published path, exact bytes)]) for one revision."""
    require_commit(commit)
    gates = gate_record()
    files, blobs, identities, citations = surface()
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
            "status_path": STATUS_FILE,
            "total_bytes": sum(item["bytes"] for item in files),
        },
        "document_citations": citations,
        "this_record": {
            "derived_from": ["oaif/__init__.py", GATES_FILE, "oaif/catalog.py",
                             "bindings/catalog.json", "schemas/", "specification/"],
            "generated_by": "oaif/status.py from committed repository state at build time",
            "human_decision": "NONE_RECORDED",
            "records_no": list(NOT_ASSERTED),
            "revision_source": "commit supplied by the publishing workflow",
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
    payload = canonical(record) + b"\n"
    return record, [(item["path"], blobs[item["path"]]) for item in files] + [(STATUS_FILE, payload)]


def out_dir(dest: str | Path) -> Path:
    """Resolve the output directory and refuse to publish into the repository itself."""
    root, target = ROOT.resolve(), Path(dest).resolve()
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
        if path.is_dir():
            continue
        if os.path.islink(path):
            fail("status", f"{rel}: only regular files may be published")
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
