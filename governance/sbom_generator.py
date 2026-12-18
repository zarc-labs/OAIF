# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Generate deterministic, SPDX-2.3-style review SBOMs for exact OAIF commits.

The SBOM inventories the committed OAIF tree at an exact revision. Every
licensing field is NOASSERTION: this document makes no license conclusion, no
rights clearance, no license grant, and no production qualification. It is a
review-only artifact; formal publication and adoption remain owner-gated acts.

Determinism rules:
- Canonical JSON output (sorted keys, two-space indent, trailing LF).
- The creation timestamp is derived from the source commit epoch, never the
  wall clock, so the same commit always yields identical bytes.
"""
import argparse
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import (
    ROOT, commit_timestamp, json_bytes, require, sha256, spdx_document, spdx_file_entry,
    spdx_relationships,
)
from governance.release_manifest import require_exact_commit, tracked_blob_entries

SCHEMA = "oaif.d09-review-sbom/1"


def content_hash(entries):
    canonical = "\n".join(f"{row['path']}:{row['sha256']}" for row in entries)
    return sha256(canonical.encode("utf-8"))


def build_sbom(repo, revision):
    """Return deterministic SPDX-2.3 JSON bytes for the exact revision."""
    require_exact_commit(repo, revision)
    entries = tracked_blob_entries(repo, revision)
    digest = content_hash(entries)
    timestamp = commit_timestamp(repo, revision)
    files = []
    file_ids = []
    for number, row in enumerate(entries, 1):
        file_id = f"SPDXRef-File-{number}"
        file_ids.append(file_id)
        files.append(spdx_file_entry(
            file_id, f"./{row['path']}",
            [{"algorithm": "SHA256", "checksumValue": row["sha256"]},
             {"algorithm": "SHA1", "checksumValue": row["git_blob"]}],
            file_types=["SOURCE"]))
    package = {
        "SPDXID": "SPDXRef-OAIFTree",
        "name": "oaif-source-tree",
        "versionInfo": "REVIEW_ONLY",
        "downloadLocation": "NOASSERTION",
        "filesAnalyzed": True,
        "checksums": [{"algorithm": "SHA256", "checksumValue": digest}],
        "licenseConcluded": "NOASSERTION",
        "licenseDeclared": "NOASSERTION",
        "licenseInfoFromFiles": ["NOASSERTION"],
        "copyrightText": "NOASSERTION",
    }
    sbom = spdx_document(
        name="OAIF committed-tree review inventory",
        namespace=f"https://github.com/zarc-labs/OAIF/spdx/publication-infrastructure/{revision}/{digest}",
        created=timestamp,
        creators=["Tool: OAIF publication-infrastructure SBOM generator (draft, non-normative)"],
        creation_comment=("Timestamp is derived from the source commit epoch for "
                          "reproducible generation."),
        comment=("Review-only inventory. NOASSERTION throughout: no license conclusion, "
                 "rights clearance, license grant, production qualification or adoption "
                 "is asserted by this document."),
        package=package, files=files,
        relationships=spdx_relationships("SPDXRef-OAIFTree", file_ids),
        extra={"hasExtractedLicensingInfos": []},
    )
    return json_bytes(sbom)


def verify_sbom(repo, revision, raw):
    """Verify SBOM bytes against the exact committed revision."""
    require_exact_commit(repo, revision)
    expected = build_sbom(repo, revision)
    if raw != expected:
        raise ValueError("SBOM does not match the exact committed revision")
    parsed = json.loads(raw.decode("utf-8"))
    require(parsed.get("spdxVersion") == "SPDX-2.3", "not an SPDX-2.3 document")
    require(all(entry.get("licenseConcluded") == "NOASSERTION"
                for entry in parsed.get("files", [])),
            "SBOM must not conclude licenses")
    return {"verified": True, "file_count": len(parsed.get("files", [])),
            "source_commit": revision, "spdxVersion": parsed["spdxVersion"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="write a deterministic review SBOM")
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True, type=Path)
    verify = sub.add_parser("verify", help="verify SBOM bytes against a commit")
    verify.add_argument("--commit", required=True)
    verify.add_argument("--sbom", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            raw = build_sbom(ROOT, args.commit)
            args.output.write_bytes(raw)
            print(f"wrote {args.output} ({len(raw)} bytes)")
        else:
            report = verify_sbom(ROOT, args.commit, args.sbom.read_bytes())
            print(f"SBOM verified: {report['file_count']} files at {report['source_commit']}")
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"SBOM command refused: {error}\n")


if __name__ == "__main__":
    main()