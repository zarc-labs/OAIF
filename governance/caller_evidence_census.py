# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build exact-revision literal caller evidence for the shared record types.

This is review input only. For every record type in
``governance/shared-record-review-index.json`` it runs a literal substring
search (``git grep -F``) of the exact record-type identity at one exact
commit of each downstream repository and records the matching paths, Git blob
identities and line numbers. Literal matches are path/line evidence, not
semantic producer/consumer analysis, caller behaviour review, vendor-copy
disposition or rights clearance. Historical snapshots are never rewritten.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from governance.build_review_bundle import git
from governance.validate_census import read_tree

ROOT = Path(__file__).resolve().parents[1]
INDEX = "governance/shared-record-review-index.json"
OUTPUT = "governance/record-type-caller-evidence-2026-12-17.json"
SCHEMA = "oaif.record-type-caller-evidence/1"
LIMITATIONS = [
    "Literal substring matches are path/line evidence only; they are not semantic caller analysis, "
    "producer behaviour review or conformance evidence.",
    "Documentation, coverage manifests and fixtures may match without being runtime callers; "
    "role classification per anchor remains pending.",
    "Vendor-copy and product-only disposition and rights clearance require owner/legal review "
    "and are NOT_RECORDED here.",
    "The evidence is bound to the exact recorded commits; later downstream revisions may differ.",
]


def resolve_commit(repository, ref):
    return git(repository, "rev-parse", "--verify", ref + "^{commit}").strip().decode("ascii")


def literal_matches(repository, commit, needle):
    """Return {path: [line numbers]} for literal occurrences of needle at commit."""
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repository),
         "grep", "-F", "-n", "-e", needle, commit],
        check=False, capture_output=True)
    if result.returncode == 1:
        return {}
    if result.returncode != 0:
        raise ValueError(f"git grep failed for {repository}: {result.stderr.decode('utf-8', 'replace')}")
    matches = {}
    for raw in result.stdout.split(b"\n"):
        if not raw:
            continue
        parts = raw.split(b":", 3)
        if len(parts) != 4:
            raise ValueError("unexpected git grep output line")
        path = parts[1].decode("utf-8")
        line = int(parts[2])
        matches.setdefault(path, []).append(line)
    return {path: sorted(set(lines)) for path, lines in sorted(matches.items())}


def build(paths, ref):
    index = json.loads((ROOT / INDEX).read_text(encoding="utf-8"))
    record_types = [row["record_type"] for row in index["records"]]
    sources = {}
    trees = {}
    for name, path in paths.items():
        repository = Path(path)
        commit = resolve_commit(repository, ref)
        tree, blobs = read_tree(repository, commit)
        sources[name] = {"ref": ref, "commit": commit, "tree": tree,
                         "blob_count": len(blobs)}
        trees[name] = (repository, commit, blobs)
    records = []
    without_evidence = []
    for record_type in record_types:
        per_repository = {}
        total_files = 0
        for name, (repository, commit, blobs) in trees.items():
            found = literal_matches(repository, commit, record_type)
            rows = [{"path": path, "git_blob": blobs.get(path),
                     "lines": lines, "match_count": len(lines)}
                    for path, lines in found.items()]
            per_repository[name] = rows
            total_files += len(rows)
        if total_files == 0:
            without_evidence.append(record_type)
        records.append({"record_type": record_type,
                        "literal": record_type,
                        "repositories": per_repository,
                        "total_files": total_files})
    return {"schema": SCHEMA, "status": "REVIEW_INPUT_ONLY",
            "normative_admission": False, "authority": "zarc-labs/ZARC",
            "method": "git grep -F literal substring search of the exact record-type identity "
                      "at the recorded commit of each downstream repository",
            "record_index_input": INDEX,
            "sources": sources, "records": records,
            "summary": {"record_types": len(record_types),
                        "record_types_with_literal_evidence": len(record_types) - len(without_evidence),
                        "record_types_without_literal_evidence": len(without_evidence)},
            "record_types_without_literal_evidence": without_evidence,
            "limitations": LIMITATIONS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zarc", type=Path, required=True)
    parser.add_argument("--studio", type=Path, required=True)
    parser.add_argument("--ref", default="origin/main")
    parser.add_argument("--output", default=None,
                        help=f"default: print canonical JSON; use '{OUTPUT}' to refresh the recorded artifact")
    args = parser.parse_args()
    try:
        report = build({"zarc-labs/ZARC": args.zarc, "zarc-labs/ZARC-Studio": args.studio},
                       args.ref)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Caller evidence refused: {error}\n")
    raw = (json.dumps(report, indent=2, sort_keys=False, ensure_ascii=False) + "\n").encode("utf-8")
    if args.output:
        Path(args.output).write_bytes(raw)
        print(f"Recorded literal caller evidence for {report['summary']['record_types']} record types "
              f"at the exact recorded commits; no semantic or rights clearance inferred.")
    else:
        sys.stdout.write(raw.decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())