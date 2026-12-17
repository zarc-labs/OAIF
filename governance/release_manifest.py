# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build and verify deterministic, draft, non-normative OAIF release manifests.

A release manifest records the exact committed content of the OAIF tree at an
exact revision for review purposes only. Building or verifying a manifest is
NOT a release authorization, a rights clearance, a production qualification,
or an adoption decision. Formal publication remains an owner-gated act; this
module never claims it.

Determinism rules:
- Outputs are canonical JSON (sorted keys, two-space indent, trailing LF).
- No wall-clock timestamps appear; identity derives solely from the exact
  committed revision and its blob content.
"""
import argparse
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import (
    ROOT, commit_tree, git_blob, json_bytes, read_blobs, require, require_commit, sha256,
    tree_entries,
)

SCHEMA = "oaif.release-manifest/1"
require_exact_commit = require_commit


def tracked_blob_entries(repo, revision):
    """Deterministic inventory of every tracked blob at the exact revision."""
    require_exact_commit(repo, revision)
    records = []
    for mode, kind, oid, path in tree_entries(repo, revision):
        require(kind == "blob" and mode in ("100644", "100755"),
                f"unexpected tree entry type: {path}")
        records.append((path, oid))
    records.sort(key=lambda item: item[0])
    blobs = read_blobs(repo, [oid for _, oid in records])
    entries = []
    for path, oid in records:
        raw = blobs.get(oid)
        require(raw is not None and git_blob(raw) == oid, f"blob digest mismatch for {path}")
        entries.append({"path": path, "git_blob": oid,
                        "bytes": len(raw), "sha256": sha256(raw)})
    return entries


def content_digest(entries):
    canonical = "\n".join(f"{row['path']} {row['sha256']} {row['git_blob']} {row['bytes']}"
                          for row in entries)
    return sha256(canonical.encode("utf-8"))


def build_manifest(repo, revision):
    """Return the deterministic manifest bytes for the exact revision."""
    entries = tracked_blob_entries(repo, revision)
    tree = commit_tree(repo, revision)
    manifest = {
        "schema": SCHEMA,
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "source_tree": tree,
        "status": "DRAFT_REVIEW_ONLY",
        "normative_admission": False,
        "production_publication_authorized": False,
        "rights_clearance": "NOT_RECORDED",
        "source_authentication": "NOT VERIFIED",
        "file_count": len(entries),
        "content_digest": content_digest(entries),
        "files": entries,
        "limitations": [
            "A manifest is a content inventory, not a release authorization or qualification.",
            "No rights clearance, license grant, trademark clearance or adoption is asserted.",
            "Blob identity does not establish source authentication or signing.",
        ],
    }
    return json_bytes(manifest)


def verify_manifest(repo, revision, raw):
    """Verify manifest bytes against the exact committed revision."""
    require_exact_commit(repo, revision)
    expected = build_manifest(repo, revision)
    if raw != expected:
        raise ValueError("release manifest does not match the exact committed revision")
    parsed = json.loads(raw.decode("utf-8"))
    require(parsed.get("source_commit") == revision,
            "manifest source commit does not match the requested revision")
    return {"verified": True, "file_count": parsed["file_count"],
            "content_digest": parsed["content_digest"],
            "source_commit": revision, "source_tree": parsed["source_tree"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="write a deterministic draft release manifest")
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True, type=Path)
    verify = sub.add_parser("verify", help="verify manifest bytes against a commit")
    verify.add_argument("--commit", required=True)
    verify.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            raw = build_manifest(ROOT, args.commit)
            args.output.write_bytes(raw)
            print(f"wrote {args.output} ({len(raw)} bytes)")
        else:
            report = verify_manifest(ROOT, args.commit, args.manifest.read_bytes())
            print(f"release manifest verified: {report['file_count']} files, "
                  f"digest {report['content_digest']}")
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Release manifest command refused: {error}\n")


if __name__ == "__main__":
    main()