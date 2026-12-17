# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Validate a draft, non-normative OAIF publication checklist.

The checklist mechanically verifies that a candidate publication directory
contains a verified release manifest, a verified review SBOM, and verified
unsigned provenance for an exact committed revision, and that the controlled
licensing policy records are referenced read-only by digest.

Everything owner-gated (independent human review, rights clearance, license
grants, release authorization, adoption decisions) is always reported as
NOT_RECORDED. This module never performs, infers, or claims those acts; a
completed checklist means "draft artifacts are internally consistent", never
"publication is authorized". Formal publication remains an owner-gated act.
"""
import argparse
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import ROOT, committed_bytes, git, require, sha256
from governance.release_manifest import require_exact_commit, verify_manifest
from governance.sbom_generator import verify_sbom
from governance.provenance_recorder import verify_provenance

SCHEMA = "oaif.d09-publication-checklist/1"
POLICY_RECORDS = (
    "governance/licensing-policy-amendment.json",
    "governance/project-policy-decision.json",
)
OWNER_GATED_ITEMS = (
    "independent_human_review",
    "rights_clearance",
    "license_grant",
    "release_authorization",
    "adoption_decision",
)


def validate_checklist(repo, revision, directory):
    """Validate a draft publication checklist directory for an exact commit."""
    require_exact_commit(repo, revision)
    directory = Path(directory)
    require(directory.is_dir(), f"checklist directory not found: {directory}")
    checklist_path = directory / "publication-checklist.json"
    require(checklist_path.is_file(), "publication-checklist.json missing")
    checklist = json.loads(checklist_path.read_text(encoding="utf-8"))
    require(isinstance(checklist, dict), "publication checklist must be an object")
    require(checklist.get("schema") == SCHEMA, "unknown publication checklist schema")
    require(checklist.get("source_commit") == revision,
            "checklist source commit does not match the requested revision")
    require(checklist.get("normative_admission") is False,
            "checklist must remain non-normative")
    items = {}

    manifest_name = checklist.get("release_manifest")
    if isinstance(manifest_name, str) and (directory / manifest_name).is_file():
        try:
            report = verify_manifest(repo, revision,
                                     (directory / manifest_name).read_bytes())
            items["release_manifest_verified"] = {
                "status": "PASS", "file": manifest_name,
                "file_count": report["file_count"],
                "content_digest": report["content_digest"]}
        except (OSError, ValueError, KeyError) as error:
            items["release_manifest_verified"] = {"status": "FAIL",
                                                  "file": manifest_name,
                                                  "error": str(error)}
    else:
        items["release_manifest_verified"] = {"status": "FAIL",
                                              "file": manifest_name,
                                              "error": "manifest missing"}

    sbom_name = checklist.get("sbom")
    if isinstance(sbom_name, str) and (directory / sbom_name).is_file():
        try:
            report = verify_sbom(repo, revision, (directory / sbom_name).read_bytes())
            items["sbom_verified"] = {"status": "PASS", "file": sbom_name,
                                      "file_count": report["file_count"]}
        except (OSError, ValueError, KeyError) as error:
            items["sbom_verified"] = {"status": "FAIL", "file": sbom_name,
                                      "error": str(error)}
    else:
        items["sbom_verified"] = {"status": "FAIL", "file": sbom_name,
                                  "error": "SBOM missing"}

    provenance_name = checklist.get("provenance")
    subject_name = checklist.get("subject_file")
    if (isinstance(provenance_name, str) and (directory / provenance_name).is_file()
            and isinstance(subject_name, str)
            and subject_name == manifest_name
            and (directory / subject_name).is_file()):
        try:
            report = verify_provenance(
                repo, revision, directory / subject_name,
                (directory / provenance_name).read_bytes())
            items["provenance_verified"] = {"status": "PASS",
                                            "file": provenance_name,
                                            "subject_sha256": report["subject_sha256"]}
        except (OSError, ValueError, KeyError) as error:
            items["provenance_verified"] = {"status": "FAIL",
                                            "file": provenance_name,
                                            "error": str(error)}
    else:
        items["provenance_verified"] = {"status": "FAIL",
                                        "file": provenance_name,
                                        "error": "provenance or release-manifest subject missing or mismatched"}

    policy_pins = {}
    policy_ok = True
    for path in POLICY_RECORDS:
        try:
            policy_pins[path] = {"sha256": sha256(committed_bytes(repo, revision, path))}
        except (OSError, ValueError, subprocess.CalledProcessError):
            policy_ok = False
            policy_pins[path] = None
    items["licensing_policy_reference_pins"] = {
        "status": "PASS" if policy_ok else "FAIL",
        "records": policy_pins,
        "rights_clearance": "NOT_RECORDED",
        "comment": "Controlled policy records are referenced read-only by digest; "
                   "no rights clearance or license grant is asserted."}

    for name in OWNER_GATED_ITEMS:
        items[name] = {
            "status": "NOT_RECORDED",
            "comment": "Owner-gated act; only authorized people may perform and "
                       "record it. This validator never performs or claims it."}

    mechanical = ("release_manifest_verified", "sbom_verified",
                  "provenance_verified", "licensing_policy_reference_pins")
    complete = all(items[name]["status"] == "PASS" for name in mechanical)
    return {
        "schema": SCHEMA,
        "status": "DRAFT_CHECKLIST_COMPLETE" if complete else "INCOMPLETE",
        "source_commit": revision,
        "source_tree": git(repo, "rev-parse", f"{revision}^{{tree}}").strip().decode("ascii"),
        "normative_admission": False,
        "publication_authorized": False,
        "production_publication_authorized": False,
        "rights_clearance": "NOT_RECORDED",
        "items": items,
        "limitations": [
            "A complete draft checklist is not publication authorization.",
            "Owner-gated items are always NOT_RECORDED here.",
            "No marketplace, adoption or third-party claim is made.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--require-publication", action="store_true",
                        help="Exit 2: publication is never authorized by this tool")
    args = parser.parse_args()
    try:
        report = validate_checklist(ROOT, args.commit, args.directory)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Publication checklist refused: {error}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.require_publication:
        return 2
    return 0 if report["status"] == "DRAFT_CHECKLIST_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())