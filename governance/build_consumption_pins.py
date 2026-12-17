# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build a review-only consumption pin manifest for prospective OAIF release use.

Records immutable digest identities of the published synthetic review candidate
at one exact OAIF revision, plus the current consumer reference state observed
in sibling ZARC/ZARC-Studio checkouts (read-only). This is preparation for
issue #60 only: it changes no authority, authorizes no release, performs no
dual-product verification and infers no cutover. Consumer migration steps stay
in docs/draft-consumer-adoption.md.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from governance.build_review_bundle import committed_bytes, git

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "governance/consumption-pin-manifest.json"
SCHEMA = "oaif.consumption-pin-manifest/1"
CANDIDATE = "candidates/0.1.0-candidate.1"
CANDIDATE_FILES = ("LICENSE", "README.md", "delivery.json", "manifest.json")
CONSUMER_PIN = "docs/oaif-review-pin.json"
LIMITATIONS = [
    "No release authorization, normative admission or publication is inferred by this manifest.",
    "Dual-product verification against the same artifact (clean/offline regression, "
    "compatibility, rollback and actual execution evidence) is NOT RUN.",
    "Retirement of duplicate authoring authority requires an explicitly authorized immutable "
    "OAIF release and verified consumer cutover; it is NOT RUN.",
    "Consumer observations are read-only sibling-checkout evidence at the recorded commits; "
    "they are not consumer acceptance.",
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_identity(repository, revision, path):
    raw = committed_bytes(repository, revision, path)
    blob = git(repository, "rev-parse", f"{revision}:{path}").strip().decode("ascii")
    return {"path": path, "sha256": sha(raw), "bytes": len(raw), "git_blob": blob}


def observe_consumer(name, path, ref):
    """Read-only observation of one sibling checkout's current OAIF references."""
    repository = Path(path)
    commit = git(repository, "rev-parse", "--verify", ref + "^{commit}").strip().decode("ascii")
    observation = {"repository": name, "ref": ref, "commit": commit}
    try:
        pin = json.loads(committed_bytes(repository, commit, CONSUMER_PIN))
        observation["review_pin"] = {
            "path": CONSUMER_PIN,
            "candidate_commit": pin["candidate_commit"],
            "candidate_version": pin["candidate_version"],
            "status": pin["status"],
            "normative_admission": pin["normative_admission"],
            "qualification_workflow_run": pin.get("qualification", {}).get("workflow_run"),
        }
    except (OSError, ValueError, KeyError, TypeError):
        observation["review_pin"] = "NOT_FOUND_AT_RECORDED_COMMIT"
    if name == "zarc-labs/ZARC-Studio":
        evidence = sorted(p for p in git(repository, "ls-tree", "-r", "--name-only", commit)
                          .decode("utf-8").splitlines()
                          if p.startswith("evidence/xrepo-sdk-bindings-"))
        observation["xrepo_binding_evidence"] = evidence
        if evidence:
            try:
                record = json.loads(committed_bytes(repository, commit, evidence[-1]))
                observation["xrepo_binding_state"] = {
                    "path": evidence[-1],
                    "scope": record.get("scope"),
                    "pinned_revision": record.get("pinned_revision"),
                    "resolved_revision": record.get("resolved_revision"),
                    "contract_approval": record.get("contract_approval"),
                    "acceptance": record.get("acceptance"),
                }
            except (OSError, ValueError, KeyError):
                observation["xrepo_binding_state"] = "UNREADABLE_AT_RECORDED_COMMIT"
    return observation


def build(revision, consumers):
    tree = git(ROOT, "rev-parse", revision + "^{tree}").strip().decode("ascii")
    manifest = {
        "schema": SCHEMA,
        "status": "REVIEW_ONLY",
        "normative_admission": False,
        "authority": "zarc-labs/ZARC",
        "oaif_revision": revision,
        "oaif_tree": tree,
        "candidate_version": "0.1.0-candidate.1",
        "candidate_files": [file_identity(str(ROOT), revision, f"{CANDIDATE}/{name}")
                            for name in CANDIDATE_FILES],
        "registry": file_identity(str(ROOT), revision, "registry/draft-interfaces.json"),
        "adoption_document": "docs/draft-consumer-adoption.md",
        "consumer_observations": consumers,
        "required_consumer_steps": [
            "Independently review semantics, representation and rights for each selected contract.",
            "Develop product-specific read-only adapters against the proposed handoff.",
            "Exercise matching, incompatible and rollback cases using the same pinned bytes.",
            "Retain product authority until an explicitly authorized immutable OAIF release "
            "and verified consumer cutover.",
            "Record exact three-repository revisions and actual execution evidence.",
        ],
        "limitations": LIMITATIONS,
    }
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default=None,
                        help="exact OAIF commit (default: origin/main)")
    parser.add_argument("--zarc", default=None, type=Path)
    parser.add_argument("--studio", default=None, type=Path)
    parser.add_argument("--ref", default="origin/main")
    parser.add_argument("--output", default=None,
                        help=f"default: print canonical JSON; use '{OUTPUT}' to refresh the artifact")
    args = parser.parse_args()
    revision = args.revision or git(ROOT, "rev-parse", "--verify", args.ref + "^{commit}").strip().decode("ascii")
    consumers = {}
    for name, path in (("zarc-labs/ZARC", args.zarc), ("zarc-labs/ZARC-Studio", args.studio)):
        if path is None:
            consumers[name] = "NOT_VERIFIED_SIBLING_ABSENT"
        else:
            try:
                consumers[name] = observe_consumer(name, path, args.ref)
            except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
                consumers[name] = {"repository": name, "observation": "FAILED", "detail": str(error)}
    try:
        manifest = build(revision, consumers)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Consumption pin manifest refused: {error}\n")
    raw = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if args.output:
        Path(args.output).write_bytes(raw)
        print(f"Recorded review-only consumption pin manifest at OAIF {revision[:12]}; "
              "no release authorization inferred.")
    else:
        sys.stdout.write(raw.decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())