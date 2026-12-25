#!/usr/bin/env python3
"""Regenerate the packaged release literal from the root ``VERSION`` file, and refuse every other site.

The repository carries several version categories and two of them are written as near-identical
literals: the *release* category, which says which candidate of this repository is packaged, frozen
and announced, and the *interface grammar* category, which says which dialect of the namespace token
``oaif.<kind>/<identity>`` the candidate speaks. A patch release moves the first and must not move the
second. Before that split, a bump to the next patch had to rewrite every grammar token in the tree,
which is the widespread manual editing the owner's version directive forbids.

This tool is the only writer of the release literal. It reads ``VERSION`` at the repository root,
validates it as a semantic version, and rewrites exactly one line: the ``__version__`` binding in
``oaif/__init__.py``, which is the packaged authority because a root file cannot ride in the
distribution (packaging pins a single package and the release-artifact gate refuses a non-Python
member inside it -- see ``docs/versioning.md``). Everything else it finds is reported as preserved,
with the reason, so a run prints the boundary it refused to cross rather than silently implying there
was nothing to cross:

* ``GRAMMAR_IDENTITY`` and every derived grammar token -- an ``oaif.<kind>/<digits>`` spelling -- are
  the grammar category and move only in the commit that changes the grammar;
* historical identifiers (``v1.0.0``, ``v3.0.0``), the freeze-record file name, the interface
  collection directory name and any dated ``governance/`` statement are records of a past decision,
  and rewriting a record would falsify it;
* everything under ``research/`` is a live derivation input whose rows carry their own digests, so an
  edit there is self-refuting;
* prose in ``docs/`` and ``specification/`` may name a release and is not a bound value.

Usage::

    python tools/version_sync.py               # rewrite oaif/__init__.py from VERSION
    python tools/version_sync.py --check       # change nothing; exit 1 when they disagree
    python tools/version_sync.py --root DIR    # operate on another tree (what the suite does)

Exit codes: ``0`` agreement (or a completed rewrite), ``1`` the two authorities disagree under
``--check``, ``2`` the tool refused to act because an input is unusable -- an absent or malformed
``VERSION``, or a package file whose ``__version__`` binding it cannot locate exactly once. A refusal
never writes.

This is authoring-side bookkeeping. It records no approval and verifies nothing about a release: that
is what ``python -m oaif baseline-verify``, the release-gate record and the suite are for.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The release category's own file, and the single packaged line this tool may write.
VERSION_FILE = "VERSION"
AUTHORITY_SITE = "oaif/__init__.py"
GATE_RECORD = "governance/release-gates.json"

# Accepts exactly the shape ``tests/test_version_authority.py`` gates the packaged authority on, so a
# string this tool will write is never one the suite then refuses. A pre-release or build suffix is a
# different claim about a candidate than this repository's records carry, so it is refused here rather
# than accepted and rejected downstream.
SEMVER = re.compile(r"\A(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
# One ``__version__ = "..."`` binding at the start of a line. Two matches is a refusal, not a tie: the
# repository asserts one release authority, and a tool that picked one would be guessing.
AUTHORITY_BINDING = re.compile(r"(?m)^__version__[ \t]*=[ \t]*([\"'])[^\"']*\1[ \t]*$")
# An interface grammar token: the OAIF namespace, an optional kind, then a dotted figure. Anything a
# line carries in this shape belongs to the grammar category, whatever the figure reads.
GRAMMAR_TOKEN = re.compile(r"oaif(?:\.[a-z][a-z0-9-]*)?/[0-9][0-9.]*")
# Spellings that name a past decision rather than a present authority: a tagged historical release, the
# freeze record addressed to a candidate, the interface collection directory, and a dated ``OAIF x.y``
# mention. Each is preserved on the record, not because the tool cannot find it.
HISTORICAL = re.compile(r"\bv[0-9]+\.[0-9]+\.[0-9]+\b|baseline-[0-9][0-9.]*\.json"
                        r"|collection-[0-9][0-9.]*|\bOAIF [0-9]+\.[0-9]+")
# Trees whose contents are never rewrite candidates, and the reason printed for each. Ordered by
# specificity: a grammar token inside ``research/`` reports the derivation-input reason, because that
# is the reason the line survives.
PRESERVED_TREES = (
    ("research", "research/ rows are live derivation inputs carrying their own digests"),
    ("governance", "governance/ entries are dated records of a past decision"),
    ("specification", "specification/ prose names a release rather than binding a version value"),
    ("docs", "docs/ prose names a release rather than binding a version value"),
)
SUFFIXES = (".py", ".json", ".yaml", ".yml", ".md", ".txt", ".rst", ".wit", ".c", ".h")
SKIP_DIRS = {".git", "__pycache__", "build", "dist", ".pytest_cache", ".mypy_cache"}


class Refused(Exception):
    """The tool will not act: an input is absent, malformed or ambiguous. Nothing is written."""


def read_release(root: Path) -> str:
    """The release category as the repository declares it, validated before anything is written."""
    path = root / VERSION_FILE
    if not path.is_file():
        raise Refused(f"{VERSION_FILE} is absent from {path}; the release authority has no source")
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(lines) != 1:
        raise Refused(f"{VERSION_FILE} must carry one version line, found {len(lines)}")
    release = lines[0]
    if not SEMVER.match(release):
        raise Refused(f"{VERSION_FILE} reads {release!r}, which is not MAJOR.MINOR.PATCH")
    return release


def declared_release(root: Path) -> str:
    """The release literal the packaged authority currently binds."""
    source = (root / AUTHORITY_SITE).read_text(encoding="utf-8")
    matches = list(AUTHORITY_BINDING.finditer(source))
    if len(matches) != 1:
        raise Refused(f"{AUTHORITY_SITE} binds __version__ {len(matches)} times; exactly one binding "
                      "is the declared authority and a tool cannot choose between several")
    return re.search(r"[\"']([^\"']*)[\"']", matches[0].group(0)).group(1)


def rewrite_package_literal(source: str, release: str) -> str:
    """Swap the single ``__version__`` literal for ``release``, leaving every other byte as found.

    The point of routing the edit through this function rather than a substitution over the file is
    that the grammar declaration lives in the same file: a sweep for the outgoing figure would move
    ``GRAMMAR_IDENTITY`` with it. Only the matched binding is replaced, so the rest of the module --
    docstring, comments, the grammar constant -- survives character for character.
    """
    matches = list(AUTHORITY_BINDING.finditer(source))
    if len(matches) != 1:
        raise Refused(f"{AUTHORITY_SITE} binds __version__ {len(matches)} times; refusing to guess")
    match = matches[0]
    quote = match.group(1)
    return source[:match.start()] + f'__version__ = {quote}{release}{quote}' + source[match.end():]


def text_files(root: Path):
    """Every tracked-shaped text file in the tree, in a stable order."""
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        if set(path.relative_to(root).parts[:-1]) & SKIP_DIRS:
            continue
        yield path


def classify(root: Path, path: Path, line: str) -> tuple[str, str]:
    """(verdict, reason) for one line that spells the outgoing release.

    ``verdict`` is ``REWRITE`` only for the authority binding itself. Every other spelling is
    ``PRESERVE`` and carries the category or the record status that protects it, so the printed run is
    a census of the boundary rather than an assertion that no boundary was crossed.
    """
    rel = path.relative_to(root).as_posix()
    if rel == AUTHORITY_SITE and AUTHORITY_BINDING.search(line):
        return "REWRITE", f"the packaged release authority, generated from {VERSION_FILE}"
    if rel == AUTHORITY_SITE and "GRAMMAR_IDENTITY" in line:
        return "PRESERVE", "the interface grammar identity; a release bump does not move it"
    for prefix, reason in PRESERVED_TREES:
        if rel == prefix or rel.startswith(prefix + "/"):
            return "PRESERVE", reason
    if GRAMMAR_TOKEN.search(line):
        return "PRESERVE", "an interface grammar token, governed by oaif.GRAMMAR_IDENTITY"
    if HISTORICAL.search(line):
        return "PRESERVE", "a historical identifier naming a past decision"
    return "PRESERVE", "no declared authority site binds this spelling"


def plan(root: Path, release: str, outgoing: str):
    """(sites to rewrite, sites to preserve) as ``path -> (line number, text, reason)`` rows."""
    changed, preserved = [], []
    # A spelling of the outgoing figure, bounded so ``14.x.y`` and ``4.x.y1`` do not count as hits while
    # a freeze-record file name does: a path carrying the release is exactly the site a reader needs
    # told about, and its trailing dot is punctuation rather than a longer version.
    figure = re.compile(r"(?<![\d.])" + re.escape(outgoing) + r"(?![\d])")
    for path in text_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if not figure.search(line):
                continue
            verdict, reason = classify(root, path, line)
            row = (path.relative_to(root).as_posix(), number, line.strip(), reason)
            (changed if verdict == "REWRITE" else preserved).append(row)
    return changed, preserved


def sync(root: Path, check: bool = False) -> int:
    """Bring the packaged release literal to ``VERSION``, or report that it is not there yet."""
    release = read_release(root)
    outgoing = declared_release(root)
    gate = root / GATE_RECORD
    if check and gate.is_file():
        try:
            record = json.loads(gate.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise Refused(f"{GATE_RECORD} cannot be read as a gate record") from exc
        if not isinstance(record, dict) or record.get("candidate_version") != release:
            print(f"drift: {GATE_RECORD} does not name release {release!r} from {VERSION_FILE}; "
                  "prepare new controlled gate evidence, never carry prior approvals forward")
            return 1
    if release == outgoing:
        print(f"agreement: {AUTHORITY_SITE} already binds __version__ = {release!r} "
              f"from {VERSION_FILE}; nothing written")
        return 0
    if check:
        print(f"drift: {VERSION_FILE} declares {release!r} while {AUTHORITY_SITE} binds "
              f"{outgoing!r}; run python tools/version_sync.py")
        return 1
    changed, preserved = plan(root, release, outgoing)
    if len(changed) != 1 or changed[0][0] != AUTHORITY_SITE:
        raise Refused(f"the site census found {len(changed)} rewrite-eligible bindings, expected the "
                      f"single one in {AUTHORITY_SITE}; refusing to write")
    path = root / AUTHORITY_SITE
    path.write_text(rewrite_package_literal(path.read_text(encoding="utf-8"), release),
                    encoding="utf-8", newline="\n")
    print(f"release category: {VERSION_FILE} {outgoing} -> {release}")
    for rel, number, _line, reason in changed:
        print(f"changed  {rel}:{number}  {reason}")
    print(f"preserved {len(preserved)} site(s) in "
          f"{len({row[0] for row in preserved})} file(s); this tool wrote none of them")
    for rel, number, line, reason in preserved:
        print(f"kept     {rel}:{number}  [{reason}]  {line[:72]}")
    return 0


def main(argv=None) -> int:
    """Entry point: parse, act, and turn a refusal into a non-zero exit rather than a traceback."""
    parser = argparse.ArgumentParser(
        description="Regenerate the packaged release literal from the root VERSION file.")
    parser.add_argument("--check", action="store_true",
                        help="report disagreement between VERSION, the packaged authority and the current gate record without "
                             "writing anything (exit 1 when they differ)")
    parser.add_argument("--root", default=str(ROOT),
                        help="repository root to operate on (default: this checkout)")
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    if not (root / AUTHORITY_SITE).is_file():
        print(f"refused: {root} is not a repository root ({AUTHORITY_SITE} is absent)", file=sys.stderr)
        return 2
    try:
        return sync(root, check=arguments.check)
    except Refused as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
