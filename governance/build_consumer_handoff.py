"""Build review-only handoff metadata and reproduce existing consumer parity."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import ROOT
from governance.validate_census import committed_bytes, verify_candidate_parity
from governance.draft_registry import inventory, load
from governance.build_draft_profile_bundle import bundle

SNAPSHOT = "governance/consumer-adoption-review.json"
ZARC = "zarc-labs/ZARC"
STUDIO = "zarc-labs/ZARC-Studio"


def handoff(repo, revision, archive, conformance):
    snapshot = load(committed_bytes(repo,revision,SNAPSHOT))
    if (snapshot["scope"] != "REVIEW_ONLY" or snapshot["normative_admission"] is not False
            or snapshot["authority"] != ZARC):
        raise ValueError("review snapshot status mismatch")
    files, coverage = inventory(lambda name: committed_bytes(repo,revision,name))
    hashes = {name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(files.items())}
    if (conformance.get("source_commit")!=revision or conformance.get("status")!="PASS"
            or conformance.get("scope")!="REVIEW_ONLY"
            or conformance.get("normative_admission") is not False
            or conformance.get("fixture_and_specification_sha256")!=hashes
            or conformance.get("contracts")!=sorted(coverage)):
        raise ValueError("review conformance identity or outcome mismatch")
    if archive != bundle(repo,revision):
        raise ValueError("draft archive differs from exact committed package")
    return {"schema":"oaif.draft-consumer-handoff/1","scope":"REVIEW_ONLY",
            "candidate_repository":"zarc-labs/OAIF","candidate_commit":revision,
            "archive_sha256":hashlib.sha256(archive).hexdigest(),
            "archive_bytes":len(archive),"contracts":sorted(coverage),
            "registry_sha256":hashes["registry/draft-interfaces.json"],
            "existing_consumer_review":snapshot,
            "status":"PROPOSED_REVIEW_HANDOFF_NOT_CONSUMED","authority":ZARC,
            "normative_admission":False,"consumer_migration":"NOT RUN",
            "runtime_conformance":"NOT RUN","production_qualification":"NOT RUN"}


def verify_existing(repo, revision, zarc, studio):
    snapshot = load(committed_bytes(repo,revision,SNAPSHOT))
    zr = snapshot["source_revisions"][ZARC]["commit"]
    sr = snapshot["source_revisions"][STUDIO]["commit"]
    evidence = verify_candidate_parity(repo,revision,zarc,zr,studio,sr)
    expected_pin = snapshot["synthetic_candidate"]["consumer_review_pin"]
    manifest = committed_bytes(repo,revision,expected_pin["manifest_path"])
    for clone, ref in ((zarc,zr),(studio,sr)):
        if (load(committed_bytes(clone,ref,"docs/oaif-review-pin.json"))!=expected_pin
                or committed_bytes(clone,ref,"docs/oaif-review-manifest.json")!=manifest):
            raise ValueError("existing review documents differ")
    if committed_bytes(repo,expected_pin["candidate_commit"],expected_pin["manifest_path"])!=manifest:
        raise ValueError("historical OAIF review manifest differs")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit",required=True)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--conformance",type=Path)
    parser.add_argument("--zarc",type=Path)
    parser.add_argument("--studio",type=Path)
    args = parser.parse_args()
    try:
        if args.zarc and args.studio and not args.archive and not args.conformance:
            report = verify_existing(ROOT,args.commit,args.zarc,args.studio)
        elif args.archive and args.conformance and not args.zarc and not args.studio:
            report = handoff(ROOT,args.commit,args.archive.read_bytes(),load(args.conformance.read_bytes()))
        else:
            parser.error("supply archive and conformance, or both consumer clones")
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as error:
        parser.exit(1,f"Review handoff refused: {error}\n")
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
