"""Build the standalone, non-normative synthetic review bundle from Git objects."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0-candidate.1"
PREFIX = f"candidates/{VERSION}"
FILES = ("LICENSE", "README.md", "delivery.json", "manifest.json")
ARCHIVE = f"oaif-{VERSION}-review.zip"


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def candidate_files(repo, revision):
    require(re.fullmatch(r"[0-9a-f]{40}", revision) is not None,
            "exact Git commit required")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit",
            "source revision must be a commit")
    # Enumerate the committed candidate tree before selecting files. An added
    # or renamed contract must not disappear silently from a review bundle.
    paths = git(repo, "ls-tree", "-r", "--name-only", "-z", revision,
                "--", PREFIX).split(b"\0")
    expected = sorted(f"{PREFIX}/{name}".encode("utf-8") for name in FILES)
    require(paths[-1] == b"" and sorted(paths[:-1]) == expected,
            "committed candidate file set mismatch")
    result = {}
    for name in FILES:
        path = f"{PREFIX}/{name}"
        entry = git(repo, "ls-tree", revision, "--", path).split()
        require(len(entry) == 4 and entry[:2] == [b"100644", b"blob"],
                f"expected regular tracked file: {path}")
        result[name] = git(repo, "show", f"{revision}:{path}")
    return result


def unique_manifest_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate candidate manifest field")
        result[key] = value
    return result


def validate_candidate(files):
    require(set(files) == set(FILES), "candidate file set mismatch")
    manifest = json.loads(files["manifest.json"], object_pairs_hook=unique_manifest_fields)
    require(isinstance(manifest, dict), "candidate manifest must be an object")
    require(manifest["schema"] == "oaif.review-candidate/1"
            and manifest["version"] == VERSION
            and manifest["status"] == "REVIEW_CANDIDATE"
            and manifest["normative_admission"] is False
            and manifest["authority"] == "zarc-labs/ZARC",
            "only the existing non-normative candidate is supported")
    contracts = manifest["contracts"]
    require(len(contracts) == 1, "unexpected contract inventory")
    entry = contracts[0]
    raw = files["delivery.json"]
    require(entry["id"] == "synthetic.one-to-many-delivery/1"
            and entry["path"] == "delivery.json" and entry["license"] == "MIT"
            and entry["bytes"] == len(raw) and entry["sha256"] == sha256(raw)
            and entry["git_blob"] == git_blob(raw),
            "candidate contract pin mismatch")
    require(files["LICENSE"].startswith(b"MIT License"), "candidate license missing")


def bundle_index(files, revision):
    """Single definition of the review bundle's revision-bound index."""
    return {
        "schema": "oaif.review-bundle/1",
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "version": VERSION,
        "status": "REVIEW_CANDIDATE",
        "normative_admission": False,
        "production_qualification": "NOT RUN",
        "files": {name: {"bytes": len(raw), "sha256": sha256(raw),
                         "git_blob": git_blob(raw)}
                  for name, raw in sorted(files.items())},
    }


def build_bundle(repo, revision):
    files = candidate_files(repo, revision)
    validate_candidate(files)
    index = bundle_index(files, revision)
    files["bundle-index.json"] = (json.dumps(index, indent=2, sort_keys=True) + "\n").encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, raw in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_STORED
            archive.writestr(entry, raw)
    return output.getvalue()


def write_bundle(repo, revision, output):
    raw = build_bundle(repo, revision)
    output = Path(output)
    output.mkdir(parents=False, exist_ok=False)
    (output / ARCHIVE).write_bytes(raw)
    (output / "SHA256SUMS").write_bytes(f"{sha256(raw)}  {ARCHIVE}\n".encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="exact source commit SHA")
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    write_bundle(ROOT, args.commit, args.output)


if __name__ == "__main__":
    main()
