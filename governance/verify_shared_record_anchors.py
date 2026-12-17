# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Check source references in exact pinned downstream Git trees."""
import argparse
import json
from pathlib import Path
import subprocess

from governance.validate_census import read_tree, git

ROOT = Path(__file__).resolve().parents[1]


def verify(snapshot, repositories):
    if (snapshot["schema"] != "oaif.shared-record-anchor-increment/1"
            or snapshot["status"] != "REVIEW_INPUT_ONLY" or snapshot["normative_admission"] is not False):
        raise ValueError("review-only snapshot required")
    trees = {}
    for name, metadata in snapshot["source_revisions"].items():
        tree, blobs = read_tree(repositories[name], metadata["commit"])
        if tree != metadata["tree"] or len(blobs) != metadata["blob_count"]:
            raise ValueError("pinned tree mismatch")
        trees[name] = blobs
    for row in snapshot["records"]:
        for anchor in row["anchors"]:
            name, path = anchor["repository"], anchor["path"]
            if path is None:
                if anchor["historical_path"] in trees[name]:
                    raise ValueError("unresolved anchor present in pinned tree")
                continue
            if trees[name].get(path) != anchor["blob"]:
                raise ValueError("anchor identity mismatch")
            if anchor["literal_lines"] is not None:
                raw = git(repositories[name], "cat-file", "blob", anchor["blob"]).decode("utf-8")
                lines = [i for i, line in enumerate(raw.split("\n"), 1) if row["record_type"] in line]
                if lines != anchor["literal_lines"]:
                    raise ValueError("literal reference mismatch")
    for row in snapshot["candidates"]:
        if trees[row["repository"]].get(row["path"]) != row["blob"]:
            raise ValueError("candidate identity mismatch")
        upstream = row["upstream"]
        if upstream is not None:
            blob = trees[upstream["repository"]].get(upstream["path"])
            if blob != upstream["blob"] or (blob == row["blob"]) != upstream["byte_identity_matches"]:
                raise ValueError("vendor identity mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zarc", type=Path, required=True)
    parser.add_argument("--studio", type=Path, required=True)
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "governance/shared-record-anchor-increment.json")
                          .read_text(encoding="utf-8"))
    try:
        verify(snapshot, {"zarc-labs/ZARC": args.zarc, "zarc-labs/ZARC-Studio": args.studio})
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Source anchor verification refused: {error}\n")
    print("Pinned source anchors and vendor identities verified; caller execution not established.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
