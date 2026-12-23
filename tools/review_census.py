#!/usr/bin/env python3
"""Regenerate the line-level review census for a named revision, as a committed CSV record.

Why this tool exists
--------------------
The reconstruction directive's section 12 criterion A01 asks for artifact accounting, a *line-level*
review and a disposition per tracked artifact. ``collection-4.0.0/review-census-2f2a57f.csv`` is the
instrument that carries the line-level part, taken at the reconstruction baseline ``2f2a57f``: 483
data rows over the 483 paths that revision tracked (``git ls-tree -r --name-only 2f2a57f | wc -l``).
Nothing since has re-run that census, so at ``b3ee4be`` the record still says "483 files were inspected
line by line" while that revision tracks 634 paths (``git ls-files | wc -l``) -- a shortfall of 151 paths
whose blobs no line-level record describes. This generator closes that gap by producing the same
instrument over a whole tree, and it is committed so the published CSV can be re-derived by a reader
rather than trusted.

This tool records a *measurement*. It holds no disposition, no reviewer identity and no verdict: the
``method`` column states which mechanical inspection was actually run over each blob, which is what
the original instrument meant and nothing more.

Columns
-------
Exactly the header of the 2f2a57f instrument, in that order, so the two records are comparable::

    path,git_blob_sha1,bytes,lines,format,method,trailing_whitespace_lines,marker_candidates

* ``path`` -- the repository-relative POSIX path as ``git ls-tree`` reports it, rows sorted by the
  UTF-8 bytes of that path. The published 2f2a57f file is *not* sorted as a whole: its first 449 rows
  are the parent tree's paths in sorted order and its last 34 -- exactly the 34 paths ``2f2a57f`` adds
  over its parent ``ecc57329`` -- are appended out of that order, which is why this generator imposes
  one order rather than inheriting the old one.
* ``git_blob_sha1`` -- the SHA-1 of the *blob object*, never of a working-copy file. It is read from
  ``git ls-tree -r -z <rev>`` and then confirmed a second, independent way: the same path is resolved
  through ``git cat-file --batch`` as ``<rev>:<path>`` and the returned object id must agree. A
  disagreement is a refusal, not a rounding error.
* ``bytes`` -- the blob's byte length, from the same object, so a checkout that rewrites line endings
  cannot move the figure.
* ``lines`` -- ``LF``-terminated line count, with a final line that has no ``LF`` still counted. This
  reproduces ``grep -c "^"`` over the blob, which is what the 2f2a57f figures match: ``.gitattributes``
  4 lines / 252 bytes and ``.coveragerc`` 112 lines / 8262 bytes.
* ``format`` -- ``text`` when the blob decodes as UTF-8, ``binary`` when it does not. Measured at both
  relevant revisions the count of non-UTF-8 blobs is 0, so every row reads ``text`` here; the
  ``binary`` branch is a forward-looking refusal to invent a line scan, and it is unreached at these
  revisions rather than proven unnecessary.
* ``method`` -- the closed vocabulary of the original instrument, earned rather than inferred from the
  extension alone: ``UTF-8 line scan`` for every text blob, ``UTF-8 line scan; JSON parse`` when a
  ``.json`` blob parses with ``json.loads``, ``UTF-8 line scan; Python AST`` when a ``.py`` blob parses
  with ``ast.parse``, and ``byte census only`` for a blob that is not UTF-8. A ``.json`` or ``.py`` blob
  that fails to parse is refused outright, because recording the parse that did not happen would put
  an inspection in a published record that no code ran. ``.jsonl`` is scanned line by line and is not
  counted as a JSON parse -- the 2f2a57f instrument's ``.json``-only rule is kept so the two records
  stay comparable.
* ``trailing_whitespace_lines`` -- lines matching ``[ \t]+$`` after the UTF-8 decode.
* ``marker_candidates`` -- lines beginning with the literal conflict markers ``<<<<<<<``, ``=======``
  or ``>>>>>>>``. This is the documented literal pattern, not a general merge-conflict detector: the
  2f2a57f census reports 0 for it and this generator reproduces that 0, while a looser scan of the
  same blobs finds ``<`` and ``>`` in prose and markup (SECURITY.md and an XML example), which is
  exactly why the pattern stays narrow.

Line endings: blob bytes versus working-copy bytes
--------------------------------------------------
The census is read from git objects, so a CRLF checkout and an LF blob are never confused: the working
copy is not opened at all. ``.gitattributes`` declares ``* text=auto eol=lf``, so on a host that
normalises, the checkout bytes can differ from the blob while the recorded ``bytes``/``lines`` stay the
blob's. ``oaif.baseline.file_identity`` is the repository's exact-byte identity helper and it is
read-only (``lstat``, one read, ``fstat`` recheck, hash -- it writes nothing), but it hashes the path it
is given, which for the freeze walk is the working copy; that is the wrong input for this record, so
this tool reads blobs through git plumbing instead of calling that helper. The paired gate
``tests/test_review_census.py`` proves the distinction on a synthesized CRLF blob whose working copy and
object differ. Output is always written with ``LF`` -- the file is written in binary mode from encoded
bytes, never through a text-mode write, because this machine's default would emit CRLF and the
freeze-integrity gates refuse that.

Exclusions
--------------
A record cannot carry its own identity: the SHA-1 of the CSV is a function of the row that would state
it. So the census excludes its own output path, exactly as ``oaif/baseline.py:304`` excludes the freeze
manifest from the inventory it pins. ``governance/baseline-4.0.0.json`` is excluded for the same reason
in the other direction, and it is a measured constraint rather than a preference: the freeze manifest
is built over committed bytes (``refuse_build_artifacts`` then ``status --porcelain``), so it is always
the last path a wave rewrites; a census row naming its blob would be stale at the commit that publishes
the manifest, and re-publishing the census after that would move the blob the manifest pins. Neither
record can be last, so the cycle is stated instead of hidden.

Two more paths join that list on 2026-12-23, at the first re-publication, which is the commit that
measured them. The census record is named for the revision it measures, so a re-publication renames it:
the tree loses ``review-census-<old>.csv`` and gains ``review-census-<new>.csv`` in one commit. Every
census-shaped path is therefore excluded, not only the file being written, or the record would describe
a path no revision after its own carries. And ``governance/normative-status.json`` is excluded because
its key set is the tracked set -- ``tests/test_normative_status.py`` refuses both a row for a path the
tree does not track and a tracked path with no row -- so the same commit that renames the census must
rewrite the register, which changes the very blob the census would pin. This is the identical deadlock
the freeze manifest documents, arriving through a second record.

The cost of the exemption is stated plainly: the census covers every tracked path except three derived
records -- the live census family under ``governance/relocation/``,
``governance/baseline-4.0.0.json`` and ``governance/normative-status.json`` -- so at the tip it holds
642 rows where the tree tracks 645 paths, and the historical ``collection-4.0.0/`` census of 2f2a57f
keeps its own row because nothing rewrites it. Each exempt record is pinned instead by a gate that reads
it directly: ``tests/test_freeze_integrity.py`` for the manifest,
``tests/test_normative_status.py`` for the register, and the gates below for the census family. Nothing
is left described by no record.


Publishing sequence, which the paired gate depends on: the commit that lands content is the revision the
census measures; the next commit rewrites exactly the census CSV plus the register the rename forces,
and the register's own blob is outside what the census pins for that reason. The freeze manifest is
re-pinned after the census, which is the ordering the paragraph above records.


Determinism
-----------
Given the same revision and the same output path the bytes are identical: the enumeration comes from
two git tree reads that are fixed by the object ids in the commit, the row order is a total sort on the
path bytes, no field is drawn from the filesystem clock, the environment or the working copy, and no
column is a float. ``--check`` re-derives the census and compares it with the committed file instead of
writing it.

Usage::

    python tools/review_census.py                      # HEAD of this checkout -> stdout
    python tools/review_census.py 2f2a57f              # any named revision -> stdout
    python tools/review_census.py --out PATH.csv       # write the record (LF)
    python tools/review_census.py REV --out PATH.csv   # write the record for REV
    python tools/review_census.py REV --out PATH.csv --check   # compare, write nothing

Exit codes: ``0`` the census was produced, or ``--check`` found agreement; ``1`` ``--check`` found the
committed file disagreeing with what the revision yields; ``2`` the request is unusable -- an
unreadable revision, a path shape this record cannot encode, a blob that refuses to parse under the
extension that claims it does, a build artifact beside the tree, or an output path outside the
repository. A refusal never writes.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
HEADER = ("path", "git_blob_sha1", "bytes", "lines", "format", "method",
          "trailing_whitespace_lines", "marker_candidates")
GIT_PROBE_SECONDS = 120
TRAILING_WHITESPACE = re.compile(r"[ \t]+$")
CONFLICT_MARKER = re.compile(r"\A(<{7}|={7}|>{7})")
SCAN_ONLY = "UTF-8 line scan"
JSON_PARSE = SCAN_ONLY + "; JSON parse"
PYTHON_AST = SCAN_ONLY + "; Python AST"
BYTE_CENSUS = "byte census only"
METHODS = (SCAN_ONLY, JSON_PARSE, PYTHON_AST, BYTE_CENSUS)
# The root-level shapes a build or an install leaves beside the tree, copied from
# oaif/baseline.py:27. A census taken while they are present would describe a tree the reader cannot
# reproduce, so the same refusal the freeze walk makes is made here.
BUILD_ARTIFACT_PATTERNS = ("build", "dist", "*.egg-info")


class Refused(Exception):
    """An unusable request. Raised before any byte is written; the tool never writes on refusal."""


def git(root: Path, *args: str) -> bytes:
    """One read-only git plumbing call, bounded, with the command named in the refusal."""
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True,
                              timeout=GIT_PROBE_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused(f"git {' '.join(args)}: {exc}") from exc
    if done.returncode != 0:
        raise Refused(f"git {' '.join(args)} exited {done.returncode}: "
                      f"{done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def refuse_build_artifacts(root: Path) -> None:
    """Refuse a tree carrying an untracked build shape, as the freeze walk does."""
    for pattern in BUILD_ARTIFACT_PATTERNS:
        for found in sorted(root.glob(pattern)):
            raise Refused(f"build artifact beside the tree: {found.name}")


def resolve(root: Path, revision: str) -> str:
    """The single commit a census is addressed to, or a refusal naming what the revision was not."""
    out = git(root, "rev-parse", "--verify", "--quiet", revision + "^{commit}").strip()
    if not out:
        raise Refused(f"revision does not resolve to one commit object: {revision!r}")
    text = out.decode("ascii", "replace")
    if not re.fullmatch(r"[0-9a-f]{40}", text):
        raise Refused(f"unexpected rev-parse answer for {revision!r}: {text!r}")
    return text


def tree_rows(root: Path, commit: str) -> list[tuple[str, str]]:
    """(path, blob sha1) per blob in the commit, refusing shapes the record cannot hold."""
    raw = git(root, "ls-tree", "-r", "-z", commit)
    rows: list[tuple[str, str]] = []
    for record in (r for r in raw.split(b"\x00") if r):
        meta, _, path = record.partition(b"\t")
        fields = meta.split(b" ")
        mode, kind = fields[0], fields[1]
        name = path.decode("utf-8", "surrogateescape")
        if kind != b"blob":
            raise Refused(f"{name}: tree entry is {kind.decode()}, not a blob; a submodule or link "
                          "has no blob bytes for a line scan to describe")
        if mode not in (b"100644", b"100755"):
            raise Refused(f"{name}: unsupported tree mode {mode.decode()}")
        if any(ch in name for ch in ("\n", "\r", "\t", '"', ",", "\\")) or not name.isascii():
            raise Refused(f"{name}: path shape this comma-separated record cannot encode without a "
                          "quoting rule the published census does not declare")
        rows.append((name, fields[2].decode("ascii")))
    rows.sort(key=lambda row: row[0].encode("utf-8"))
    return rows


def blobs(root: Path, commit: str, rows: list[tuple[str, str]]) -> list[bytes]:
    """Blob bytes for each path, with every object id confirmed against a second resolution."""
    if not rows:
        raise Refused("the measured tree holds no blobs; an empty census attests nothing")
    spec = "".join(f"{commit}:{path}\n" for path, _ in rows).encode("utf-8")
    try:
        done = subprocess.run(["git", "cat-file", "--batch", "--buffer"], cwd=root, input=spec,
                              capture_output=True, timeout=GIT_PROBE_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused(f"git cat-file --batch: {exc}") from exc
    if done.returncode != 0:
        raise Refused("git cat-file --batch exited "
                      f"{done.returncode}: {done.stderr.decode('utf-8', 'replace').strip()}")
    data, pos, payloads = done.stdout, 0, []
    for path, sha1 in rows:
        end = data.find(b"\n", pos)
        if end < 0:
            raise Refused(f"git cat-file --batch answered short at {path}")
        head = data[pos:end].decode("ascii", "replace").split(" ")
        pos = end + 1
        if len(head) < 3 or head[1] != "blob":
            raise Refused(f"{path}: git cat-file --batch reported {head[:2]!r}, not a blob")
        if head[0] != sha1:
            raise Refused(f"{path}: ls-tree says blob {sha1} and cat-file resolves the same path to "
                          f"{head[0]}; the tree cannot be attested from two answers")
        size = int(head[2])
        payload = data[pos:pos + size]
        if len(payload) != size:
            raise Refused(f"{path}: blob truncated at {len(payload)} of {size} bytes")
        pos += size + 1
        payloads.append(payload)
    return payloads


def count_lines(payload: bytes) -> int:
    """LF-terminated line count, with an unterminated final line still counted."""
    if not payload:
        return 0
    return payload.count(b"\n") + (0 if payload.endswith(b"\n") else 1)


def inspect(path: str, payload: bytes) -> tuple[str, str, int, int]:
    """(format, method, trailing-whitespace lines, marker candidates) -- what this run actually read."""
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return "binary", BYTE_CENSUS, 0, 0
    lines = text.split("\n")
    trailing = sum(1 for line in lines if TRAILING_WHITESPACE.search(line))
    markers = sum(1 for line in lines if CONFLICT_MARKER.match(line))
    if path.endswith(".json"):
        try:
            json.loads(text)
        except ValueError as exc:
            raise Refused(f"{path}: a .json blob that does not parse cannot be credited with "
                          f"a JSON parse in a published record ({exc})") from exc
        return "text", JSON_PARSE, trailing, markers
    if path.endswith(".py"):
        try:
            ast.parse(text, filename=path)
        except (SyntaxError, ValueError) as exc:
            raise Refused(f"{path}: a .py blob that does not parse cannot be credited with "
                          f"a Python AST scan in a published record ({exc})") from exc
        return "text", PYTHON_AST, trailing, markers
    return "text", SCAN_ONLY, trailing, markers


#: The freeze manifest, excluded from every census for the structural reason in the module docstring:
# it is the record that pins this one's bytes, so no ordering of commits can let the two name each
# other's blobs. Named here rather than inlined so the paired gate asserts the same single path.
FREEZE_MANIFEST = "governance/baseline-4.0.0.json"

#: The normative classification register, excluded for the same structural reason in the other
# direction. Its key set is the tracked set (``tests/test_normative_status.py`` refuses a row for a
# path the tree does not track and a tracked path with no row), and this record's own path is in that
# set, so publishing a census under a new name forces the register to be rewritten in the same commit
# -- which changes the register's blob, which is the blob the census would have pinned. Neither record
# can be last. Added 2026-12-23 with the first re-publication, which is the commit that measured this.
NORMATIVE_STATUS = "governance/normative-status.json"

#: Every live census path, not only the record being written. The name carries the revision it
# measures, so a re-publication renames the file; a census that pinned its predecessor would be
# describing a path the tree no longer tracks. Scoped to the directory the live record occupies, so
# ``collection-4.0.0/review-census-2f2a57f.csv`` -- a historical instrument nobody rewrites -- keeps its
# own row and stays described by the record that extends it.
CENSUS_DIR = "governance/relocation/"
CENSUS_NAME = re.compile(r"\Areview-census-[0-9a-f]{7,40}\.csv\Z")


def is_derived_record(path: str) -> bool:
    """Whether a path is one of the records a re-publication must rewrite alongside this one."""
    if path in (FREEZE_MANIFEST, NORMATIVE_STATUS):
        return True
    directory, _, name = path.rpartition("/")
    return directory + "/" == CENSUS_DIR and bool(CENSUS_NAME.match(name))



def build(root: Path, revision: str, exclude: str | None) -> list[list[str]]:
    """Every row of the census for one revision, as already-formatted fields, self-exclusion applied."""
    commit = resolve(root, revision)
    rows = tree_rows(root, commit)
    payloads = blobs(root, commit, rows)
    table = []
    for (path, sha1), payload in zip(rows, payloads):
        fmt, method, trailing, markers = inspect(path, payload)
        table.append([path, sha1, str(len(payload)), str(count_lines(payload)),
                      fmt, method, str(trailing), str(markers)])
    if exclude is not None:
        table = [row for row in table if row[0] != exclude]
    table = [row for row in table if not is_derived_record(row[0])]
    if not table:
        raise Refused("the census is empty after the self-exclusion and the derived-record exclusions")
    return table


def render(table: list[list[str]]) -> str:
    """The whole document: header, rows, one LF after every line, no CR anywhere."""
    for row in table:
        if len(row) != len(HEADER):
            raise Refused(f"row has {len(row)} fields, not {len(HEADER)}")
        if row[5] not in METHODS:
            raise Refused(f"method outside the declared vocabulary: {row[5]!r}")
    return "\n".join([",".join(HEADER), *(",".join(row) for row in table)]) + "\n"


def normalize_target(root: Path, declared: str) -> tuple[Path, str]:
    """Resolve an output path inside the repository, refusing every escape, and give its POSIX form."""
    candidate = Path(declared)
    if candidate.is_absolute() or "\\" in declared or ".." in PurePosixPath(declared).parts:
        raise Refused(f"output must be a repository-relative POSIX path, not {declared!r}")
    target = (root / candidate).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise Refused(f"output resolves outside the repository: {declared!r}") from exc
    if target.exists() and (target.is_symlink() or not stat.S_ISREG(os.lstat(target).st_mode)):
        raise Refused(f"output is not a regular file: {declared!r}")
    return target, target.relative_to(root.resolve()).as_posix()


def produce(root: Path, revision: str, out: str | None, check: bool) -> int:
    """Write or check the census for one revision, and report the figures it measured."""
    relative = None
    target = None
    if out is not None:
        target, relative = normalize_target(root, out)
    table = build(root, revision, exclude=relative)
    encoded = render(table).encode("utf-8")
    if target is None:
        sys.stdout.buffer.write(encoded)
        return 0
    if check:
        short = resolve(root, revision)[:7]
        if not target.is_file():
            print(f"absent: {relative} is not in the tree", file=sys.stderr)
            return 1
        if target.read_bytes() != encoded:
            print(f"drift: {relative} is not what a census re-derived from {short} yields",
                  file=sys.stderr)
            return 1
        print(f"ok: {relative} matches a census re-derived from {short} at {len(table)} rows",
              file=sys.stderr)
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    print(f"wrote {relative}: {len(table)} rows for revision "
          f"{resolve(root, revision)[:7]}", file=sys.stderr)
    return 0


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(prog="review_census", description=__doc__.splitlines()[0])
    made.add_argument("revision", nargs="?", default="HEAD",
                      help="revision to measure (default: HEAD of this checkout)")
    made.add_argument("--out", help="repository-relative CSV to write or check")
    made.add_argument("--check", action="store_true",
                      help="compare the committed file with what the revision yields; write nothing")
    made.add_argument("--root", default=str(ROOT), help="repository root to measure (for tests)")
    return made


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path(args.root).resolve()
    if not (root / ".git").exists():
        raise Refused(f"not a repository root: {root}")
    refuse_build_artifacts(root)
    revision = resolve(root, "HEAD" if args.revision in ("", ".") else args.revision)
    return produce(root, revision, args.out, args.check)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Refused as why:
        print(f"review_census: refused: {why}", file=sys.stderr)
        sys.exit(2)
