# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Produce a revision-bound, non-normative release readiness report.

This is a preflight for the current review-only transition, not a production
admission engine. A future admitted release requires separately reviewed rules.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import (
    ROOT, candidate_files, committed_bytes, git, require, sha256,
    unique_manifest_fields, validate_candidate,
)
from governance.validate_census import same_counts, validate_census
from governance.validate_inventory import valid_path

DECISIONS = {
    "contract-rights", "public-namespace", "trademark-clearance",
    "license-and-contributor-terms", "semantic-and-compatibility-review",
    "independent-conformance", "release-authorization", "consumer-cutover",
}
RECORDS = (
    "governance/interface-inventory.json",
    "governance/current-source-census.json",
    "governance/initial-surface-review.json",
    "governance/admission-readiness.json",
    "governance/project-policy-decision.json",
)
ACTIONS = {
    "PACKAGE_METADATA_CANDIDATE": "Review package boundaries, consumers and redistribution rights.",
    "PUBLIC_CONTRACT_CANDIDATE": "Review semantics, portability, callers and individual rights.",
    "API_ABI_REVIEW_CANDIDATE": "Review exported API/ABI, dependencies and independent implementation feasibility.",
    "GENERATED_CANDIDATE": "Identify canonical source, generation reproducibility and rights.",
    "REVIEW_ANCHOR": "Retain as evidence; do not infer a public contract.",
}


# The recorded draft classifications are review inputs, not admission decisions.
SURFACE_DISPOSITIONS = {
    "PACKAGE_METADATA_CANDIDATE": {
        "CURRENT_SHARED_PACKAGE_METADATA_REVIEW", "AD_HOC_PROTOCOL_METADATA_REVIEW",
    },
    "PUBLIC_CONTRACT_CANDIDATE": {
        "CURRENT_SHARED_SCHEMA_REVIEW", "LOCAL_ENGINEERING_NOT_SHARED",
    },
    "API_ABI_REVIEW_CANDIDATE": {
        "PRODUCT_SDK_INSTALL_SURFACE_REVIEW", "NOT_FOUND_IN_INSPECTED_INSTALL_LISTS",
    },
    "GENERATED_CANDIDATE": {"GENERATED_CANONICAL_SOURCE_REVIEW"},
    "REVIEW_ANCHOR": {"REVIEW_REFERENCE_ONLY"},
}
CALLER_REVIEW_STATES = {"MANIFEST_AND_LOADER_SCOPE_ONLY", "NOT_RUN"}


def load_object(raw):
    record = json.loads(raw, object_pairs_hook=unique_manifest_fields)
    require(isinstance(record, dict), "expected JSON record object")
    return record


def admission_matrix(inventory, census, surface):
    errors = validate_census(census, inventory)
    require(not errors, "inventory/census inconsistency: " + "; ".join(errors))
    require(isinstance(surface, dict)
            and surface.get("format") == "oaif.initial-surface-review.draft/1"
            and surface.get("status") == "REVIEW_INPUT_ONLY"
            and surface.get("source_revisions") == inventory["source_revisions"],
            "surface review status or revision mismatch")
    rows = surface.get("rows")
    require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
            "invalid surface review rows")
    prior = {(row["repository"], row["path"]): row for row in inventory["entries"]}
    current = {(row["repository"], row["path"]): row for row in census["entries"]}
    reviewed = {}
    counts = Counter()
    for row in rows:
        require(isinstance(row.get("repository"), str) and valid_path(row.get("path")),
                "invalid surface path identity")
        key = (row["repository"], row["path"])
        require(key in prior and key not in reviewed, "unexpected or duplicate surface path")
        original = prior[key]
        require(row.get("revision") == original["revision"]
                and row.get("git_blob") == original["git_blob"]
                and row.get("rights_clearance") == "NOT_RECORDED"
                and row.get("normative_admission") is False,
                "surface identity or admission mismatch")
        disposition = row.get("disposition")
        require(isinstance(disposition, str)
                and disposition in SURFACE_DISPOSITIONS[original["category"]],
                "surface disposition incompatible with historical category")
        caller_review = row.get("caller_review")
        require(isinstance(caller_review, str) and caller_review in CALLER_REVIEW_STATES,
                "unknown surface caller review state")
        consumers = row.get("declared_studio_consumers", [])
        require(isinstance(consumers, list) and all(valid_path(path) for path in consumers)
                and len(set(consumers)) == len(consumers),
                "invalid declared consumer paths")
        counts[disposition] += 1
        reviewed[key] = row
    require(set(reviewed) == set(prior) and same_counts(surface.get("counts"), dict(counts)),
            "surface review inventory or counts mismatch")
    result = []
    for key in sorted(prior):
        old, now, review = prior[key], current[key], reviewed[key]
        actions = [ACTIONS[old["category"]]]
        if now["status"] != "UNCHANGED":
            actions.insert(0, "Reconcile source changes before further admission review.")
        if review["disposition"] == "LOCAL_ENGINEERING_NOT_SHARED":
            actions.append("Keep out of the shared package unless separately reclassified.")
        result.append({
            "repository": key[0], "path": key[1],
            "category": old["category"], "surface_disposition": review["disposition"],
            "historical_commit": old["revision"], "historical_blob": old["git_blob"],
            "census_commit": now["current_revision"], "census_blob": now["current_git_blob"],
            "census_status": now["status"], "declared_sha256": old.get("declared_sha256"),
            "declared_consumer_paths": review.get("declared_studio_consumers", []),
            "caller_review": review.get("caller_review", "NOT RECORDED"),
            "rights_clearance": "NOT_RECORDED", "normative_admission": False,
            "required_actions": actions,
        })
    return result


def build_report(repo, revision):
    raw = {path: committed_bytes(repo, revision, path) for path in RECORDS}
    inventory, census, surface, admission, policy = (
        load_object(raw[path]) for path in RECORDS
    )
    files = candidate_files(repo, revision)
    validate_candidate(files)
    contract = load_object(files["manifest.json"])["contracts"][0]
    require(admission.get("schema") == "oaif.admission-readiness/1"
            and admission.get("candidate_version") == load_object(files["manifest.json"])["version"]
            and admission.get("contract_id") == contract["id"]
            and admission.get("contract_sha256") == sha256(files["delivery.json"])
            and admission.get("current_authority") == "zarc-labs/ZARC"
            and admission.get("normative_admission") is False,
            "candidate admission record mismatch")
    decisions = admission["decisions"]
    require(isinstance(decisions, dict) and set(decisions) == DECISIONS,
            "admission decision inventory mismatch")
    require(all(value == {"state": "NOT RECORDED", "evidence": None}
                for value in decisions.values()),
            "admission transition needs separately reviewed release rules")
    require(policy.get("schema") == "oaif.project-policy-decision/1"
            and policy.get("status") == "APPROVED_PROJECT_DIRECTION"
            and policy["execution"]["production_qualified"] is False
            and policy["execution"]["publication_authorized_for_specific_revision"] is False
            and policy["execution"]["normative_admission"] is False
            and policy["execution"]["current_contract_authority"] == "zarc-labs/ZARC",
            "policy record is not the supported review-only state")
    matrix = admission_matrix(inventory, census, surface)
    source = contract["source"]
    matches = [row for row in matrix if row["repository"] == source["repository"]
               and row["path"] == source["path"]]
    require(len(matches) == 1 and matches[0]["historical_blob"] == contract["git_blob"]
            and matches[0]["declared_sha256"] == contract["sha256"],
            "candidate identity missing from historical review")
    # These are recorded blockers, not a live check of GitHub settings or legal rights.
    blockers = sorted(DECISIONS) + [
        "live-branch-policy-enforcement", "independent-full-tree-audit",
        "production-package-qualification", "signed-production-provenance",
    ]
    return {
        "schema": "oaif.review-release-readiness/1",
        "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "record_sha256": {path: sha256(data) for path, data in sorted(raw.items())},
        "target_product_version": policy["policy"]["target_product_version"],
        "status": "BLOCKED",
        "normative_admission": False,
        "production_publication_authorized": False,
        "source_authentication": "NOT VERIFIED",
        "current_contract_authority": "zarc-labs/ZARC",
        "candidate": {"id": contract["id"], "sha256": contract["sha256"],
                      "scope": "EXPERIMENTAL_REVIEW_ONLY"},
        "summary": {
            "review_rows": len(matrix),
            "by_category": dict(Counter(row["category"] for row in matrix)),
            "by_surface_disposition": dict(Counter(row["surface_disposition"] for row in matrix)),
            "by_census_status": dict(Counter(row["census_status"] for row in matrix)),
            "rights_cleared": 0, "normative_admitted": 0,
        },
        "recorded_decisions": decisions,
        "blockers": blockers,
        "limitations": [
            "The historical inventory and census are pinned review inputs, not a new scan of downstream main.",
            "Surface classifications and byte identity do not establish caller coverage or normative eligibility.",
            "This command does not query live branch settings or verify independent legal and engineering decisions.",
            "A successful report build is not a successful production qualification.",
        ],
        "admission_matrix": matrix,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="exact OAIF source commit")
    parser.add_argument("--require-production", action="store_true",
                        help="Return exit 2 when production is blocked")
    args = parser.parse_args()
    try:
        report = build_report(ROOT, args.commit)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Readiness report refused: {error}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 2 if args.require_production and report["status"] != "READY" else 0


if __name__ == "__main__":
    raise SystemExit(main())
