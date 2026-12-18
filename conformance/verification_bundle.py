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

Execution binding (finding OAIF-C04)
------------------------------------
A bundle is an *archive*, and an archive proves only that bytes match. Since a
member digest cannot show that any check actually ran, ``build`` requires an
execution report (the JSON produced by ``conformance.run_review``,
``conformance.verification_golden_runner`` or
``conformance.verification_crosslang_aggregate``) to claim anything stronger:
every member record then carries ``executed``, ``exit_code``, ``source_commit``
and the ``fixture_sha256`` map recorded by the check that consumed it. Without
such a report -- or with any member left unexecuted -- the index status is
``INCOMPLETE`` and can never be ``PASS``. ``verify`` re-derives those fields
from the extracted bytes instead of trusting the index: it re-checks the
recorded fixture digests against the members actually present and against the
declared ``source_commit``/``source_tree`` shape. A bundle whose evidence does
not survive that re-check is reported ``INCOMPLETE``, not ``PASS``.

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
EXECUTION_SCHEMA = "oaif.d08-bundle-executions/1"
EXECUTIONS = "bundle-executions.json"
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")


def check_records(name, raw):
    """Normalize one accepted execution report into per-check evidence records.

    Only reports that bind an exact ``source_commit`` and carry a process exit
    code per check qualify. A report that merely asserts a status, or that names
    a symbolic revision, is refused here rather than downgraded later.
    """
    try:
        report = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"execution report {name} is not JSON: {error}") from error
    require(isinstance(report, dict), f"execution report {name} must be an object")
    commit = report.get("source_commit")
    require(isinstance(commit, str) and HEX40.fullmatch(commit),
            f"execution report {name} must bind an exact 40-hex source_commit")
    hashed = report.get("fixture_and_specification_sha256")
    hashed = sorted(hashed) if isinstance(hashed, dict) else []
    rows = []
    for row in report.get("results", []) or []:
        if not isinstance(row, dict) or row.get("name") is None:
            continue
        rows.append({"harness": f"{name}:{row['name']}",
                     "executed": isinstance(row.get("exit_code"), int),
                     "exit_code": row.get("exit_code"),
                     "consumes": list(hashed)})
    for row in report.get("checks", []) or []:
        if not isinstance(row, dict) or row.get("name") is None:
            continue
        rows.append({"harness": f"{name}:{row['name']}",
                     "executed": isinstance(row.get("exit_code"), int),
                     "exit_code": row.get("exit_code"),
                     "consumes": list(row.get("vector_sources", []))})
    require(rows, f"execution report {name} records no check with an exit code")
    return commit, rows


def load_execution_reports(paths):
    """Read and merge the supplied execution reports into one evidence record."""
    commits, rows = set(), []
    for path in paths or []:
        raw = Path(path).read_bytes()
        commit, report_rows = check_records(Path(path).name, raw)
        commits.add(commit)
        rows.extend(report_rows)
    require(len(commits) <= 1, f"execution reports bind different commits: {sorted(commits)}")
    return {"source_commit": next(iter(commits)) if commits else None, "rows": rows}


def execution_records(files, evidence):
    """Build one execution record per bundle member from the merged evidence."""
    harness_vectors = {row["harness"]: [source for source in row["consumes"]
                                        if source.startswith("test-vectors/")]
                       for row in evidence["rows"]}
    consumed = {}
    for row in evidence["rows"]:
        if not row["executed"] or row["exit_code"] != 0:
            continue
        for source in row["consumes"]:
            consumed.setdefault(source, set()).add(row["harness"])
    records = {}
    for path in sorted(files):
        harnesses = sorted(consumed.get(path, ()))
        vectors = sorted({vector for harness in harnesses
                          for vector in harness_vectors.get(harness, ()) if vector in files})
        records[path] = {
            "executed": bool(harnesses),
            "exit_code": 0 if harnesses else None,
            "source_commit": evidence["source_commit"] if harnesses else None,
            "harnesses": harnesses,
            "fixture_sha256": {vector: sha256(files[vector]) for vector in vectors},
        }
    return records



def bundle_status(records):
    """PASS only when every member record is executed, clean, commit-bound and digest-bound."""
    blockers = []
    for path, record in sorted(records.items()):
        if not record["executed"]:
            blockers.append(f"no executed check consumed this member: {path}")
            continue
        if record["exit_code"] != 0:
            blockers.append(f"non-zero exit code {record['exit_code']}: {path}")
        if not (isinstance(record["source_commit"], str)
                and HEX40.fullmatch(record["source_commit"])):
            blockers.append(f"execution not bound to an exact commit: {path}")
        if not record["fixture_sha256"] or not all(
                HEX64.fullmatch(digest) for digest in record["fixture_sha256"].values()):
            blockers.append(f"fixture digests absent or malformed: {path}")
    return ("PASS" if not blockers else "INCOMPLETE"), blockers


def require_execution_fields(index, actual):
    """Re-validate execution fields from extracted bytes; never trust the index alone."""
    problems = []
    for name, raw in sorted(actual.items()):
        record = index["files"].get(name, {})
        if not isinstance(record.get("executed"), bool):
            problems.append(f"{name}: member record has no executed flag")
            continue
        if not record["executed"]:
            problems.append(f"{name}: member was not executed")
            continue
        if not isinstance(record.get("exit_code"), int) or record["exit_code"] != 0:
            problems.append(f"{name}: exit code {record.get('exit_code')!r} is not a clean run")
        commit = record.get("source_commit")
        if not (isinstance(commit, str) and HEX40.fullmatch(commit)):
            problems.append(f"{name}: execution is not bound to an exact source_commit")
        elif commit != index.get("source_commit"):
            problems.append(f"{name}: execution commit differs from the bundle commit")
        fixtures = record.get("fixture_sha256")
        if not isinstance(fixtures, dict) or not fixtures:
            problems.append(f"{name}: no fixture digests recorded")
            continue
        for fixture, digest in sorted(fixtures.items()):
            if fixture not in actual:
                problems.append(f"{name}: recorded fixture {fixture} is not in the bundle")
            elif sha256(actual[fixture]) != digest:
                problems.append(f"{name}: recorded digest for {fixture} does not match the bytes")
    return problems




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


def bundle_index(files, revision, repo, evidence=None):
    rows = (evidence or {}).get("rows", [])
    records = execution_records(files, {"source_commit": (evidence or {}).get("source_commit"),
                                       "rows": rows}) if rows else {
        name: {"executed": False, "exit_code": None, "source_commit": None,
               "harnesses": [], "fixture_sha256": {}} for name in sorted(files)}
    status, blockers = bundle_status(records)
    return {
        "schema": "oaif.d08-conformance-bundle/1",
        "status": "REVIEW_ONLY",
        "normative_admission": False,
        "production_qualification": "NOT RUN",
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "selection_patterns": list(PATTERNS),
        "execution_evidence": {
            "records_present": bool(rows),
            "reports": sorted({row["harness"].split(":", 1)[0] for row in rows}),
            "report_source_commit": (evidence or {}).get("source_commit"),
            "bound_to_source_commit": (evidence or {}).get("source_commit") == revision,
            "members_total": len(records),
            "members_executed": sum(1 for record in records.values() if record["executed"]),
            "blockers": blockers,
            "schema": EXECUTION_SCHEMA,
            "independent_qualification": "NOT RUN",
        },
        "status_summary": status,
        "files": {name: dict({"bytes": len(raw), "sha256": sha256(raw),
                              "git_blob": git_blob(raw)}, **records[name])
                  for name, raw in sorted(files.items())},
    }


def build_archive(files, revision, repo=ROOT, evidence=None):
    index = bundle_index(files, revision, repo, evidence)
    members = dict(files)
    members[INDEX] = json_bytes(index)
    members[EXECUTIONS] = json_bytes({"schema": EXECUTION_SCHEMA,
                                      "source_commit": revision,
                                      "records": index["files"],
                                      "status_summary": index["status_summary"]})
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, raw in sorted(members.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_STORED
            archive.writestr(entry, raw)
    return output.getvalue()


def write_bundle(repo, revision, output_dir, execution_reports=None):
    output = Path(output_dir)
    output.mkdir(parents=False, exist_ok=False)
    paths = selected_paths(repo, revision)
    files = read_selected(repo, revision, paths)
    evidence = load_execution_reports(execution_reports)
    if evidence["rows"]:
        require(evidence["source_commit"] == revision,
                f"execution report is bound to {evidence['source_commit']}, not {revision}")
    raw = build_archive(files, revision, repo, evidence)
    (output / ARCHIVE).write_bytes(raw)
    (output / "SHA256SUMS").write_bytes(
        f"{sha256(raw)}  {ARCHIVE}\n".encode("ascii"))
    index = json.loads(_member_from_zip(raw, INDEX).decode("utf-8"))
    return {"archive": str(output / ARCHIVE), "sha256": sha256(raw),
            "files": len(files), "status_summary": index["status_summary"],
            "members_executed": index["execution_evidence"]["members_executed"],
            "members_total": index["execution_evidence"]["members_total"],
            "execution_reports": index["execution_evidence"]["reports"]}


def _member_from_zip(raw, name):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return archive.read(name)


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
    actual = {name: raw for name, raw in members.items() if name not in (INDEX, EXECUTIONS)}
    require(EXECUTIONS in members, "execution evidence member missing")
    evidence = json.loads(members[EXECUTIONS].decode("utf-8"))
    require(evidence.get("schema") == EXECUTION_SCHEMA, "unsupported execution evidence")
    require(evidence.get("records") == declared,
            "execution evidence records differ from the index")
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
    for field in ("source_commit", "source_tree"):
        value = index.get(field)
        require(isinstance(value, str) and HEX40.fullmatch(value),
                f"bundle index {field} is not an exact 40-hex revision")
    # Digests alone are not verification: re-derive the execution fields from the
    # extracted bytes and refuse a PASS the records cannot support.
    problems = require_execution_fields(index, actual)
    claimed = index.get("status_summary")
    require(claimed in ("PASS", "INCOMPLETE"), "bundle index status_summary invalid")
    if claimed == "PASS" and problems:
        require(not problems, f"index declares PASS without execution evidence: {problems[:5]}")
    status = "PASS" if not problems else "INCOMPLETE"
    return {"schema": "oaif.d08-bundle-verification/1", "status": "REVIEW_ONLY",
            "normative_admission": False,
            "archive_sha256": sha256(archive_raw),
            "source_commit": index["source_commit"],
            "source_tree": index["source_tree"],
            "members": len(actual), "mismatched": mismatched,
            "members_executed": sum(1 for row in declared.values() if row.get("executed")),
            "declared_status_summary": claimed,
            "status_summary": status,
            "blockers": problems[:20], "blocker_count": len(problems),
            "digest_integrity_only": bool(problems),
            "note": ("PASS requires an executed-check record (exit code, source commit, "
                     "fixture digests) for every bundle member, re-validated from the extracted "
                     "bytes; INCOMPLETE means the archive is intact but execution is unproven")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="build a deterministic bundle from a commit")
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True, type=Path)
    build.add_argument("--execution-report", action="append", default=[], type=Path,
                       help="JSON report from an executed check run (repeatable); without it "
                            "the built bundle is INCOMPLETE and can never claim PASS")
    verify = sub.add_parser("verify", help="verify a built bundle")
    verify.add_argument("--bundle", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "build":
        summary = write_bundle(ROOT, args.commit, args.output, args.execution_report)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0
    report = verify_bundle(args.bundle / ARCHIVE if (args.bundle / ARCHIVE).is_file()
                           else args.bundle)
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"PASS": 0, "INCOMPLETE": 2}.get(report["status_summary"], 1)


if __name__ == "__main__":
    raise SystemExit(main())
