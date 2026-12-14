"""Build the standalone, non-normative synthetic review bundle from Git objects."""

import argparse
from datetime import datetime, timezone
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
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args])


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
    contracts = manifest.get("contracts")
    require(isinstance(contracts, list) and len(contracts) == 1,
            "unexpected contract inventory")
    entry = contracts[0]
    require(isinstance(entry, dict), "contract inventory entry must be an object")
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



def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def parse_verification_lock(raw):
    """Report exact declared verification-only wheel pins, not installed packages."""
    entries = {}
    pending = ""
    for line in raw.decode("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            pending += line[:-1].strip() + " "
            continue
        parts = (pending + line).split()
        pending = ""
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9.!+_-]+)", parts[0])
        require(match is not None and len(parts) > 1, "invalid verification dependency pin")
        name, version = match.groups()
        key = re.sub(r"[-_.]+", "-", name).lower()
        require(key not in entries, "duplicate verification dependency")
        hashes = []
        for part in parts[1:]:
            digest = re.fullmatch(r"--hash=sha256:([a-f0-9]{64})", part)
            require(digest is not None, "invalid verification dependency hash")
            hashes.append(digest.group(1))
        require(len(hashes) == len(set(hashes)), "duplicate verification wheel hash")
        entries[key] = {"name": name, "version": version,
                        "allowed_wheel_sha256": sorted(hashes),
                        "license": "NOASSERTION"}
    require(not pending and entries, "incomplete verification dependency lock")
    return [entries[key] for key in sorted(entries)]


def review_metadata(repo, revision, raw):
    """Generate reproducible review-only SBOM and unsigned source provenance."""
    require(raw == build_bundle(repo, revision), "archive does not match exact revision")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    archive_hash = sha256(raw)
    files = []
    relationships = [{"spdxElementId": "SPDXRef-DOCUMENT",
                      "relationshipType": "DESCRIBES",
                      "relatedSpdxElement": "SPDXRef-ReviewBundle"}]
    sha1s = []
    for number, (name, data) in enumerate(sorted(members.items()), 1):
        digest = hashlib.sha1(data).hexdigest()
        sha1s.append(digest)
        file_id = f"SPDXRef-File-{number}"
        entry = {
            "SPDXID": file_id, "fileName": f"./{name}",
            "checksums": [{"algorithm": "SHA1", "checksumValue": digest},
                          {"algorithm": "SHA256", "checksumValue": sha256(data)}],
            "licenseConcluded": "NOASSERTION",
            "licenseInfoInFiles": ["NOASSERTION"],
            "copyrightText": "NOASSERTION",
        }
        if name == "delivery.json":
            entry["comment"] = "Source candidate manifest declares MIT; individual normative rights review remains open."
        files.append(entry)
        relationships.append({"spdxElementId": "SPDXRef-ReviewBundle",
                              "relationshipType": "CONTAINS",
                              "relatedSpdxElement": file_id})
    epoch = int(git(repo, "show", "-s", "--format=%ct", revision).strip())
    timestamp = datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sbom = {
        "spdxVersion": "SPDX-2.3", "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"OAIF {VERSION} experimental review inventory",
        "documentNamespace": f"https://github.com/zarc-labs/OAIF/spdx/review/{revision}/{archive_hash}",
        "creationInfo": {"creators": ["Tool: OAIF review bundle builder"],
                         "created": timestamp,
                         "comment": "Timestamp is derived from source commit for reproducible generation."},
        "comment": "Review-only inventory; no production qualification or package-wide license conclusion.",
        "packages": [{
            "SPDXID": "SPDXRef-ReviewBundle", "name": f"oaif-{VERSION}-review",
            "versionInfo": VERSION, "packageFileName": ARCHIVE,
            "downloadLocation": "NOASSERTION", "filesAnalyzed": True,
            "packageVerificationCode": {"packageVerificationCodeValue":
                hashlib.sha1("".join(sorted(sha1s)).encode("ascii")).hexdigest()},
            "checksums": [{"algorithm": "SHA256", "checksumValue": archive_hash}],
            "licenseConcluded": "NOASSERTION", "licenseDeclared": "NOASSERTION",
            "licenseInfoFromFiles": ["NOASSERTION"], "copyrightText": "NOASSERTION",
        }],
        "files": files, "relationships": relationships,
    }
    lock = git(repo, "show", f"{revision}:tests/requirements.txt")
    dependencies = {
        "schema": "oaif.review-verification-dependencies/1",
        "scope": "VERIFICATION_ONLY_DECLARED_LOCK_NOT_RUNTIME_OR_INSTALLED_SBOM",
        "source_commit": revision, "lock_sha256": sha256(lock),
        "lock_git_blob": git_blob(lock),
        "dependencies": parse_verification_lock(lock),
    }
    result = {"review-sbom.spdx.json": json_bytes(sbom),
              "review-verification-dependencies.json": json_bytes(dependencies)}
    committed_builder = git(repo, "show", f"{revision}:governance/build_review_bundle.py")
    executed_builder = Path(__file__).read_bytes()
    provenance = {
        "schema": "oaif.unsigned-review-provenance/1",
        "status": "REVIEW_CANDIDATE",
        "normative_admission": False, "production_qualification": "NOT RUN",
        "source_authentication": "NOT VERIFIED", "signature": "NONE",
        "source_repository": "zarc-labs/OAIF", "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "source_commit_time": timestamp,
        "builder": {"committed_sha256": sha256(committed_builder),
                    "executed_sha256": sha256(executed_builder),
                    "matches_committed_bytes": executed_builder == committed_builder},
        "subject": {"name": ARCHIVE, "sha256": archive_hash},
        "metadata": {name: sha256(data) for name, data in sorted(result.items())},
    }
    result["review-provenance.json"] = json_bytes(provenance)
    return result


def write_bundle(repo, revision, output, include_metadata=False):
    raw = build_bundle(repo, revision)
    metadata = review_metadata(repo, revision, raw) if include_metadata else {}
    output = Path(output)
    output.mkdir(parents=False, exist_ok=False)
    (output / ARCHIVE).write_bytes(raw)
    (output / "SHA256SUMS").write_bytes(f"{sha256(raw)}  {ARCHIVE}\n".encode("ascii"))
    if metadata:
        for name, data in sorted(metadata.items()):
            (output / name).write_bytes(data)
        (output / "METADATA-SHA256SUMS").write_bytes("".join(
            f"{sha256(data)}  {name}\n" for name, data in sorted(metadata.items())
        ).encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="exact source commit SHA")
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    parser.add_argument("--review-metadata", action="store_true",
                        help="Include review-only SPDX inventory and unsigned provenance")
    args = parser.parse_args()
    write_bundle(ROOT, args.commit, args.output, args.review_metadata)


if __name__ == "__main__":
    main()
