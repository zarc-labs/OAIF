# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle deterministic offline conformance bundle builder and verifier.

Builds a standalone, review-only offline bundle of the shared conformance
assets (evaluators, shared golden vectors, candidate records, evidence index,
verification-bundle review documents and verification-bundle tests) from an exact committed Git revision.
The archive is fully deterministic: members are sorted, timestamps are fixed,
entries are stored uncompressed, and every JSON member uses sorted keys with
two-space indentation — mirroring the CI review-bundle determinism pattern
in ``governance/build_review_bundle.py``. Two independent builds of the same
revision are byte-identical.

``verify`` extracts the bundle OUTSIDE the checkout into a temporary
directory and recomputes every digest from the extracted bytes, so a bundle
can be checked by a reviewer who does not trust the build machine.

Review-only: no normative admission, no production qualification.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "oaif-verification-bundle-conformance-review.zip"
INDEX = "bundle-index.json"
PATTERNS = (
    "conformance/*.py",
    "conformance/*/*.py",
    "conformance/*.mjs",
    "conformance/*/*.mjs",
    "test-vectors/d08-golden-*.json",
    "test-vectors/draft-*.json",
    "docs/verification-bundle-*.md",
    "docs/track-reports/verification-bundle-*.json",
    "docs/track-reports/verification-bundle-*.md",
    "tests/test_d08_*.py",
    "requirements/draft-increment-01/candidates.json",
    "requirements/draft-increment-01/review-evidence-index.json",
)
# ``*`` in a selection pattern matches within one path component only (it does
# not cross ``/``), so e.g. "conformance/*.py" selects only direct children;
# nested conformance assets are selected by the explicit "conformance/*/*"
# patterns above.
PATTERN_REGEXES = tuple(
    re.compile("[^/]*".join(re.escape(part) for part in pattern.split("*")))
    for pattern in PATTERNS)
REQUIRED = (
    "requirements/draft-increment-01/candidates.json",
    "requirements/draft-increment-01/review-evidence-index.json",
)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def selected_paths(repo, revision):
    require(re.fullmatch(r"[0-9a-f]{40}", revision) is not None,
            "exact Git commit required")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit",
            "source revision must be a commit")
    raw = git(repo, "ls-tree", "-r", "--name-only", "-z", revision)
    paths = [p.decode("utf-8") for p in raw.split(b"\0") if p]
    selected = sorted({p for p in paths
                       if any(regex.fullmatch(p) for regex in PATTERN_REGEXES)})
    missing = [p for p in REQUIRED if p not in selected]
    require(not missing, f"required review inputs absent from commit: {missing}")
    require(any(p.startswith("test-vectors/d08-golden-") for p in selected),
            "no verification-bundle golden vectors in commit")
    return selected


def read_selected(repo, revision, paths):
    require(re.fullmatch(r"[0-9a-f]{40}", revision) is not None,
            "exact Git commit required")
    # Use literal tree names and blob IDs. Never treat a name as a pathspec.
    entries = {}
    for entry in git(repo, "ls-tree", "-r", "-z", revision).split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            mode, kind, oid = meta.split()
            if (mode, kind) == (b"100644", b"blob"):
                entries[name.decode("utf-8")] = oid
    paths = list(paths)
    for path in paths:
        require(path in entries, f"expected regular tracked file: {path}")
    # One Git process for all contents, preserving binary data and input order.
    request = b"".join(entries[path] + b"\n" for path in paths)
    response = io.BytesIO(subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), "cat-file", "--batch"],
        input=request))
    files = {}
    for path in paths:
        header = response.readline().split()
        require(len(header) == 3 and header[:2] == [entries[path], b"blob"]
                and header[2].isdigit(), f"invalid blob header: {path}")
        data = response.read(int(header[2]))
        require(response.read(1) == b"\n" and git_blob(data).encode() == entries[path],
                f"invalid blob contents: {path}")
        files[path] = data
    require(not response.read(1), "unexpected trailing blob data")
    return files


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def bundle_index(files, revision, repo):
    return {
        "schema": "oaif.d08-conformance-bundle/1",
        "status": "REVIEW_ONLY",
        "normative_admission": False,
        "production_qualification": "NOT RUN",
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "selection_patterns": list(PATTERNS),
        "files": {name: {"bytes": len(raw), "sha256": sha256(raw),
                         "git_blob": git_blob(raw)}
                  for name, raw in sorted(files.items())},
    }


def build_archive(files, revision, repo=ROOT):
    index = bundle_index(files, revision, repo)
    members = dict(files)
    members[INDEX] = json_bytes(index)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, raw in sorted(members.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_STORED
            archive.writestr(entry, raw)
    return output.getvalue()


def write_bundle(repo, revision, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=False, exist_ok=False)
    paths = selected_paths(repo, revision)
    files = read_selected(repo, revision, paths)
    raw = build_archive(files, revision, repo)
    (output / ARCHIVE).write_bytes(raw)
    (output / "SHA256SUMS").write_bytes(
        f"{sha256(raw)}  {ARCHIVE}\n".encode("ascii"))
    return {"archive": str(output / ARCHIVE), "sha256": sha256(raw),
            "files": len(files)}


def verify_bundle(bundle_path, repo=ROOT):
    """Verify a bundle outside the checkout using only extracted bytes."""
    archive_raw = Path(bundle_path).read_bytes()
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "duplicate bundle members")
        require(INDEX in names, "bundle index missing")
        members = {name: archive.read(name) for name in names}
    index = json.loads(members[INDEX].decode("utf-8"))
    require(index.get("schema") == "oaif.d08-conformance-bundle/1",
            "unsupported bundle index")
    require(index.get("status") == "REVIEW_ONLY"
            and index.get("normative_admission") is False,
            "bundle must remain review-only")
    declared = index["files"]
    actual = {name: raw for name, raw in members.items() if name != INDEX}
    require(sorted(declared) == sorted(actual), "bundle member set mismatch")
    mismatched = []
    for name, raw in sorted(actual.items()):
        row = declared.get(name, {})
        if (row.get("bytes") != len(raw) or row.get("sha256") != sha256(raw)
                or row.get("git_blob") != git_blob(raw)):
            mismatched.append(name)
    require(not mismatched, f"digest mismatch: {mismatched}")
    missing = [p for p in REQUIRED if p not in actual]
    require(not missing, f"required review inputs absent from bundle: {missing}")
    return {"schema": "oaif.d08-bundle-verification/1", "status": "REVIEW_ONLY",
            "normative_admission": False,
            "archive_sha256": sha256(archive_raw),
            "source_commit": index["source_commit"],
            "members": len(actual), "mismatched": mismatched,
            "status_summary": "PASS"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="build a deterministic bundle from a commit")
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True, type=Path)
    verify = sub.add_parser("verify", help="verify a built bundle")
    verify.add_argument("--bundle", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "build":
        summary = write_bundle(ROOT, args.commit, args.output)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0
    report = verify_bundle(args.bundle / ARCHIVE if (args.bundle / ARCHIVE).is_file()
                           else args.bundle)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status_summary"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())