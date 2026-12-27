"""Integrity check for the owner-directed, non-normative candidate freeze.

The freeze attests the tracked inventory only: the census is ``tracked_paths()``, so ``build/``,
``dist/`` and ``*.egg-info/`` -- the shapes ``.gitignore`` hides -- are outside the pinned set
while an interpreter importing from a tree that carries them can still read bytes no record pins.
``verify`` and ``build`` therefore refuse to run while any such artifact is present, and the
verify verdict names its scope, so the attested set and the importable set cannot differ silently.
Ignored residue the census can neither pin nor safely refuse -- compiled caches, a directory a
relocation left behind -- is named in the same verdict under ``unattested_residue``, so a clean
report is a measurement rather than a silence.
"""
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any
from . import GRAMMAR_IDENTITY, __version__
from .catalog import summary
from .contract import ROOT, InvalidContract, data_path, fail, load, repo_root, structural

MANIFEST = f"governance/baseline-{__version__}.json"  # addressed by release, not by grammar
COUNTS = ("catalog_entries", "executable_slices", "wire_slices", "model_slices",
          "native_slices", "planned_not_tested", "fully_qualified")
# The root-level shapes a build or an install leaves beside the tree. None is tracked (the census
# is `git ls-files`), so each is importable-or-shadowable bytes the freeze never attests.
BUILD_ARTIFACT_PATTERNS = ("build", "dist", "*.egg-info")
# The manifest excludes itself, so it is necessarily written after the run that settles the tree it
# describes. The keys below are named for what they are: the last verdict that settled and can be
# measured, not a verdict about the revision this manifest freezes.
RELATION_EQUAL = "EQUAL_TO_FROZEN_REVISION"
RELATION_ANCESTOR = "STRICT_ANCESTOR_OF_FROZEN_REVISION"
RELATION_DIVERGENT = "DIVERGENT_FROM_FROZEN_REVISION"
RELATION_UNDETERMINED = "UNDETERMINED_HISTORY_ABSENT"
VERDICT_RELATIONS = (RELATION_EQUAL, RELATION_ANCESTOR, RELATION_DIVERGENT, RELATION_UNDETERMINED)
_HEX40 = re.compile(r"[0-9a-f]{40}")
# Read-only git plumbing in this module measured ~0.035s per call on the campaign host, so the
# bound below leaves three orders of magnitude: a fire means a stalled git (an index.lock held by
# another process, a credential helper waiting on a terminal), not a busy machine. A stall is
# refused rather than read as absence -- `cat-file -e` answering late is not evidence that a
# commit object is missing, and an ancestry verdict derived from a hung probe would be invented.
GIT_PROBE_SECONDS = 30


def file_identity(path: str | Path, limit: int | None = None, where: str = "baseline") -> dict[str, Any]:
    """One exact-byte identity (SHA-256 of the read bytes plus that byte count).

    This is the single byte-identity implementation shared by the freeze walk
    here and by the canonical digest index (``oaif/digest_index.py``), so a
    recorded ``sha256``/``size`` pair means the same measurement wherever it
    appears: ``lstat`` classification refusing a link or a non-regular file, an
    optional declared read ceiling, one read of the bytes, then a re-check of the
    same descriptor so a file that moved underneath the read is refused instead
    of recorded. The ceiling is applied only where a caller declares one: the
    index keeps its authoring bound, the freeze walk covers a set enumerated by
    ``git ls-files`` and passes none. Symlink refusal relies on ``lstat``
    classification, which is not equivalent on every platform; that is a stated
    limit, not a claim of support. A digest binds bytes, it authenticates nobody
    (specification/assurance.md: "A hash binds bytes, not identity").
    """
    target = path if isinstance(path, Path) else Path(path)
    try:
        info = os.lstat(target)
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            fail(where, "only regular non-symlink files are readable")
        if limit is not None and info.st_size > limit:
            fail(where, "file exceeds the declared size limit")
        with open(target, "rb") as stream:
            raw = stream.read() if limit is None else stream.read(limit + 1)
            after = os.fstat(stream.fileno())
    except OSError as exc:
        raise InvalidContract(f"{where}: not readable: {exc.strerror}") from exc
    if limit is not None and len(raw) > limit:
        fail(where, "file exceeds the declared size limit")
    if (len(raw) != info.st_size or after.st_size != info.st_size
            or after.st_mtime_ns != info.st_mtime_ns):
        fail(where, "file changed during reading")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}


def _git_rc(*args: str) -> int:
    """Exit status of a bounded read-only git call; a missing object is a status, never a crash."""
    try:
        return subprocess.run(["git", *args], cwd=repo_root(), capture_output=True,
                              timeout=GIT_PROBE_SECONDS).returncode
    except subprocess.TimeoutExpired:
        fail("baseline", f"git {' '.join(args)} exceeded its {GIT_PROBE_SECONDS}s bound: a stalled "
                         "plumbing call is not evidence that an object is absent, so the ancestry "
                         "question is refused instead of answered from a hung probe")


def _commit_exists(revision: object) -> bool:
    """True when this checkout can read the commit object, without concluding anything if not."""
    if not isinstance(revision, str) or not _HEX40.fullmatch(revision):
        return False
    return _git_rc("cat-file", "-e", revision + "^{commit}") == 0


def _is_ancestor(earlier: str, later: str) -> bool | None:
    """``None`` unless both commits are readable; otherwise git's own ancestor verdict."""
    if not _commit_exists(earlier) or not _commit_exists(later):
        return None
    return _git_rc("merge-base", "--is-ancestor", earlier, later) == 0


def verdict_relation(verdict_revision: object, source_revision: object) -> str:
    """Derive what the cited run can legitimately attest, from the two revisions alone or from git.

    The equality is computable in any checkout; the ancestor and divergent readings need both commit
    objects, and a shallow clone that lacks them reports ``UNDETERMINED_HISTORY_ABSENT`` instead of
    reaching for a conclusion it cannot support.
    """
    if not isinstance(verdict_revision, str) or not _HEX40.fullmatch(verdict_revision) \
            or not isinstance(source_revision, str) or not _HEX40.fullmatch(source_revision):
        return RELATION_UNDETERMINED
    if verdict_revision == source_revision:
        return RELATION_EQUAL
    ancestor = _is_ancestor(verdict_revision, source_revision)
    if ancestor is None:
        return RELATION_UNDETERMINED
    return RELATION_ANCESTOR if ancestor else RELATION_DIVERGENT


def _refuse_unattesting_relation(relation: str, verdict_revision: str, source_revision: str) -> None:
    """A run outside this lineage attests nothing about the frozen tree, so it cannot be cited."""
    if relation == RELATION_DIVERGENT:
        fail("baseline", f"cited verdict run settled on {verdict_revision}, which neither is nor "
                         "descends from the frozen revision, so no CI result at this lineage attests "
                         "it")


def recheck_verdict_relation(report: dict[str, Any]) -> dict[str, Any]:
    """Check the cited run's relationship to the frozen revision, and refuse what cannot attest it.

    Two readings are always available and are checked unconditionally: the equality the record
    publishes must be the equality the two recorded revisions give, and a record may not cite a run
    that sits outside this lineage. The ancestor reading needs both commit objects, so a shallow
    checkout reports ``history_present: False`` instead of inventing a verdict.
    """
    verdict = report["last_settled_verdict_revision"]
    source = report["source_revision"]
    recorded_flag = report["verdict_at_source_revision"]
    recorded_relation = report["verdict_revision_relation"]
    if recorded_relation not in VERDICT_RELATIONS:
        fail("baseline", f"verdict relation {recorded_relation!r} is outside the closed set")
    if not isinstance(recorded_flag, bool):
        fail("baseline", "verdict_at_source_revision must be the derived boolean, not a stated token")
    if recorded_flag is not (verdict == source):
        fail("baseline", "the record claims the cited run settled at the frozen revision it does not "
                         f"name: {verdict} against {source}")
    relation = verdict_relation(verdict, source)
    _refuse_unattesting_relation(recorded_relation, verdict, source)
    if relation != RELATION_UNDETERMINED and relation != recorded_relation:
        fail("baseline", f"this checkout derives {relation} between the cited run and the frozen "
                         f"revision, not the recorded {recorded_relation}")
    return {"relation": relation, "history_present": relation != RELATION_UNDETERMINED}


def refuse_build_artifacts() -> None:
    """Refuse a tree whose importable bytes can differ from the attested tracked bytes.

    The freeze pins ``tracked_paths()`` only, so a ``build/``, ``dist/`` or ``*.egg-info/``
    directory at the root is a set of bytes an interpreter can import (or a stale copy can
    shadow) that no record pins. Refusing here -- before any verdict is printed or any manifest
    is written -- is what keeps the attested set and the importable set from differing silently;
    CI runs this through ``baseline-verify``, so a hosted run cannot pass over such a tree.
    """
    present = sorted({path.name for pattern in BUILD_ARTIFACT_PATTERNS
                      for path in ROOT.glob(pattern)})
    if present:
        fail("baseline", "build artifacts sit beside the frozen tree: " + ", ".join(present)
                         + "; the freeze attests tracked files only, so bytes an interpreter can "
                           "import that the record does not pin would let the attested set and "
                           "the importable set differ silently; remove them and re-run")


RESIDUE_SAMPLE_BOUND = 12  # named, not enumerated without limit: a cache walk can be thousands deep


def unattested_residue(root: Path | None = None) -> dict[str, Any]:
    """Name the working-tree bytes the tracked census cannot see, instead of passing over them.

    ``tracked_paths()`` answers ``git ls-files``, so anything ``.gitignore`` hides is outside the
    pinned set by construction: an interpreter walking ``sys.path`` can still import an old
    ``__pycache__`` entry, and a directory a finished relocation left behind (the retired
    ``collection-4.0.0/`` of owner decision G-2 is that shape) sits beside the tree while the
    freeze calls the tree clean. ``refuse_build_artifacts`` above keeps refusing the three
    installable root shapes; this census reports the residue it cannot refuse without failing on
    bytes the reading process itself creates. Reporting is the minimum an honest scope statement
    can do: it names what the attestation does not cover.
    """
    base = ROOT if root is None else Path(root)
    # Values are deliberately heterogeneous -- one int, one sample-bound int, two lists -- so the
    # literal's inferred type was ``dict[str, object]`` and every mutation of a member
    # (``+= 1``, ``len(...)``, ``.append(...)``) was an error under the gate's own flags. The published
    # shape is unchanged; this states it.
    residue: dict[str, Any] = {"compiled_count": 0, "compiled_sample": [],
                               "sample_bound": RESIDUE_SAMPLE_BOUND,
                               "untracked_top_level_trees": []}
    for dirpath, dirnames, filenames in os.walk(base):
        if ".git" in dirnames:
            dirnames.remove(".git")
        for name in dirnames:
            if name == "__pycache__":
                residue["compiled_count"] += 1
                if len(residue["compiled_sample"]) < RESIDUE_SAMPLE_BOUND:
                    residue["compiled_sample"].append(
                        (Path(dirpath) / name).relative_to(base).as_posix())
        for name in filenames:
            if name.endswith((".pyc", ".pyo")):
                residue["compiled_count"] += 1
                if len(residue["compiled_sample"]) < RESIDUE_SAMPLE_BOUND:
                    residue["compiled_sample"].append(
                        (Path(dirpath) / name).relative_to(base).as_posix())
    tracked = set(tracked_paths())
    for child in sorted(p for p in base.iterdir() if p.is_dir() and p.name != ".git"):
        prefix = child.name + "/"
        if not any(path == child.name or path.startswith(prefix) for path in tracked):
            residue["untracked_top_level_trees"].append(child.name)
    return residue


VERIFICATION_LEDGER = "governance/verification.md"
# A ledger row is a markdown table line whose first cell links exactly one hosted Actions run.
# That is the same shape tests/test_freeze_integrity.py reads; restated here because the freeze
# module may not import the test package. The binding matters: a pointer move and its ledger row
# were landed apart at 36dcbb215, and that single omission accounted for three suite failures.
_LEDGER_ROW = re.compile(r"^\|\s*\[[0-9]+\]\((?:https://[^)]*?/)?actions/runs/(?P<run>[0-9]+)\)\s*\|")


def ledger_verdict_rows() -> list[tuple[int, str]]:
    """``(run, revision)`` for every hosted-run row the verification ledger carries.

    A row whose revision cell names no 40-hex commit yields an empty string, so an unrecorded
    revision reads as a mismatch rather than as a silently absent row.
    """
    path = data_path(*PurePosixPath(VERIFICATION_LEDGER).parts)
    if not path.is_file():
        fail("baseline", f"{VERIFICATION_LEDGER} is absent, so the settled verdict this record "
                         "cites has no ledger to be cross-checked against")
    rows: list[tuple[int, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _LEDGER_ROW.match(line)
        if not match:
            continue
        cells = [cell.strip() for cell in line.split("|")][2:]
        # The guard and the dereference were two separate searches, so the checker could not see that
        # the second one cannot return None and reported a union-attr error on ``.group``. One binding
        # says what the code means: no cells or no match both produce the empty revision.
        hit = _HEX40.search(cells[0]) if cells else None
        revision = hit.group(0) if hit is not None else ""
        rows.append((int(match.group("run")), revision))
    return rows


def refuse_unledged_verdict(report: dict[str, Any]) -> None:
    """Refuse a record whose cited verdict run the ledger does not carry, revision and all.

    ``build`` is necessarily a hand invocation with measured values, and ``write`` calls ``verify``
    before a single byte lands, so this is the one step that can bind the two files: a re-pin that
    moves ``last_settled_verdict_run`` without its ledger row is refused here rather than surfacing
    as test failures three commits later.
    """
    cited = report.get("last_settled_verdict_run", report.get("prior_ci_run"))
    if cited is None:
        fail("baseline", "the freeze record cites no settled verdict run, so nothing binds it to "
                         "the ledger")
    rows = ledger_verdict_rows()
    named = [revision for run, revision in rows if run == cited]
    if len(named) != 1:
        fail("baseline", f"the cited run {cited} is recorded in {len(named)} rows of "
                         f"{VERIFICATION_LEDGER}, not exactly one: the pointer moved without its "
                         "ledger row, so no step states what that run measured")
    recorded = report.get("last_settled_verdict_revision")
    if recorded is not None and named[0] != recorded:
        fail("baseline", f"the ledger row for run {cited} records revision {named[0]!r} while the "
                         f"record cites {recorded!r}; the citation and its row have drifted apart")


def verify(report: dict[str, Any] | None = None) -> dict[str, Any]:
    refuse_build_artifacts()
    if report is None:
        report = load(data_path(MANIFEST))
    structural(report, "baseline.schema.json")
    derived = recheck_verdict_relation(report)
    refuse_unledged_verdict(report)
    paths = [entry["path"] for entry in report["files"]]
    if paths != sorted(set(paths)) or MANIFEST in paths:
        fail("baseline", "duplicate, unsorted or self-referential artifact inventory")
    # Byte equality alone cannot see a row that was dropped or invented: a record missing a
    # tracked file verifies clean while pinning less than the repository. The census is the same
    # `git ls-files` walk the builder uses, so the record and the tree are compared as sets.
    listed = set(paths)
    tracked = set(tracked_paths()) - {MANIFEST}
    if listed != tracked:
        fail("baseline", "freeze inventory is not the tracked inventory: omitted "
                         + (",".join(sorted(tracked - listed)) or "none") + ", untracked "
                         + (",".join(sorted(listed - tracked)) or "none"))
    for entry in report["files"]:
        path = PurePosixPath(entry["path"])
        if path.is_absolute() or path.as_posix() != entry["path"] or any(
            x in ("..", ".", ".git") for x in path.parts
        ) or "\\" in entry["path"]:
            fail("baseline", "invalid repository-relative artifact path")
        for index in range(1, len(path.parts) + 1):
            # Each step is a resolver path, so the link walk and the file it lands on are
            # addressed the same way the rest of the freeze reads the tree.
            if data_path(*path.parts[:index]).is_symlink():
                fail("baseline", "symbolic link in frozen artifact path")
        current = data_path(*path.parts)
        if not current.is_file():
            fail("baseline", f"missing artifact {entry['path']}")
        identity = file_identity(current, None, "baseline")
        if identity["sha256"] != entry["sha256"] or identity["size"] != entry["size"]:
            fail("baseline", f"artifact changed: {entry['path']}")
    counts = summary()
    if report["counts"] != {key: counts[key] for key in COUNTS}:
        fail("baseline", "catalog coverage differs from freeze record")
    gates = load(data_path("governance/release-gates.json"))
    if gates["status"] != report["status"] or not release_grant_is_recorded(gates):
        fail("baseline", "unexpected release gate status; see release_grant_is_recorded")
    return {"status": "FROZEN_REVIEW_CANDIDATE", "files_verified": len(paths),
            "counts": report["counts"], "release_eligibility": "BLOCKED",
            # The verdict names what it attests: the tracked inventory, never the build shapes
            # .gitignore hides, so a reader cannot infer coverage the record does not carry.
            "attested_scope": "TRACKED_FILES_ONLY",
            # The tracked census cannot see ignored bytes, so the verdict says what it found there
            # instead of implying the residue-free case. See unattested_residue's docstring.
            "unattested_residue": unattested_residue(),
            "verdict_revision_relation": report["verdict_revision_relation"],
            "verdict_relation_rechecked": derived["history_present"]}


def _git(*args: str, stdin: bytes | None = None) -> bytes:
    try:
        return subprocess.run(["git", *args], cwd=repo_root(), check=True, input=stdin,
                              capture_output=True, timeout=GIT_PROBE_SECONDS).stdout
    except FileNotFoundError:
        fail("baseline", "git is required: the freeze inventory is the tracked inventory this "
                         "repository reports, and only git can enumerate it")
    except subprocess.TimeoutExpired:
        fail("baseline", f"git {' '.join(args)} exceeded its {GIT_PROBE_SECONDS}s bound: the tracked "
                         "inventory could not be enumerated, and a census that never completed "
                         "would attest a tree this module did not read")
    except subprocess.CalledProcessError as exc:
        # A non-zero git status usually means the working directory is not a repository at all
        # (exit 128); name the command so the reader sees which census could not be taken.
        fail("baseline", f"git {' '.join(args)} exited {exc.returncode}: "
                         f"{exc.stderr.decode('utf-8', 'replace').strip()[:200]}")


def tracked_paths() -> tuple[str, ...]:
    """Every repository-relative POSIX path the repository tracks, sorted.

    This is the one census of repository content: the freeze walk and the published
    surface both enumerate through it, so ``__pycache__`` and other host-created paths
    are absent from each by construction rather than by an exclusion list.

    The census gates on being auditable before it returns, because two empty results read
    as success to its callers. ``verify`` compares the record against this set, so a census
    that names nothing makes every recorded row look untracked and, worse, a record with no
    rows at all compares clean against it; ``build`` turns the census into the rows and would
    write a manifest pinning nothing, which ``write`` then verifies before publishing it. An
    absent ``git`` and a directory that is not a repository already exit non-zero and are
    refused by ``_git``. What did not fail was a root sitting inside somebody else's working
    tree -- the shape a wheel installed into a virtualenv under a checked-out project takes --
    where ``git ls-files`` exits 0 with no output, and a repository whose index is empty does
    the same. ``--show-prefix`` separates the first: it is empty exactly at the top level of
    the tree the census claims to describe, and a non-empty prefix means the walk covers a
    subdirectory of an enclosing repository whose paths it would report, so neither an
    enclosing tree nor an empty index can attest a freeze.
    """
    prefix = _git("rev-parse", "--show-prefix").decode("utf-8", "replace").strip()
    if prefix:
        fail("baseline", f"the freeze census must be taken at the root of the working tree it "
                         f"describes, but git reports {ROOT} as {prefix!r} inside an enclosing "
                         "repository; its tracked inventory is not this project's")
    paths = tuple(sorted(p for p in _git("ls-files", "-z").decode().split("\0") if p))
    if not paths:
        fail("baseline", "git ls-files reported no tracked paths: an empty census cannot attest a "
                         "freeze, and a manifest compared against nothing would certify whatever "
                         "rows it carries")
    return paths


def _refuse_host_rewritten_bytes(files: list[dict[str, Any]]) -> None:
    """Refuse to mint a pin that a compliant checkout cannot reproduce.

    The walk above digests the bytes on disk, and ``.gitattributes`` declares
    ``text=auto eol=lf``, so the freeze is only attested if the two readings are the
    same bytes. Neither check ahead of this one establishes that. Staging runs the clean
    filter, so a working copy carrying CRLF is filed as LF and the two shapes then read as
    equal to one another from that commit on, and the status refusal consults the index
    stat cache before it re-hashes a path. Measured that way at run 51770569839: a review
    candidate pinned one governance document at 20,401 bytes -- its CRLF working copy --
    while the object the repository holds, and therefore every hosted checkout, carries
    20,166. The manifest verified clean on the host that minted it, and the freeze step of
    the verdict job refused it everywhere else.

    ``git hash-object --no-filters --stdin-paths`` hashes the raw bytes of each path and
    ``git ls-files -s`` reports the object the index would check out, both in one call,
    so the two agree exactly when the disk bytes are already what a checkout produces.
    A disagreement is refused at the mint rather than left to be discovered as a red
    gate, and an unreadable census is refused too -- a probe that returned nothing is a
    measurement failure, not a clean verdict.
    """
    paths = [entry["path"] for entry in files]
    if not paths:
        # ``tracked_paths`` refuses an empty census, and this walk excludes only the manifest it
        # writes, so an empty list arrives only from a census stubbed to one path. Nothing is
        # asserted about a tree this function was not given, and ``verify`` holds the pin set open.
        return
    listed = _git("ls-files", "-s", "-z").decode("utf-8", "replace").split("\0")
    indexed: dict[str, str] = {}
    for record in listed:
        if not record or "\t" not in record:
            continue
        meta, _, path = record.partition("\t")
        fields = meta.split()
        if len(fields) >= 2:
            indexed[path] = fields[1]
    if any(not _HEX40.fullmatch(oid) for oid in indexed.values()):
        fail("baseline", "git ls-files -s reported a malformed blob id, so the pin census could "
                         "not be checked against the index")
    missing = [p for p in paths if p not in indexed]
    if missing:
        fail("baseline", f"the freeze walk pinned paths the index does not carry: {missing[:3]}")
    if any("\n" in p for p in paths):
        fail("baseline", "a tracked path containing a newline cannot be censused line-by-line by "
                         "git hash-object --stdin-paths; the comparison is refused rather than "
                         "skipped")
    digested = _git("hash-object", "--no-filters", "--stdin-paths",
                    stdin=("\n".join(paths) + "\n").encode("utf-8")).decode("utf-8").split("\n")
    digested = [line.strip() for line in digested if line.strip()]
    if len(digested) != len(paths):
        fail("baseline", f"git hash-object answered for {len(digested)} of {len(paths)} pinned "
                         "paths: an incomplete byte census cannot attest that the pins are "
                         "reproducible")
    drift = [paths[i] for i, oid in enumerate(digested)
             if not _HEX40.fullmatch(oid) or oid != indexed[paths[i]]]
    if drift:
        fail("baseline", f"{len(drift)} pinned file(s) differ on disk from the object the index "
                         f"would check out: {drift[:3]}. Their digests would bind host-local bytes "
                         "rather than frozen content; restore them from git (the attribute file "
                         "declares eol=lf) and build again")


def build(verdict_run: int, verdict_tests: int, verdict_revision: str,
          revision: str | None = None) -> dict[str, Any]:
    """Rebuild the freeze manifest for the checked-out bytes.

    The cited verdict facts describe one settled hosted run, so all three must arrive from a
    measurement: the run identifier, the test count read from that run's own job log, and the commit
    that run checked out. The manifest excludes itself and is necessarily written after the run it
    can cite, so ``verdict_at_source_revision`` and ``verdict_revision_relation`` are derived here
    from the two revisions rather than supplied: the record states plainly whether the cited run
    settled at the revision it freezes, and a run outside this lineage is refused outright.
    """
    refuse_build_artifacts()
    for name, value in (("last_settled_verdict_run", verdict_run),
                        ("last_settled_verdict_tests", verdict_tests)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            fail("baseline", f"{name} must be a measured positive integer")
    if not isinstance(verdict_revision, str) or not _HEX40.fullmatch(verdict_revision):
        fail("baseline", "last_settled_verdict_revision must be the 40-hex commit the cited run "
                         "settled on, read from that run's own head_sha")
    if _git("status", "--porcelain", "--untracked-files=no").strip():
        fail("baseline", "refusing to pin uncommitted bytes in a tracked file")
    if revision is None:
        revision = _git("rev-parse", "HEAD").decode().strip()
    relation = verdict_relation(verdict_revision, revision)
    _refuse_unattesting_relation(relation, verdict_revision, revision)
    files = []
    for entry in (p for p in tracked_paths() if p != MANIFEST):
        # A tracked path is already normalized by git; the resolver still answers it, so the
        # freeze pins bytes from the tree the resolver attests rather than from a joined literal.
        identity = file_identity(data_path(*PurePosixPath(entry).parts), None, "baseline")
        files.append({"path": entry, "sha256": identity["sha256"],
                      "size": identity["size"]})
    _refuse_host_rewritten_bytes(files)
    counts = summary()
    # The two version categories meet here. MANIFEST above carries the release the freeze attests, so
    # a re-pin is addressed to a candidate; this ``format`` token carries the interface grammar the
    # frozen bytes speak, which a patch release does not move.
    return {"format": f"oaif.baseline/{__version__}", "status": "FROZEN_REVIEW_CANDIDATE",
            "source_revision": revision, "last_settled_verdict_run": verdict_run,
            "last_settled_verdict_tests": verdict_tests,
            "last_settled_verdict_revision": verdict_revision,
            "verdict_at_source_revision": verdict_revision == revision,
            "verdict_revision_relation": relation,
            "counts": {key: counts[key] for key in COUNTS}, "files": files}


def repository_target(declared: object, where: str = "baseline") -> Path:
    """Resolve one caller-supplied target to a path inside the repository, refusing every escape.

    Containment lives here, once, so a future consumer of the target shape cannot forget it: the
    target must be a string and a normalized repository-relative POSIX path, and an absolute,
    backslash, empty, ``.`` or ``..`` shape is a contract violation refused here rather than a
    path this module hands back and lets the caller police. ``data_path`` is the belt-and-braces
    second layer, refusing the same shapes at the resolver itself. Every refusal is an
    ``InvalidContract``, the one type the CLI maps to its exit code, so no argument shape of a
    freeze call escapes as a bare ``TypeError`` or ``ValueError``.
    """
    if not isinstance(declared, str):
        fail(where, "the target must be a repository-relative POSIX path string")
    if os.path.isabs(declared) or "\\" in declared:
        fail(where, "the target must be a repository-relative POSIX path")
    parts = PurePosixPath(declared).parts
    if not parts or any(part in ("", ".", "..") for part in parts) \
            or PurePosixPath(declared).as_posix() != declared:
        fail(where, "the target must be normalized and inside the repository")
    return data_path(*parts)


def write(verdict_run: int, verdict_tests: int, verdict_revision: str,
         revision: str | None = None, out: str | None = None) -> dict[str, Any]:
    manifest = build(verdict_run, verdict_tests, verdict_revision, revision)
    verify(manifest)
    target = repository_target(out or MANIFEST)
    target.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return {"written": str(out or MANIFEST), "files_pinned": len(manifest["files"]),
            "source_revision": manifest["source_revision"],
            "last_settled_verdict_run": verdict_run,
            "last_settled_verdict_tests": verdict_tests,
            "last_settled_verdict_revision": verdict_revision,
            "verdict_revision_relation": manifest["verdict_revision_relation"]}


# The two states this repository's gate record has ever used for the release decision. Named as data so
# the freeze verifier reads the field instead of matching a string it happens to recognise: a third
# value is a refusal, not a pass.
RELEASE_GRANTED = "GRANTED"
RELEASE_WITHHELD = "NOT_GRANTED"
_BARE_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def release_grant_is_recorded(gates: dict[str, Any]) -> bool:
    """Whether the gate record holds a release state this freeze may carry. Both limbs are read.

    ``NOT_GRANTED`` is the candidate state the record carried under owner decision G-4 of 2026-12-23,
    and until 2026-12-26 this predicate asserted that literal inline. Keeping the literal would have
    made ``python -m oaif baseline-verify`` red on the very tree the release fold lands on, because the
    owner reversed G-4's no-tag clause the same day and recorded the grant in
    ``governance/owner-decisions-2026-12-26.md``. Deleting the check would have let any text in that
    field verify. So the grant is read as an act with a record behind it, in the shape
    ``tests/test_release_gates.py::test_granted_gates_require_decision_records`` enforces at the suite
    layer and the publication guard in ``.github/workflows/publish.yml`` enforces at the surface: a
    ``GRANTED`` needs a ``decisions.release_authorization`` entry naming an in-tree ``governance/``
    record that exists on disk, an actor that is not an agent, and a bare ``YYYY-MM-DD`` date. Anything
    else -- an unlisted value, a grant with no entry, a pointer outside the tree or at a file that is
    not there, an agent-shaped actor, a timestamp where a date belongs -- is False, and the freeze
    refuses.

    What this deliberately does not say: the grant authorizes a tag, and it qualifies nothing. The
    verdict above keeps ``release_eligibility`` at ``BLOCKED``, because the gates that decision record's
    section 3 lists stay withheld on evidence rather than on permission, and no verifier can produce
    that evidence by reading the one field the owner moved.
    """
    gates_section = gates.get("gates")
    value = gates_section.get("release_authorization") if isinstance(gates_section, dict) else None
    if value == RELEASE_WITHHELD:
        return True
    if value == "OWNER_WAIVED":
        decisions = gates.get("decisions")
        entry = decisions.get("owner_waivers") if isinstance(decisions, dict) else None
        if not isinstance(entry, dict):
            return False
        record = entry.get("record", "")
        actor = entry.get("actor", "")
        date = entry.get("date", "")
        if not isinstance(record, str) or not record.startswith("governance/") or ".." in record:
            return False
        if not isinstance(actor, str) or not actor or "agent" in actor.lower():
            return False
        if not isinstance(date, str) or not _BARE_DATE.fullmatch(date):
            return False
        return data_path(*PurePosixPath(record).parts).is_file()
    if value != RELEASE_GRANTED:
        return False
    decisions = gates.get("decisions")
    entry = decisions.get("release_authorization") if isinstance(decisions, dict) else None
    if not isinstance(entry, dict):
        return False
    record = entry.get("record", "")
    actor = entry.get("actor", "")
    date = entry.get("date", "")
    if not isinstance(record, str) or not record.startswith("governance/") or ".." in record:
        return False
    if not isinstance(actor, str) or not actor or "agent" in actor.lower():
        return False
    if not isinstance(date, str) or not _BARE_DATE.fullmatch(date):
        return False
    return data_path(*PurePosixPath(record).parts).is_file()
