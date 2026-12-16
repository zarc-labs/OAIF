"""Record deterministic, unsigned review provenance for OAIF subjects.

Provenance here is an inventory of what was built from which exact commit; it
is explicitly UNSIGNED and NOT VERIFIED. This module never performs or claims
signing, source authentication, rights clearance, license grants, formal
release, or adoption. Those remain owner-gated acts.

Determinism rules:
- Canonical JSON output (sorted keys, two-space indent, trailing LF).
- The recorded timestamp derives from the source commit epoch, never the wall
  clock, so the same commit and subject always yield identical bytes.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

from governance.build_review_bundle import ROOT, git, git_blob, json_bytes, require, sha256
from governance.release_manifest import require_exact_commit

SCHEMA = "oaif.d09-review-provenance/1"
RECORDER_PATH = "governance/provenance_recorder.py"


def commit_timestamp(repo, revision):
    epoch = int(git(repo, "show", "-s", "--format=%ct", revision).strip())
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def committed_subject(repo, revision, tree_path):
    """Locate a repo-relative subject path in the committed tree, if present."""
    if not tree_path or tree_path.startswith("/") or re.fullmatch(r"[A-Za-z]:.*", tree_path):
        return None
    try:
        entry = git(repo, "ls-tree", revision, "--", tree_path).split()
    except subprocess.CalledProcessError:
        return None
    if len(entry) != 4 or entry[1] != b"blob":
        return None
    raw = git(repo, "show", f"{revision}:{tree_path}")
    return {"path": tree_path, "git_blob": entry[2].decode("ascii"),
            "bytes": len(raw), "sha256": sha256(raw)}


def record_provenance(repo, revision, subject_path):
    """Return deterministic provenance bytes for a subject at an exact commit."""
    require_exact_commit(repo, revision)
    subject = Path(subject_path)
    require(subject.is_file(), f"subject file not found: {subject}")
    raw = subject.read_bytes()
    try:
        tree_path = subject.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        tree_path = subject.as_posix()
    subject_record = {
        "declared_path": subject.as_posix(),
        "bytes": len(raw),
        "sha256": sha256(raw),
        "git_blob": git_blob(raw),
    }
    committed = committed_subject(repo, revision, tree_path)
    if committed is None:
        subject_record.update({"present_in_committed_tree": False,
                               "matches_committed_tree": None,
                               "committed_record": None})
    else:
        subject_record.update({"present_in_committed_tree": True,
                               "matches_committed_tree":
                                   committed["sha256"] == subject_record["sha256"],
                               "committed_record": committed})
    recorder = Path(__file__).resolve()
    committed_builder = git(repo, "show", f"{revision}:{RECORDER_PATH}")
    executed_builder = recorder.read_bytes()
    provenance = {
        "schema": SCHEMA,
        "status": "UNSIGNED_REVIEW_PROVENANCE",
        "normative_admission": False,
        "production_publication_authorized": False,
        "source_authentication": "NOT VERIFIED",
        "signature": "NONE",
        "rights_clearance": "NOT_RECORDED",
        "source_repository": "zarc-labs/OAIF",
        "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "source_commit_time": commit_timestamp(repo, revision),
        "builder": {
            "path": RECORDER_PATH,
            "committed_sha256": sha256(committed_builder),
            "executed_sha256": sha256(executed_builder),
            "matches_committed_bytes": executed_builder == committed_builder,
        },
        "subject": subject_record,
        "limitations": [
            "Unsigned provenance is not source authentication or a signed release.",
            "Builder identity comparison does not qualify the build environment.",
            "No rights clearance, license grant or adoption is asserted.",
        ],
    }
    return json_bytes(provenance)


def verify_provenance(repo, revision, subject_path, raw):
    """Verify provenance bytes against the exact commit and subject."""
    require_exact_commit(repo, revision)
    expected = record_provenance(repo, revision, subject_path)
    if raw != expected:
        raise ValueError("provenance record does not match the exact commit and subject")
    parsed = json.loads(raw.decode("utf-8"))
    require(parsed.get("signature") == "NONE", "provenance must remain unsigned")
    return {"verified": True, "source_commit": revision,
            "subject_sha256": parsed["subject"]["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("record", help="write deterministic unsigned provenance")
    record.add_argument("--commit", required=True)
    record.add_argument("--subject", required=True, type=Path)
    record.add_argument("--output", required=True, type=Path)
    verify = sub.add_parser("verify", help="verify provenance bytes")
    verify.add_argument("--commit", required=True)
    verify.add_argument("--subject", required=True, type=Path)
    verify.add_argument("--provenance", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "record":
            raw = record_provenance(ROOT, args.commit, args.subject)
            args.output.write_bytes(raw)
            print(f"wrote {args.output} ({len(raw)} bytes)")
        else:
            report = verify_provenance(ROOT, args.commit, args.subject,
                                       args.provenance.read_bytes())
            print(f"provenance verified for subject sha256 {report['subject_sha256']}")
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Provenance command refused: {error}\n")


if __name__ == "__main__":
    main()