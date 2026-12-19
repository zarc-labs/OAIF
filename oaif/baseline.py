"""Integrity check for the owner-directed, non-normative candidate freeze."""
import hashlib
import json
import subprocess
from pathlib import PurePosixPath
from .catalog import summary
from .contract import ROOT, fail, load, structural

MANIFEST = "governance/baseline-2.0.0.json"
COUNTS = ("catalog_entries", "executable_slices", "wire_slices", "model_slices",
          "native_slices", "planned_not_tested", "fully_qualified")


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
        with current.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != entry["sha256"] or current.stat().st_size != entry["size"]:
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
    for entry in sorted(p for p in _git("ls-files", "-z").decode().split("\0")
                        if p and p != MANIFEST):
        path = ROOT / PurePosixPath(entry)
        with path.open("rb") as stream:
            files.append({"path": entry,
                          "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                          "size": path.stat().st_size})
    counts = summary()
    return {"format": "oaif.baseline/2.0.0", "status": "FROZEN_REVIEW_CANDIDATE",
            "source_revision": revision, "prior_ci_run": prior_run,
            "prior_ci_tests": prior_tests,
            "counts": {key: counts[key] for key in COUNTS}, "files": files}


def write(prior_run, prior_tests, revision=None, out=None):
    manifest = build(prior_run, prior_tests, revision)
    verify(manifest)
    target = ROOT / PurePosixPath(out or MANIFEST)
    target.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return {"written": str(out or MANIFEST), "files_pinned": len(manifest["files"]),
            "source_revision": manifest["source_revision"],
            "prior_ci_run": prior_run, "prior_ci_tests": prior_tests}
