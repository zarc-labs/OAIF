"""Integrity check for the owner-directed, non-normative candidate freeze."""
import hashlib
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
