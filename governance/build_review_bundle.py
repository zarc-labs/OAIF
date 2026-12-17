"""Build the standalone, non-normative synthetic review bundle from Git objects."""

import argparse
from datetime import datetime, timezone
from functools import lru_cache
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
    """Run one quiet read-only Git query against a repository."""
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repo), *map(str, args)],
        check=False, capture_output=True)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, list(args))
    return result.stdout


def require(condition, message):
    if not condition:
        raise ValueError(message)


COMMIT_RE = re.compile(r"[0-9a-f]{40}")


def require_commit(repo, revision):
    """Require an exact 40-hex commit object in the repository."""
    require(isinstance(revision, str) and COMMIT_RE.fullmatch(revision) is not None,
            "exact 40-hex Git commit required")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit",
            "source revision must be a commit")


def commit_tree(repo, revision):
    return git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii")


def commit_timestamp(repo, revision):
    """Commit epoch formatted deterministically for reproducible records."""
    epoch = int(git(repo, "show", "-s", "--format=%ct", revision).strip())
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tree_entries(repo, revision):
    """Yield (mode, kind, object_id, path) for every committed tree entry."""
    for record in git(repo, "ls-tree", "-r", "-z", revision).split(b"\0"):
        if not record:
            continue
        metadata, _, path = record.partition(b"\t")
        mode, kind, oid = metadata.split()
        yield (mode.decode("ascii"), kind.decode("ascii"),
               oid.decode("ascii"), path.decode("utf-8", errors="surrogateescape"))


def read_blobs(repo, oids):
    """Read committed blobs by object id in one Git process.

    Returns a mapping from object id to bytes, or to None when Git reports the
    object as missing. Bytes are verified against the computed Git digest.
    """
    ordered = list(dict.fromkeys(oids))
    if not ordered:
        return {}
    completed = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repo), "cat-file", "--batch"],
        input=b"".join(oid.encode("ascii") + b"\n" for oid in ordered),
        stdout=subprocess.PIPE, check=True)
    out = completed.stdout
    result = {}
    position = 0
    for _ in ordered:
        end = out.find(b"\n", position)
        if end == -1:
            raise ValueError("truncated cat-file batch content")
        header = out[position:end].split()
        position = end + 1
        if len(header) == 2 and header[1] == b"missing":
            result[header[0].decode("ascii")] = None
            continue
        if len(header) != 3 or header[1] != b"blob":
            raise ValueError("expected a blob in cat-file batch")
        blob_id = header[0].decode("ascii")
        size = int(header[2])
        data = out[position:position + size]
        if len(data) != size:
            raise ValueError("truncated cat-file batch content")
        position += size + 1
        if git_blob(data) != blob_id:
            raise ValueError(f"blob identity mismatch: {blob_id}")
        result[blob_id] = data
    return result


class CommittedSource:
    """Read committed blobs from one repository revision with one shared cache.

    The tree listing and blob bytes come only from Git objects; worktree copies
    are never read. Blob identity is verified against the computed Git digest.
    """

    def __init__(self, repository, commit):
        require(isinstance(commit, str) and COMMIT_RE.fullmatch(commit) is not None,
                "an exact 40-hex commit is required")
        self.repository = Path(repository)
        self.commit = commit
        require(git(self.repository, "cat-file", "-t", commit).strip() == b"commit",
                "revision must identify a commit")
        self._modes = {path: (mode, oid)
                       for mode, kind, oid, path in tree_entries(self.repository, commit)
                       if kind == "blob"}
        self._raw = {}
        self._missing = set()
        self._contents = {}

    def preload(self, paths):
        """Batch-fetch regular-file blobs for the given committed paths."""
        pending = sorted({self._modes[path][1] for path in paths
                          if path in self._modes and self._modes[path][0] == "100644"
                          and self._modes[path][1] not in self._raw
                          and self._modes[path][1] not in self._missing})
        if not pending:
            return
        for blob, raw in read_blobs(self.repository, pending).items():
            if raw is None:
                self._missing.add(blob)
            else:
                self._raw[blob] = raw

    def read(self, path):
        """Return (raw bytes, None) or (None, reason); never an uncommitted copy."""
        if path in self._contents:
            return self._contents[path]
        entry = self._modes.get(path)
        if entry is None or entry[0] != "100644":
            result = (None, f"expected regular committed file: {path}")
        else:
            blob = entry[1]
            if blob not in self._raw and blob not in self._missing:
                raw = read_blobs(self.repository, [blob]).get(blob)
                if raw is None:
                    self._missing.add(blob)
                else:
                    self._raw[blob] = raw
            raw = self._raw.get(blob)
            result = (raw, None) if raw is not None else (
                None, f"blob object unreadable: {path}")
        self._contents[path] = result
        return result


@lru_cache(maxsize=8)
def committed_source(repository, commit):
    """Share one committed-tree reader per (repository, commit)."""
    return CommittedSource(repository, commit)


def read_committed(repository, commit, path):
    """Read one committed file, returning (raw, error) instead of raising."""
    try:
        return committed_source(repository, commit).read(path)
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError) as error:
        return None, str(error)


def committed_bytes(repository, revision, path):
    """Read a regular committed file; raise ValueError for anything else."""
    require(isinstance(revision, str) and COMMIT_RE.fullmatch(revision) is not None,
            "exact commit ID required")
    raw, reason = committed_source(repository, revision).read(path)
    if raw is None:
        raise ValueError(reason)
    return raw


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


def package_verification_code(sha1_values):
    """SPDX package verification code over sorted raw member SHA-1 values."""
    return hashlib.sha1("".join(sorted(sha1_values)).encode("ascii")).hexdigest()


def spdx_file_entry(file_id, file_name, checksums, *, file_types=None, comment=None):
    """One NOASSERTION SPDX file record shared by every review SBOM."""
    entry = {
        "SPDXID": file_id,
        "fileName": file_name,
        "checksums": checksums,
        "licenseConcluded": "NOASSERTION",
        "licenseInfoInFiles": ["NOASSERTION"],
        "copyrightText": "NOASSERTION",
    }
    if file_types is not None:
        entry["fileTypes"] = list(file_types)
    if comment is not None:
        entry["comment"] = comment
    return entry


def spdx_relationships(package_id, file_ids):
    """SPDX document and package relationship records for one SBOM package."""
    return [{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES",
             "relatedSpdxElement": package_id}] + [
        {"spdxElementId": package_id, "relationshipType": "CONTAINS",
         "relatedSpdxElement": file_id} for file_id in file_ids]


def spdx_document(*, name, namespace, created, creators, creation_comment,
                  comment, package, files, relationships, extra=None):
    """Shared SPDX-2.3 review document envelope; licensing stays NOASSERTION."""
    document = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": name,
        "documentNamespace": namespace,
        "creationInfo": {
            "creators": list(creators),
            "created": created,
            "comment": creation_comment,
        },
        "comment": comment,
        "packages": [package],
        "files": files,
        "relationships": relationships,
    }
    if extra:
        document.update(extra)
    return document


def builder_identity(committed, executed, path=None):
    """Unsigned builder identity: committed vs executed bytes, never a signer."""
    record = {"path": path} if path is not None else {}
    record.update({
        "committed_sha256": sha256(committed),
        "executed_sha256": sha256(executed),
        "matches_committed_bytes": executed == committed,
    })
    return record


def provenance_envelope(schema, status, revision, tree, created, builder, subject):
    """Shared unsigned provenance envelope; never a signature or admission."""
    return {
        "schema": schema,
        "status": status,
        "normative_admission": False,
        "source_authentication": "NOT VERIFIED",
        "signature": "NONE",
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "source_tree": tree,
        "source_commit_time": created,
        "builder": builder,
        "subject": subject,
    }


def review_metadata(repo, revision, raw):
    """Generate reproducible review-only SBOM and unsigned source provenance."""
    require(raw == build_bundle(repo, revision), "archive does not match exact revision")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    archive_hash = sha256(raw)
    files = []
    file_ids = []
    sha1s = []
    for number, (name, data) in enumerate(sorted(members.items()), 1):
        digest = hashlib.sha1(data).hexdigest()
        sha1s.append(digest)
        file_id = f"SPDXRef-File-{number}"
        file_ids.append(file_id)
        comment = ("Source candidate manifest declares MIT; individual normative rights "
                   "review remains open." if name == "delivery.json" else None)
        files.append(spdx_file_entry(
            file_id, f"./{name}",
            [{"algorithm": "SHA1", "checksumValue": digest},
             {"algorithm": "SHA256", "checksumValue": sha256(data)}],
            comment=comment))
    timestamp = commit_timestamp(repo, revision)
    package = {
        "SPDXID": "SPDXRef-ReviewBundle", "name": f"oaif-{VERSION}-review",
        "versionInfo": VERSION, "packageFileName": ARCHIVE,
        "downloadLocation": "NOASSERTION", "filesAnalyzed": True,
        "packageVerificationCode": {"packageVerificationCodeValue":
            package_verification_code(sha1s)},
        "checksums": [{"algorithm": "SHA256", "checksumValue": archive_hash}],
        "licenseConcluded": "NOASSERTION", "licenseDeclared": "NOASSERTION",
        "licenseInfoFromFiles": ["NOASSERTION"], "copyrightText": "NOASSERTION",
    }
    sbom = spdx_document(
        name=f"OAIF {VERSION} experimental review inventory",
        namespace=f"https://github.com/zarc-labs/OAIF/spdx/review/{revision}/{archive_hash}",
        created=timestamp,
        creators=["Tool: OAIF review bundle builder"],
        creation_comment="Timestamp is derived from source commit for reproducible generation.",
        comment=("Review-only inventory; no production qualification or package-wide "
                 "license conclusion."),
        package=package, files=files,
        relationships=spdx_relationships("SPDXRef-ReviewBundle", file_ids))
    lock = committed_bytes(repo, revision, "tests/requirements.txt")
    dependencies = {
        "schema": "oaif.review-verification-dependencies/1",
        "scope": "VERIFICATION_ONLY_DECLARED_LOCK_NOT_RUNTIME_OR_INSTALLED_SBOM",
        "source_commit": revision, "lock_sha256": sha256(lock),
        "lock_git_blob": git_blob(lock),
        "dependencies": parse_verification_lock(lock),
    }
    result = {"review-sbom.spdx.json": json_bytes(sbom),
              "review-verification-dependencies.json": json_bytes(dependencies)}
    committed_builder = committed_bytes(repo, revision, "governance/build_review_bundle.py")
    executed_builder = Path(__file__).read_bytes()
    provenance = provenance_envelope(
        "oaif.unsigned-review-provenance/1", "REVIEW_CANDIDATE", revision,
        commit_tree(repo, revision), timestamp,
        builder_identity(committed_builder, executed_builder),
        {"name": ARCHIVE, "sha256": archive_hash})
    provenance.update({
        "production_qualification": "NOT RUN",
        "metadata": {name: sha256(data) for name, data in sorted(result.items())},
    })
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
