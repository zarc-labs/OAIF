"""Build and verify a review-only consumer compatibility matrix.

The matrix records which consumer (the ZARC reference runtime and ZARC-Studio)
is observed against which OAIF contract version identities, the compatibility
rules that govern any future claim, and the migration and rollback state per
consumer. Nothing here approves compatibility: a compatibility claim requires a
separately reviewed admission transition plus consumer-side conformance evidence
from the consumer repository, which OAIF-local checks cannot produce.

Sibling checkouts are read-only and resolved exactly as in
``governance/release_sync_manifest.py`` (``ZARC_ROOT`` / ``STUDIO_ROOT``,
defaults ``../../ZARC`` and ``../../ZARC-Studio``). An absent sibling is
reported as ``SKIPPED`` with an explicit reason.

Output is canonical JSON (LF, two-space indent, sorted keys), so a build and a
later verification of the same inputs are byte-identical.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from governance.build_review_bundle import git_blob, require, sha256
from governance.release_sync_manifest import (
    OAIF, ROOT, STUDIO, ZARC, canonical_bytes, observe_repository, preload_contract_paths,
    read_committed, repository_root, sibling_source, valid_digest,
)
from governance.validate_inventory import HEX40

SCHEMA = "oaif.consumer-compatibility-matrix/1"
TOOL = "governance/compatibility_matrix.py"
TOOL_VERSION = "e08-compatibility-matrix/1"
STATUS = "REVIEW_ONLY_NO_APPROVED_COMPATIBILITY"

ZARC_RUNTIME = "zarc-runtime"
ZARC_STUDIO = "zarc-studio"

CONSUMERS = {
    ZARC_RUNTIME: {
        "repository": "zarc-labs/ZARC",
        "sibling_repository": ZARC,
        "role": "reference runtime and current contract authority",
        "recorded_consumer_prs": [
            "#1347-#1356 (B-track increments)", "#1343/#1344 (B-track fixes)",
        ],
        "migration_note": ("B-track consumer increments are open and unmerged; the runtime "
                           "still carries its own contract authority."),
    },
    ZARC_STUDIO: {
        "repository": "zarc-labs/ZARC-Studio",
        "sibling_repository": STUDIO,
        "role": "engineering platform (Studio) consumer",
        "recorded_consumer_prs": ["#632-#646 (C-track increments)"],
        "migration_note": ("C-track consumer increments are open and unmerged; Studio consumer "
                           "copies are review pins, not an approved cutover."),
    },
}
CONSUMER_ORDER = (ZARC_RUNTIME, ZARC_STUDIO)

# Evidence records that pin consumer-side history. They are read as review
# inputs; their recorded revisions are historical pins, not current authority.
EVIDENCE_RECORDS = (
    "governance/consumer-adoption-review.json",
    "governance/consumer-review-increment.json",
)

ALLOWED_COMPATIBILITY_STATES = {"NOT_ESTABLISHED", "REVIEW_CANDIDATE_ONLY"}

COMPATIBILITY_RULES = (
    "A consumer may only be listed as compatible with an OAIF contract identity that is "
    "registered in registry/draft-interfaces.json at the pinned OAIF revision and covered by "
    "an approved semantic-and-compatibility review.",
    "A contract in DRAFT status never yields approved compatibility; it yields a review "
    "candidate identity only.",
    "The current contract authority remains zarc-labs/ZARC; OAIF draft material does not "
    "supersede an existing consumer contract or an existing consumer copy.",
    "A synchronized release names exactly one immutable identity per consumer artifact; a "
    "published identity is never reused, overwritten or re-pointed.",
    "Compatibility requires consumer-side conformance evidence produced in the consumer "
    "repository; OAIF-local manifest checks cannot establish it.",
    "Rights, namespace and trademark clearance per artifact precedes any compatibility claim.",
    "Any compatibility statement accompanying a release must state that physical "
    "qualification is outstanding.",
    "Rollback: a consumer that cannot support a new identity stays pinned to its previous "
    "reviewed identity; downgrades are explicit and reviewed, never automatic.",
)

RELEASE_APPROVAL = {
    "state": "NOT_AUTHORIZED",
    "authority": "owner act",
    "performed_by_track": False,
    "physical_qualification": "OUTSTANDING",
    "required_statement": "Any release approval must state that physical qualification is outstanding.",
    "normative_admission": False,
}

PREREQUISITES = (
    "Merged D-contract approvals recorded in a reviewed admission transition",
    "Merged B consumer increments in zarc-labs/ZARC (PRs #1347-#1356, fixes #1343/#1344)",
    "Merged C consumer increments in zarc-labs/ZARC-Studio (PRs #632-#646)",
    "Approved semantic-and-compatibility review per contract identity",
    "Consumer-side conformance evidence from each consumer repository",
    "Owner release-authorization decision stating physical qualification outstanding",
)

KNOWN_LIMITATIONS = (
    "This matrix reports review candidates only; no compatibility is approved, certified or "
    "accepted by a track.",
    "Consumer acceptance remains NOT_RECORDED until a consumer owner records it.",
    "Recorded consumer PR references are static evidence, not a live query of GitHub.",
    "Historical consumer pins are reproduced as recorded; they are not re-derived authority.",
    "Sibling repositories are read-only; an absent sibling is SKIPPED with a reason and its "
    "compatibility state is never inferred.",
    "Physical qualification is OUTSTANDING and cannot be inferred from any check here.",
    "The current contract authority remains zarc-labs/ZARC.",
)

ROLLBACK_NOTES = (
    "No rollback path is defined for a release that has not been authorized; the recorded "
    "state is NOT_DEFINED_PENDING_RELEASE.",
    "A consumer that cannot adopt a new contract identity remains pinned to its previous "
    "reviewed identity and that pin is recorded in the consumer repository.",
    "Rollback of a published immutable identity is impossible by definition; a corrected "
    "artifact receives a new identity and a new version.",
)


def _git(repository, *arguments):
    """Run a read-only Git query with stderr captured so refusals stay quiet."""
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repository), *arguments],
        check=False, capture_output=True)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, list(arguments))
    return result.stdout


def _read_committed(root, commit, path):
    """Read one committed file, returning (raw, error) instead of raising."""
    try:
        return read_committed(root, commit, path)
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError) as error:
        return None, str(error)


def _pin_present(root, object_id):
    """Check whether a recorded commit or blob object exists in a sibling repository."""
    if not isinstance(object_id, str) or not object_id:
        return "NOT_RECORDED"
    try:
        kind = _git(root, "cat-file", "-t", object_id).strip().decode("ascii", errors="replace")
    except subprocess.CalledProcessError:
        return "ABSENT_IN_SIBLING"
    except OSError:
        return "NOT_CHECKED"
    return f"PRESENT_AS_{kind.upper()}"


def contract_candidates(commit):
    """Registered draft contract identities offered as review candidates to consumers."""
    raw, error = _read_committed(ROOT, commit, "registry/draft-interfaces.json")
    require(raw is not None, f"registry/draft-interfaces.json unreadable: {error}")
    registry = json.loads(raw.decode("utf-8"))
    require(registry.get("schema") == "oaif.draft-interface-registry/1"
            and registry.get("normative_admission") is False,
            "unexpected draft interface registry state")
    preload_contract_paths(ROOT, commit, registry)
    rows = []
    for entry in registry["entries"]:
        identifier = entry["id"]
        artifacts = []
        for key in ("specification", "schema", "vectors", "idl"):
            path = entry.get(key)
            if not isinstance(path, str) or not path:
                continue
            content, problem = _read_committed(ROOT, commit, path)
            if content is None:
                artifacts.append({"role": key.upper(), "path": path, "state": "NOT_PRESENT",
                                  "reason": problem, "sha256": None, "git_blob": None})
                continue
            artifacts.append({"role": key.upper(), "path": path, "state": "OBSERVED",
                              "reason": None, "sha256": sha256(content),
                              "git_blob": git_blob(content)})
        rows.append({
            "contract": identifier,
            "status": entry.get("status"),
            "kind": entry.get("kind"),
            "rights_clearance": entry.get("rights_clearance", "NOT_RECORDED"),
            "normative_admission": False,
            "version_identity": f"{identifier}@{entry.get('revision')}",
            "artifacts": artifacts,
            "compatibility": "REVIEW_CANDIDATE_ONLY",
        })
    return sorted(rows, key=lambda row: row["contract"])


def consumer_evidence(consumer, oaif_observation):
    """Record what the OAIF evidence files pin about this consumer, and check pin presence."""
    sibling = CONSUMERS[consumer]["sibling_repository"]
    sibling_root = repository_root(sibling, oaif_observation)
    rows = []
    for record in EVIDENCE_RECORDS:
        raw, error = _read_committed(ROOT, oaif_observation["commit"], record)
        if raw is None:
            rows.append({"record": record, "state": "UNREADABLE", "reason": error, "pins": []})
            continue
        data = json.loads(raw.decode("utf-8"))
        pins = []
        revisions = data.get("source_revisions") or {}
        entry = revisions.get(CONSUMERS[consumer]["repository"])
        if isinstance(entry, dict):
            pins.append({"kind": "RECORDED_CONSUMER_REVISION", "value": entry.get("commit"),
                         "sibling_presence": _pin_present(sibling_root, entry.get("commit"))})
        for key in ("consumer_revision", "source_revision"):
            value = data.get(key)
            if isinstance(value, str) and value:
                # consumer_revision pins the consumer tree; source_revision pins the OAIF side.
                presence = (_pin_present(sibling_root, value) if key == "consumer_revision"
                            else "NOT_APPLICABLE_OAIF_SIDE")
                pins.append({"kind": key.upper(), "value": value, "sibling_presence": presence})
        rows.append({"record": record, "state": "OBSERVED", "reason": None, "pins": pins})
    return rows


def build_matrix(commit, environment=None):
    """Assemble the compatibility matrix from exact, observable inputs."""
    oaif = observe_repository(OAIF, commit, environment)
    consumers = []
    for name in CONSUMER_ORDER:
        meta = CONSUMERS[name]
        observation = observe_repository(meta["sibling_repository"], None, environment)
        consumers.append({
            "consumer": name,
            "repository": meta["repository"],
            "role": meta["role"],
            "observation": {
                "state": observation["state"],
                "commit": observation["commit"],
                "tree": observation["tree"],
                "reason": observation["reason"],
                "root_reference": observation["root_reference"],
                "root_source": sibling_source(meta["sibling_repository"], environment),
                "identity_basis": observation["identity_basis"],
            },
            "contract_candidates": contract_candidates(commit),
            "compatibility_state": "NOT_ESTABLISHED",
            "compatibility_basis": ("Registered OAIF draft contract identities are review "
                                    "candidates only; no approved semantic-and-compatibility "
                                    "review or consumer-side conformance evidence exists."),
            "migration_state": {
                "state": "PENDING_MERGED_CONSUMER_INCREMENT",
                "note": meta["migration_note"],
                "recorded_consumer_prs": list(meta["recorded_consumer_prs"]),
                "consumer_acceptance": "NOT_RECORDED",
                "cutover_authorized": False,
            },
            "rollback": {
                "state": "NOT_DEFINED_PENDING_RELEASE",
                "note": ("No authorized release exists, so no rollback path is defined; a "
                         "consumer that cannot adopt a new identity stays pinned to its "
                         "previous reviewed identity."),
            },
            "historical_evidence": consumer_evidence(name, oaif),
            "normative_admission": False,
            "release_approved": False,
        })
    return {
        "schema": SCHEMA,
        "tool": TOOL,
        "tool_version": TOOL_VERSION,
        "status": STATUS,
        "scope": "REVIEW_ONLY_COMPATIBILITY_RECORD",
        "normative_admission": False,
        "compatibility_approved": False,
        "consumer_acceptance": "NOT_RECORDED",
        "release_approval": dict(RELEASE_APPROVAL),
        "oaif_source": {
            "repository": oaif["repository"],
            "commit": oaif["commit"],
            "tree": oaif["tree"],
            "current_contract_authority": oaif["current_contract_authority"],
            "identity_basis": oaif["identity_basis"],
        },
        "consumers": consumers,
        "compatibility_rules": list(COMPATIBILITY_RULES),
        "rollback_notes": list(ROLLBACK_NOTES),
        "known_limitations": list(KNOWN_LIMITATIONS),
        "prerequisites": list(PREREQUISITES),
        "summary": {
            "consumers": len(consumers),
            "consumers_observed": sum(1 for row in consumers
                                      if row["observation"]["state"] == "OBSERVED"),
            "consumers_skipped": sum(1 for row in consumers
                                     if row["observation"]["state"] == "SKIPPED"),
            "contract_candidates": len(consumers[0]["contract_candidates"]) if consumers else 0,
            "compatibility_states": sorted({row["compatibility_state"] for row in consumers}),
            "approved_compatibilities": 0,
            "normative_admitted": 0,
        },
        "limitations_note": ("This summary counts matrix rows; it is not a compatibility, "
                             "qualification or acceptance result."),
    }


def structural_refusals(record):
    """Check the boundaries a track-built matrix must always state."""
    errors = []
    if record.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    for key in ("normative_admission", "compatibility_approved"):
        if record.get(key) is not False:
            errors.append(f"{key} must be false in a review-only matrix")
    approval = record.get("release_approval")
    if not isinstance(approval, dict):
        errors.append("release_approval must be an object")
    else:
        if approval.get("state") != "NOT_AUTHORIZED":
            errors.append("release_approval.state must be NOT_AUTHORIZED for a track-built matrix")
        if approval.get("physical_qualification") != "OUTSTANDING":
            errors.append("release approval must state physical qualification OUTSTANDING")
        if approval.get("performed_by_track") is not False:
            errors.append("release_approval.performed_by_track must be false")
    names = [row.get("consumer") for row in record.get("consumers", [])]
    if sorted(names) != sorted(CONSUMER_ORDER):
        errors.append("consumer set must be exactly the recorded OAIF consumers")
    for row in record.get("consumers", []):
        if row.get("compatibility_state") not in ALLOWED_COMPATIBILITY_STATES:
            errors.append(f"invalid compatibility state for {row.get('consumer')!r}: "
                          f"{row.get('compatibility_state')!r}; approved compatibility requires "
                          "a separately reviewed admission transition")
        if row.get("release_approved") is not False:
            errors.append(f"{row.get('consumer')}: release_approved must be false")
        if row.get("normative_admission") is not False:
            errors.append(f"{row.get('consumer')}: normative_admission must be false")
    return errors


def verify_matrix(raw, commit, environment=None):
    """Re-derive the matrix and compare canonical bytes; report drift precisely."""
    require(valid_digest(commit, HEX40), "an exact 40-hex OAIF commit is required")
    actual = json.loads(raw.decode("utf-8"))
    require(isinstance(actual, dict), "expected a JSON matrix object")
    require(actual.get("schema") == SCHEMA,
            f"unexpected matrix schema: {actual.get('schema')!r}")
    errors = structural_refusals(actual)
    expected = build_matrix(commit, environment)
    if canonical_bytes(actual) != canonical_bytes(expected):
        expected_fields, actual_fields = set(expected), set(actual)
        if expected_fields != actual_fields:
            errors.append("top-level field set differs from a freshly derived matrix")
        for key in sorted(expected_fields & actual_fields):
            if canonical_bytes(expected[key]) != canonical_bytes(actual.get(key)):
                errors.append(f"section differs: {key}")
    return {
        "schema": "oaif.consumer-compatibility-verification/1",
        "source_commit": commit,
        "matrix_sha256": sha256(raw),
        "expected_sha256": sha256(canonical_bytes(expected)),
        "integrity": "PASS" if not errors else "FAIL",
        "errors": errors,
        "status": expected["status"],
        "normative_admission": False,
        "compatibility_approved": False,
        "physical_qualification": "OUTSTANDING",
        "source_authentication": "NOT VERIFIED",
    }


def evaluate_pairing(matrix, consumer, contract):
    """Evaluate one consumer/contract pairing against the recorded rules."""
    require(consumer in CONSUMER_ORDER, f"unknown consumer: {consumer}")
    row = next((item for item in matrix["consumers"] if item["consumer"] == consumer), None)
    require(row is not None, f"consumer absent from the matrix: {consumer}")
    candidate = next((item for item in row["contract_candidates"]
                      if item["contract"] == contract), None)
    findings = []
    if candidate is None:
        findings.append(f"contract {contract} is not a registered OAIF draft identity at the "
                        "pinned revision")
    else:
        if candidate["status"] != "APPROVED":
            findings.append(f"contract {contract} is in status {candidate['status']!r}; a draft "
                            "status never yields approved compatibility")
        if candidate["rights_clearance"] != "CLEARED":
            findings.append(f"contract {contract} rights clearance is "
                            f"{candidate['rights_clearance']!r}")
    if row["observation"]["state"] != "OBSERVED":
        findings.append(f"consumer repository was not observed: {row['observation']['reason']}")
    if row["migration_state"]["state"] != "MIGRATED":
        findings.append(f"consumer migration state is "
                        f"{row['migration_state']['state']!r}")
    findings.append("no approved semantic-and-compatibility review exists for any OAIF draft "
                    "contract identity")
    findings.append("physical qualification is OUTSTANDING")
    return {
        "schema": "oaif.consumer-compatibility-evaluation/1",
        "consumer": consumer,
        "contract": contract,
        "compatible": False,
        "evaluation": "NOT_COMPATIBLE_REVIEW_ONLY",
        "findings": findings,
        "normative_admission": False,
        "physical_qualification": "OUTSTANDING",
        "source_authentication": "NOT VERIFIED",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    build = subparsers.add_parser("build", help="write a canonical compatibility matrix")
    build.add_argument("--commit", required=True, help="exact 40-hex OAIF commit")
    build.add_argument("--output", type=Path, help="write here instead of stdout")
    verify = subparsers.add_parser("verify", help="re-derive and compare a matrix")
    verify.add_argument("--commit", required=True, help="exact 40-hex OAIF commit")
    verify.add_argument("--manifest", type=Path, required=True)
    check = subparsers.add_parser("check", help="evaluate one consumer/contract pairing")
    check.add_argument("--commit", required=True, help="exact 40-hex OAIF commit")
    check.add_argument("--consumer", required=True, choices=sorted(CONSUMER_ORDER))
    check.add_argument("--contract", required=True)
    args = parser.parse_args(argv)
    if not valid_digest(args.commit, HEX40):
        parser.exit(1, "Compatibility matrix refused: an exact 40-hex commit is required\n")
    try:
        if args.command == "build":
            raw = canonical_bytes(build_matrix(args.commit))
            if args.output is not None:
                args.output.write_bytes(raw)
            else:
                sys.stdout.buffer.write(raw)
            return 0
        if args.command == "verify":
            result = verify_matrix(args.manifest.read_bytes(), args.commit)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["integrity"] == "PASS" else 1
        result = evaluate_pairing(build_matrix(args.commit), args.consumer, args.contract)
        print(json.dumps(result, indent=2, sort_keys=True))
        # 0 would assert an approved compatibility claim, which no track may make.
        return 3
    except (OSError, ValueError, TypeError, KeyError, StopIteration,
            subprocess.CalledProcessError) as error:
        parser.exit(1, f"Compatibility matrix refused: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
