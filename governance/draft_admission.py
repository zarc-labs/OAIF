"""Revision-bound review admission matrix, without normative admission authority."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import ROOT, git
from governance.validate_census import committed_bytes
from governance.draft_registry import inventory, load

RECORDS = (
    "governance/admission-readiness.json",
    "governance/project-policy-decision.json",
    "governance/interface-discovery-2026-12-15.json",
    "governance/shared-record-anchor-increment.json",
    "governance/local-tree-disposition.json",
    "governance/batch-integration-direction.md",
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build_report(repo, revision, conformance=None):
    files, coverage = inventory(lambda name: committed_bytes(repo, revision, name))
    hashes = {name: sha(raw) for name, raw in sorted(files.items())}
    records = {name: committed_bytes(repo, revision, name) for name in RECORDS}
    admission = load(records[RECORDS[0]])
    policy = load(records[RECORDS[1]])
    discovery = load(records[RECORDS[2]])
    anchors = load(records[RECORDS[3]])
    ledger = load(records[RECORDS[4]])
    if (admission["normative_admission"] is not False
            or policy["execution"]["normative_admission"] is not False
            or policy["execution"]["publication_authorized_for_specific_revision"] is not False
            or discovery["normative_admission"] is not False
            or anchors["normative_admission"] is not False):
        raise ValueError("review-only readiness rules cannot admit this state")
    verification = {}
    if conformance is not None:
        if (conformance.get("schema") != "oaif.draft-conformance-report/2"
                or conformance.get("source_commit") != revision
                or conformance.get("execution_source") != "EXACT_COMMIT_ARCHIVE"
                or conformance.get("fixture_and_specification_sha256") != hashes
                or conformance.get("contracts") != sorted(coverage)
                or conformance.get("scope") != "REVIEW_ONLY"
                or conformance.get("normative_admission") is not False
                or conformance.get("tracked_worktree_dirty") is not False):
            raise ValueError("conformance report revision or scope mismatch")
        if set(conformance["coverage"]) != set(coverage):
            raise ValueError("conformance contract coverage mismatch")
        results = {r["name"]:r["status"] for r in conformance["results"]}
        if len(results) != len(conformance["results"]):
            raise ValueError("duplicate conformance check")
        for identifier, row in coverage.items():
            actual = conformance["coverage"][identifier]
            if any(actual.get(key) != row[key] for key in ("revision","vectors","checks","independent_review")):
                raise ValueError("conformance row identity mismatch")
            expected = "PASS" if all(results.get(check) == "PASS" for check in row["checks"]) else "FAIL"
            if actual.get("status") != expected:
                raise ValueError("conformance row outcome mismatch")
            verification[identifier] = expected
    registry = load(files["registry/draft-interfaces.json"])
    rows = []
    for entry in registry["entries"]:
        identifier = entry["id"]
        paths = {key: entry[key] for key in ("specification","vectors","schema","idl") if key in entry}
        rows.append({"contract":identifier,"revision":entry["revision"],"kind":entry["kind"],
                     "artifacts":{key:{"path":path,"sha256":hashes[path],"rights":"NOT_RECORDED"}
                                  for key,path in paths.items()},
                     "review_checks":coverage[identifier]["checks"],
                     "review_vector_ids":coverage[identifier]["vectors"],
                     "review_execution":verification.get(identifier,"NOT_SUPPLIED"),
                     "independent_review":"NOT_RECORDED","rights_clearance":"NOT_RECORDED",
                     "namespace_clearance":"NOT_RECORDED","normative_admission":False,
                     "production_qualification":False,"consumer_acceptance":"NOT_RECORDED"})
    tracked = {p.decode("utf-8") for p in git(repo,"ls-tree","-r","--name-only","-z",revision).split(b"\0") if p}
    dispositions = [entry["path"] for entry in ledger["entries"]]
    if set(dispositions) != tracked or len(dispositions) != len(tracked):
        raise ValueError("disposition coverage mismatch")
    return {"schema":"oaif.draft-admission-matrix/1","source_commit":revision,
            "source_tree":git(repo,"rev-parse",revision+"^{tree}").decode().strip(),
            "record_sha256":{name:sha(raw) for name,raw in records.items()},
            "scope":"REVIEW_ONLY","production_publication_authorized":False,
            "normative_admission":False,"status":"BLOCKED",
            "source_authentication":"NOT VERIFIED",
            "current_contract_authority":admission["current_authority"],
            "summary":{"draft_contracts":len(rows),"normative_admitted":0,
                       "rights_cleared":0,"tracked_paths":len(tracked),
                       "review_execution_pass":sum(r["review_execution"]=="PASS" for r in rows),
                       "historical_shared_record_types":anchors["summary"]["records"],
                       "additional_interface_candidates":anchors["summary"]["candidates"]},
            "contracts":rows,"historical_admission_decisions":admission["decisions"],
            "open_gates":["artifact-specific rights and licensing","public namespace and trademark clearance",
                          "independent semantic and conformance review","production SDK and platform qualification",
                          "branch policy administration","signed provenance and immutable release authorization",
                          "actual ZARC and Studio compatibility and approved cutover"],
            "limitations":["Review report consistency is not source authentication.",
                           "Static discovery does not establish runtime callers.",
                           "No rights, release, or independent approval is inferred from passing CI."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit",required=True)
    parser.add_argument("--conformance",type=Path)
    parser.add_argument("--require-production",action="store_true")
    args = parser.parse_args()
    try:
        evidence = load(args.conformance.read_bytes()) if args.conformance else None
        report = build_report(ROOT,args.commit,evidence)
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as error:
        parser.exit(1,f"Draft admission report refused: {error}\n")
    print(json.dumps(report,indent=2,sort_keys=True))
    return 2 if args.require_production else 0


if __name__ == "__main__":
    raise SystemExit(main())
