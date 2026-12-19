"""Integrity check for the owner-directed, non-normative candidate freeze."""
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path, PurePosixPath
from .catalog import summary
from .contract import ROOT, InvalidContract, fail, load, structural

MANIFEST = "governance/baseline-2.0.0.json"
COUNTS = ("catalog_entries", "executable_slices", "wire_slices", "model_slices",
          "native_slices", "planned_not_tested", "fully_qualified")


def file_identity(path, limit=None, where="baseline"):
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


def verify(report=None):
    if report is None:
        report = load(ROOT / MANIFEST)
    structural(report, "baseline.schema.json")
    paths = [entry["path"] for entry in report["files"]]
    if paths != sorted(set(paths)) or MANIFEST in paths:
        fail("baseline", "duplicate, unsorted or self-referential artifact inventory")
    for entry in report["files"]:
        path = PurePosixPath(entry["path"])
        if path.is_absolute() or path.as_posix() != entry["path"] or any(
            x in ("..", ".", ".git") for x in path.parts
        ) or "\\" in entry["path"]:
            fail("baseline", "invalid repository-relative artifact path")
        current = ROOT
        for part in path.parts:
            current = current / part
            if current.is_symlink():
                fail("baseline", "symbolic link in frozen artifact path")
        if not current.is_file():
            fail("baseline", f"missing artifact {entry['path']}")
        identity = file_identity(current, None, "baseline")
        if identity["sha256"] != entry["sha256"] or identity["size"] != entry["size"]:
            fail("baseline", f"artifact changed: {entry['path']}")
    counts = summary()
    if report["counts"] != {key: counts[key] for key in COUNTS}:
        fail("baseline", "catalog coverage differs from freeze record")
    gates = load(ROOT / "governance/release-gates.json")
    if gates["status"] != report["status"] or gates["gates"]["release_authorization"] != "NOT_GRANTED":
        fail("baseline", "unexpected release gate status")
    return {"status": "FROZEN_REVIEW_CANDIDATE", "files_verified": len(paths),
            "counts": report["counts"], "release_eligibility": "BLOCKED"}


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def tracked_paths() -> tuple[str, ...]:
    """Every repository-relative POSIX path the repository tracks, sorted.

    This is the one census of repository content: the freeze walk and the published
    surface both enumerate through it, so ``__pycache__`` and other host-created paths
    are absent from each by construction rather than by an exclusion list.
    """
    return tuple(sorted(p for p in _git("ls-files", "-z").decode().split("\0") if p))


def build(prior_run, prior_tests, revision=None):
    """Rebuild the freeze manifest for the checked-out bytes.

    The prior CI facts describe a settled run, so they must be supplied from a
    measurement; a manifest that invents them would attest to a verification
    that never happened.
    """
    for name, value in (("prior_ci_run", prior_run), ("prior_ci_tests", prior_tests)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            fail("baseline", f"{name} must be a measured positive integer")
    if _git("status", "--porcelain", "--untracked-files=no").strip():
        fail("baseline", "refusing to pin uncommitted bytes in a tracked file")
    if revision is None:
        revision = _git("rev-parse", "HEAD").decode().strip()
    files = []
    for entry in (p for p in tracked_paths() if p != MANIFEST):
        identity = file_identity(ROOT / PurePosixPath(entry), None, "baseline")
        files.append({"path": entry, "sha256": identity["sha256"],
                      "size": identity["size"]})
    counts = summary()
    return {"format": "oaif.baseline/2.0.0", "status": "FROZEN_REVIEW_CANDIDATE",
            "source_revision": revision, "prior_ci_run": prior_run,
            "prior_ci_tests": prior_tests,
            "counts": {key: counts[key] for key in COUNTS}, "files": files}


def write(prior_run, prior_tests, revision=None, out=None):
    manifest = build(prior_run, prior_tests, revision)
    verify(manifest)
    declared = out or MANIFEST
    if os.path.isabs(declared) or "\\" in declared:
        fail("baseline", "the manifest target must be a repository-relative POSIX path")
    parts = PurePosixPath(declared).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        fail("baseline", "the manifest target must be normalized and inside the repository")
    target = ROOT.joinpath(*parts)
    if not target.is_relative_to(ROOT):
        fail("baseline", "the manifest target escapes the repository root")
    target.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return {"written": str(out or MANIFEST), "files_pinned": len(manifest["files"]),
            "source_revision": manifest["source_revision"],
            "prior_ci_run": prior_run, "prior_ci_tests": prior_tests}
