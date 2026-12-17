# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Inspect an exact non-normative review archive offline, without extracting it."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from .build_review_bundle import (
    ARCHIVE, FILES, VERSION, bundle_index, package_verification_code, require, sha256,
    unique_manifest_fields, validate_candidate,
)

MAX_ARCHIVE_BYTES = 1024 * 1024
MAX_MEMBER_BYTES = 256 * 1024
INDEX = "bundle-index.json"


def verify_bundle(raw, expected_sha256, expected_commit):
    """Check trusted caller pins and internal consistency, not signer identity."""
    require(isinstance(expected_sha256, str)
            and re.fullmatch(r"[a-f0-9]{64}", expected_sha256),
            "expected archive SHA-256 required")
    require(isinstance(expected_commit, str)
            and re.fullmatch(r"[a-f0-9]{40}", expected_commit),
            "expected exact source commit required")
    require(0 < len(raw) <= MAX_ARCHIVE_BYTES, "archive size out of bounds")
    require(sha256(raw) == expected_sha256, "archive SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        require([entry.filename for entry in entries] == sorted((*FILES, INDEX)),
                "unexpected archive file inventory or ordering")
        require(not archive.comment, "unexpected archive comment")
        for entry in entries:
            require(entry.compress_type == zipfile.ZIP_STORED
                    and entry.file_size == entry.compress_size
                    and 0 < entry.file_size <= MAX_MEMBER_BYTES
                    and entry.create_system == 3
                    and entry.external_attr == 0o100644 << 16
                    and entry.date_time == (1980, 1, 1, 0, 0, 0)
                    and entry.flag_bits == 0
                    and not entry.extra and not entry.comment,
                    "unexpected archive member representation")
        files = {name: archive.read(name) for name in FILES}
        validate_candidate(files)
        index = bundle_index(files, expected_commit)
        expected_index = (json.dumps(index, indent=2, sort_keys=True) + "\n").encode()
        require(archive.read(INDEX) == expected_index, "bundle index or source commit mismatch")
    return {
        "schema": "oaif.review-bundle-inspection/1",
        "source_commit": expected_commit,
        "archive_sha256": expected_sha256,
        "integrity": "PASS",
        "status": index["status"],
        "normative_admission": False,
        "production_qualification": "NOT RUN",
        "source_authentication": "NOT VERIFIED",
        "files": index["files"],
    }



SIDECARS = ("review-provenance.json", "review-sbom.spdx.json",
            "review-verification-dependencies.json")


def metadata_object(raw):
    require(0 < len(raw) <= MAX_ARCHIVE_BYTES, "metadata size out of bounds")
    result = json.loads(raw, object_pairs_hook=unique_manifest_fields)
    require(isinstance(result, dict), "metadata must be an object")
    return result


def verify_review_metadata(raw, expected_sha256, expected_commit,
                           sidecars, expected_provenance_sha256):
    """Check separately pinned review sidecars without Git or a product checkout."""
    inspection = verify_bundle(raw, expected_sha256, expected_commit)
    require(set(sidecars) == set(SIDECARS), "unexpected metadata inventory")
    require(isinstance(expected_provenance_sha256, str)
            and re.fullmatch(r"[a-f0-9]{64}", expected_provenance_sha256),
            "expected provenance SHA-256 required")
    require(sha256(sidecars["review-provenance.json"]) == expected_provenance_sha256,
            "provenance SHA-256 mismatch")
    provenance = metadata_object(sidecars["review-provenance.json"])
    require(provenance.get("schema") == "oaif.unsigned-review-provenance/1"
            and provenance.get("status") == "REVIEW_CANDIDATE"
            and provenance.get("source_repository") == "zarc-labs/OAIF"
            and provenance.get("source_commit") == expected_commit
            and provenance.get("subject") == {"name": ARCHIVE, "sha256": expected_sha256}
            and provenance.get("normative_admission") is False
            and provenance.get("production_qualification") == "NOT RUN"
            and provenance.get("source_authentication") == "NOT VERIFIED"
            and provenance.get("signature") == "NONE",
            "provenance scope or subject mismatch")
    pins = {name: sha256(sidecars[name]) for name in SIDECARS
            if name != "review-provenance.json"}
    require(provenance.get("metadata") == pins, "sidecar digest mismatch")
    sbom = metadata_object(sidecars["review-sbom.spdx.json"])
    require(sbom.get("spdxVersion") == "SPDX-2.3"
            and sbom.get("dataLicense") == "CC0-1.0"
            and sbom.get("SPDXID") == "SPDXRef-DOCUMENT"
            and sbom.get("documentNamespace") ==
                f"https://github.com/zarc-labs/OAIF/spdx/review/{expected_commit}/{expected_sha256}",
            "unexpected review SBOM identity")
    packages = sbom.get("packages")
    require(isinstance(packages, list) and len(packages) == 1
            and isinstance(packages[0], dict), "unexpected SBOM package inventory")
    package = packages[0]
    require(package.get("SPDXID") == "SPDXRef-ReviewBundle"
            and package.get("packageFileName") == ARCHIVE
            and package.get("versionInfo") == VERSION
            and package.get("filesAnalyzed") is True
            and package.get("licenseDeclared") == "NOASSERTION"
            and package.get("licenseConcluded") == "NOASSERTION"
            and package.get("checksums") ==
                [{"algorithm": "SHA256", "checksumValue": expected_sha256}],
            "review SBOM package mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = {f"./{name}": archive.read(name) for name in archive.namelist()}
    records = sbom.get("files")
    require(isinstance(records, list) and len(records) == len(members),
            "unexpected SBOM file inventory")
    seen = set()
    ids = set()
    sha1s = []
    for record in records:
        require(isinstance(record, dict), "invalid SBOM file record")
        name, file_id = record.get("fileName"), record.get("SPDXID")
        require(isinstance(name, str) and name in members and name not in seen
                and isinstance(file_id, str)
                and re.fullmatch(r"SPDXRef-File-[1-9][0-9]*", file_id)
                and file_id not in ids, "unexpected or duplicate SBOM file")
        data = members[name]
        digest = hashlib.sha1(data).hexdigest()
        require(record.get("checksums") == [
                    {"algorithm": "SHA1", "checksumValue": digest},
                    {"algorithm": "SHA256", "checksumValue": sha256(data)}]
                and record.get("licenseConcluded") == "NOASSERTION",
                "SBOM file digest or license conclusion mismatch")
        sha1s.append(digest)
        seen.add(name)
        ids.add(file_id)
    require(seen == set(members), "incomplete SBOM file coverage")
    require(package.get("packageVerificationCode") == {
                "packageVerificationCodeValue": package_verification_code(sha1s)},
            "SBOM package verification code mismatch")
    relationships = sbom.get("relationships")
    require(isinstance(relationships, list)
            and len(relationships) == len(ids) + 1
            and all(isinstance(row, dict) for row in relationships),
            "unexpected SBOM relationships")
    expected = [{"spdxElementId": "SPDXRef-DOCUMENT",
                 "relationshipType": "DESCRIBES",
                 "relatedSpdxElement": "SPDXRef-ReviewBundle"}] + [
        {"spdxElementId": "SPDXRef-ReviewBundle", "relationshipType": "CONTAINS",
         "relatedSpdxElement": file_id} for file_id in sorted(ids)]
    require(all(row in relationships for row in expected),
            "incomplete SBOM relationships")
    deps = metadata_object(sidecars["review-verification-dependencies.json"])
    require(deps.get("schema") == "oaif.review-verification-dependencies/1"
            and deps.get("scope") == "VERIFICATION_ONLY_DECLARED_LOCK_NOT_RUNTIME_OR_INSTALLED_SBOM"
            and deps.get("source_commit") == expected_commit
            and isinstance(deps.get("lock_sha256"), str)
            and re.fullmatch(r"[a-f0-9]{64}", deps["lock_sha256"])
            and isinstance(deps.get("lock_git_blob"), str)
            and re.fullmatch(r"[a-f0-9]{40}", deps["lock_git_blob"]),
            "verification dependency scope or identity mismatch")
    entries = deps.get("dependencies")
    require(isinstance(entries, list) and entries, "missing dependency pins")
    names = set()
    for entry in entries:
        require(isinstance(entry, dict), "invalid dependency pin")
        name, version = entry.get("name"), entry.get("version")
        hashes = entry.get("allowed_wheel_sha256")
        require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)
                and isinstance(version, str) and re.fullmatch(r"[A-Za-z0-9.!+_-]+", version)
                and entry.get("license") == "NOASSERTION"
                and isinstance(hashes, list) and hashes
                and all(isinstance(h, str) and re.fullmatch(r"[a-f0-9]{64}", h)
                        for h in hashes), "invalid declared dependency pin")
        key = re.sub(r"[-_.]+", "-", name).lower()
        require(key not in names and hashes == sorted(set(hashes)), "duplicate dependency pin")
        names.add(key)
    inspection.update({
        "metadata_integrity": "PASS",
        "expected_provenance_sha256": expected_provenance_sha256,
        "review_sbom_file_count": len(members),
        "declared_verification_dependency_count": len(entries),
        "dependency_installation": "NOT VERIFIED",
        "external_spdx_validation": "NOT RUN",
    })
    return inspection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--metadata-dir", type=Path)
    parser.add_argument("--expected-provenance-sha256")
    args = parser.parse_args()
    if (args.metadata_dir is None) != (args.expected_provenance_sha256 is None):
        parser.error("metadata directory and expected provenance SHA-256 must be supplied together")
    try:
        with args.archive.open("rb") as source:
            raw = source.read(MAX_ARCHIVE_BYTES + 1)
        if args.metadata_dir is None:
            result = verify_bundle(raw, args.expected_sha256, args.expected_commit)
        else:
            sidecars = {}
            for name in SIDECARS:
                with (args.metadata_dir / name).open("rb") as source:
                    sidecars[name] = source.read(MAX_ARCHIVE_BYTES + 1)
            result = verify_review_metadata(
                raw, args.expected_sha256, args.expected_commit,
                sidecars, args.expected_provenance_sha256)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"review bundle refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
