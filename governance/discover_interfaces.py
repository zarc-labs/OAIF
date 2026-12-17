# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Reproduce the review-only discovery increment from pinned downstream Git trees.

Discovery is deliberately path based; results are not public API, caller,
semantic, or rights classifications. Historical records are never rewritten.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess

from governance.validate_census import read_tree

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "governance/interface-discovery-2026-12-15.json"
BASELINE = ROOT / "governance/current-source-census.json"
SURFACE = re.compile(
    r"(^|/)(interfaces/schemas|include/zarc|contracts/zarc-interfaces|"
    r"typed-observation-native/generated)(/|$)"
)
FILE = re.compile(r"(^|/)[^/]*(?:schema|protocol|contract)[^/]*\.(?:json|idl|proto|fbs|h|hpp)$")


def summarize(name, baseline, commit, tree, blobs):
    rows = [row for row in baseline["entries"] if row["repository"] == name]
    tracked = {row["path"]: row["current_git_blob"] for row in rows}
    if len(tracked) != len(rows):
        raise ValueError("duplicate baseline path")
    changes = [
        {"path": path, "previous_blob": old, "current_blob": blobs.get(path)}
        for path, old in sorted(tracked.items()) if blobs.get(path) != old
    ]
    candidates = [
        {"path": path, "blob": blob} for path, blob in sorted(blobs.items())
        if path not in tracked and (SURFACE.search(path) or FILE.search(path))
    ]
    return {
        "commit": commit, "tree": tree, "blob_count": len(blobs),
        "baseline_commit": baseline["sources"][name]["commit"],
        "tracked_count": len(tracked), "unchanged_count": len(tracked) - len(changes),
        "changed": changes, "candidates": candidates,
    }


def verify(snapshot, baseline, repositories):
    if (snapshot.get("schema") != "oaif.interface-discovery-increment/1"
            or snapshot.get("status") != "REVIEW_INPUT_ONLY"
            or snapshot.get("normative_admission") is not False
            or set(snapshot["sources"]) != set(baseline["sources"])
            or set(repositories) != set(baseline["sources"])):
        raise ValueError("invalid review inventory")
    for name, row in snapshot["sources"].items():
        if not re.fullmatch(r"[a-f0-9]{40}", row["commit"]):
            raise ValueError("exact commit ID required")
        tree, blobs = read_tree(repositories[name], row["commit"])
        if summarize(name, baseline, row["commit"], tree, blobs) != row:
            raise ValueError(f"{name}: recorded discovery differs from pinned tree")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zarc", type=Path, required=True)
    parser.add_argument("--studio", type=Path, required=True)
    args = parser.parse_args()
    try:
        verify(json.loads(SNAPSHOT.read_text(encoding="utf-8")),
               json.loads(BASELINE.read_text(encoding="utf-8")),
               {"zarc-labs/ZARC": args.zarc, "zarc-labs/ZARC-Studio": args.studio})
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Discovery verification refused: {error}\n")
    print("Pinned path discovery matches; no semantic or rights clearance inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
