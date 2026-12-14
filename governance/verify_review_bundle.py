"""Inspect an exact non-normative review archive offline, without extracting it."""

import argparse
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from .build_review_bundle import (
    FILES, bundle_index, require, sha256, validate_candidate,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    args = parser.parse_args()
    try:
        with args.archive.open("rb") as source:
            raw = source.read(MAX_ARCHIVE_BYTES + 1)
        result = verify_bundle(raw, args.expected_sha256, args.expected_commit)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"review bundle refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
