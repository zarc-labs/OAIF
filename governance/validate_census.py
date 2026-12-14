"""Validate and independently check the OAIF source census against Git snapshots."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from governance.build_review_bundle import PREFIX, FILES, validate_candidate, git_blob
from governance.validate_inventory import HEX40, validate_inventory, valid_digest, valid_path


def same_counts(actual, expected):
    if isinstance(expected, dict):
        return (isinstance(actual, dict) and actual.keys() == expected.keys()
                and all(same_counts(actual[k], value) for k, value in expected.items()))
    return type(actual) is int and actual == expected


def validate_census(data, inventory):
    errors = []
    if not isinstance(data, dict):
        return ["census must be an object"]
    if validate_inventory(inventory):
        return ["invalid historical inventory"]
    expected_baseline = {"path": "governance/interface-inventory.json",
                         "source_revisions": inventory["source_revisions"],
                         "entry_count": len(inventory["entries"])}
    baseline_metadata = data.get("baseline_inventory")
    if (baseline_metadata != expected_baseline or not isinstance(baseline_metadata, dict)
            or type(baseline_metadata.get("entry_count")) is not int):
        errors.append("baseline metadata does not match historical inventory")
    if data.get("format") != "oaif.current-source-census.review-input/1":
        errors.append("unexpected census format")
    if data.get("status") != "NON_NORMATIVE_REVIEW_INPUT":
        errors.append("census must remain non-normative")
    sources = data.get("sources")
    if not isinstance(sources, dict) or set(sources) != {"zarc-labs/ZARC", "zarc-labs/ZARC-Studio"}:
        errors.append("census must identify exactly both source repositories")
        sources = {}
    for repository, source in sources.items():
        if not isinstance(source, dict) or not valid_digest(source.get("commit"), HEX40) or not valid_digest(source.get("tree"), HEX40):
            errors.append(f"{repository}: source commit and tree must be full Git IDs")
        elif source.get("recursive_tree_complete") is not True:
            errors.append(f"{repository}: source tree must be explicitly complete")
        elif type(source.get("blob_count")) is not int or source["blob_count"] < 0:
            errors.append(f"{repository}: blob count must be a non-negative integer")
    rows = data.get("entries")
    if not isinstance(rows, list) or not rows:
        return errors + ["entries must be a non-empty list"]
    baseline = {(r.get("repository"), r.get("path")): r for r in inventory.get("entries", []) if isinstance(r, dict)}
    seen = set()
    actual_by_repo = {r: {"total": 0, "unchanged": 0, "changed": 0, "absent": 0} for r in sources}
    for i, row in enumerate(rows):
        prefix = f"entry {i}"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        repository, path = row.get("repository"), row.get("path")
        if not isinstance(repository, str) or not valid_path(path):
            errors.append(f"{prefix}: invalid repository or path identity")
            continue
        key = (repository, path)
        if key in seen:
            errors.append(f"{prefix}: duplicate repository path")
        seen.add(key)
        prior = baseline.get(key)
        if prior is None:
            errors.append(f"{prefix}: path is not in the historical inventory")
            continue
        source = sources.get(row.get("repository"))
        if not isinstance(source, dict):
            errors.append(f"{prefix}: unknown source repository")
            continue
        if row.get("category") != prior.get("category") or row.get("historical_revision") != prior.get("revision") or row.get("historical_git_blob") != prior.get("git_blob"):
            errors.append(f"{prefix}: historical identity differs from baseline inventory")
        if row.get("current_revision") != source.get("commit"):
            errors.append(f"{prefix}: current revision differs from source metadata")
        if "current_git_blob" not in row:
            errors.append(f"{prefix}: current Git blob identity must be explicit")
        current_blob = row.get("current_git_blob")
        status = row.get("status")
        if current_blob is None:
            expected = "ABSENT"
        elif not valid_digest(current_blob, HEX40):
            errors.append(f"{prefix}: invalid current Git blob identity")
            expected = None
        else:
            expected = "UNCHANGED" if current_blob == prior.get("git_blob") else "CHANGED"
        if status != expected:
            errors.append(f"{prefix}: status contradicts recorded blob identities")
        if status not in ("UNCHANGED", "CHANGED", "ABSENT"):
            errors.append(f"{prefix}: unknown status")
        if row.get("rights_clearance") != "NOT_RECORDED":
            errors.append(f"{prefix}: rights status must not be inferred")
        if row.get("normative_admission") is not False:
            errors.append(f"{prefix}: census must not admit normative material")
        if row.get("repository") in actual_by_repo and status in ("UNCHANGED", "CHANGED", "ABSENT"):
            actual_by_repo[row["repository"]]["total"] += 1
            actual_by_repo[row["repository"]][status.lower()] += 1
    if seen != set(baseline):
        errors.append("census path set does not exactly match the historical inventory")
    summary = data.get("summary")
    if not isinstance(summary, dict) or not same_counts(summary.get("total"), len(rows)):
        errors.append("summary total does not match entries")
    elif not same_counts(summary.get("by_repository"), actual_by_repo) or not same_counts(summary.get("overall"), {
        "total": len(rows),
        "unchanged": sum(v["unchanged"] for v in actual_by_repo.values()),
        "changed": sum(v["changed"] for v in actual_by_repo.values()),
        "absent": sum(v["absent"] for v in actual_by_repo.values()),
    }):
        errors.append("summary counts do not match entries")
    return errors


def git(repository, *arguments):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repository), *arguments],
        check=True, capture_output=True,
    ).stdout


def read_tree(repository, commit):
    tree = git(repository, "rev-parse", "--verify", f"{commit}^{{tree}}").strip().decode("ascii")
    entries = {}
    for entry in git(repository, "ls-tree", "-r", "-z", tree).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            _, object_type, digest = metadata.split()
            if object_type == b"blob":
                entries[path.decode("utf-8", errors="surrogateescape")] = digest.decode("ascii")
    return tree, entries


def verify_git_sources(census, inventory, repositories):
    errors = validate_census(census, inventory)
    if errors:
        return errors

    historical = {}
    current = {}
    for name, metadata in census["sources"].items():
        repository = repositories[name]
        revision = inventory["source_revisions"][name.rsplit("/", 1)[-1]]
        try:
            _, historical[name] = read_tree(repository, revision)
            tree, current[name] = read_tree(repository, metadata["commit"])
        except subprocess.CalledProcessError as error:
            detail = error.stderr.decode("utf-8", errors="replace").strip()
            errors.append(f"{name}: unable to resolve pinned Git trees: {detail}")
            continue
        if tree != metadata["tree"]:
            errors.append(f"{name}: census tree differs from the pinned commit tree")
        if len(current[name]) != metadata["blob_count"]:
            errors.append(f"{name}: census blob count differs from the pinned Git tree")

    for row in inventory["entries"]:
        name, path = row["repository"], row["path"]
        if name in historical:
            if historical[name].get(path) != row["git_blob"]:
                errors.append(f"{name}:{path}: historical blob differs from the pinned Git tree")
            elif row["category"] == "PUBLIC_CONTRACT_CANDIDATE":
                try:
                    content = git(repositories[name], "cat-file", "blob", row["git_blob"])
                except subprocess.CalledProcessError:
                    errors.append(f"{name}:{path}: unable to read the pinned contract blob")
                else:
                    if sha256(content).hexdigest() != row["declared_sha256"]:
                        errors.append(f"{name}:{path}: SHA-256 differs from the pinned contract bytes")
        copy = row.get("studio_copy")
        studio = historical.get("zarc-labs/ZARC-Studio")
        if copy and studio is not None and studio.get(copy["path"]) != copy["git_blob"]:
            errors.append(f"zarc-labs/ZARC-Studio:{copy['path']}: historical consumer copy differs from the pinned Git tree")
    for row in census["entries"]:
        name, path = row["repository"], row["path"]
        if name in current and current[name].get(path) != row["current_git_blob"]:
            errors.append(f"{name}:{path}: census blob differs from the pinned Git tree")
    return errors


def committed_bytes(repository, revision, path):
    """Read a regular committed file, never an uncommitted worktree copy."""
    if not valid_digest(revision, HEX40):
        raise ValueError("exact commit ID required")
    if git(repository, "cat-file", "-t", revision).strip() != b"commit":
        raise ValueError("revision must identify a commit")
    entry = git(repository, "ls-tree", revision, "--", path).rstrip(b"\n")
    metadata, separator, name = entry.partition(b"\t")
    fields = metadata.split()
    if (not separator or name != path.encode("utf-8") or len(fields) != 3
            or fields[:2] != [b"100644", b"blob"]):
        raise ValueError(f"expected regular committed file: {path}")
    raw = git(repository, "cat-file", "blob", fields[2].decode("ascii"))
    if git_blob(raw).encode("ascii") != fields[2]:
        raise ValueError(f"blob identity mismatch: {path}")
    return raw


def verify_candidate_parity(oaif, oaif_commit, zarc, zarc_commit,
                            studio, studio_commit):
    """Compare exact review candidate bytes and existing consumer pin.

    This is pre-cutover evidence only, not runtime conformance, migration,
    rights clearance, or production qualification.
    """
    files = {name: committed_bytes(oaif, oaif_commit, f"{PREFIX}/{name}")
             for name in FILES}
    validate_candidate(files)
    contract = json.loads(files["manifest.json"])["contracts"][0]
    source_path = "interfaces/schemas/engineering-exchange/delivery.json"
    consumer_path = "contracts/zarc-interfaces/engineering-exchange/delivery.json"
    expected = files["delivery.json"]
    source_raw = committed_bytes(zarc, zarc_commit, source_path)
    studio_raw = committed_bytes(studio, studio_commit, consumer_path)
    if source_raw != expected or studio_raw != expected:
        raise ValueError("candidate contract bytes differ across repositories")
    integrity = json.loads(committed_bytes(studio, studio_commit,
                                          "contracts/integrity.json"))
    if (not isinstance(integrity, dict)
            or integrity.get("schema") != "zarc.studio-contract-integrity/1.0.0"
            or integrity.get("source_repository") != "zarc-labs/ZARC"
            or not isinstance(integrity.get("files"), dict)):
        raise ValueError("unsupported Studio integrity manifest")
    pin = integrity["files"].get(source_path)
    if (not isinstance(pin, dict) or pin.get("vendored_path") != consumer_path
            or type(pin.get("bytes")) is not int or pin["bytes"] != len(expected)
            or pin.get("git_blob") != git_blob(expected)
            or pin.get("sha256") != sha256(expected).hexdigest()):
        raise ValueError("Studio contract integrity pin mismatch")
    pinned_commit = integrity.get("source_commit")
    if committed_bytes(zarc, pinned_commit, source_path) != expected:
        raise ValueError("Studio pinned source revision differs from candidate")
    return {
        "schema": "oaif.candidate-parity/1",
        "status": "REVIEW_BYTE_PARITY_PASS",
        "contract_id": contract["id"],
        "sha256": sha256(expected).hexdigest(),
        "git_blob": git_blob(expected),
        "bytes": len(expected),
        "revisions": {"zarc-labs/OAIF": oaif_commit,
                      "zarc-labs/ZARC": zarc_commit,
                      "zarc-labs/ZARC-Studio": studio_commit},
        "studio_source_pin": pinned_commit,
        "current_authority": "zarc-labs/ZARC",
        "normative_admission": False,
        "consumer_migration": "NOT RUN",
        "runtime_conformance": "NOT RUN",
        "production_qualification": "NOT RUN",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zarc", required=True, type=Path, help="Local ZARC Git checkout")
    parser.add_argument("--studio", required=True, type=Path, help="Local ZARC-Studio Git checkout")
    parser.add_argument("--candidate-parity", action="store_true",
                        help="Check review candidate parity at three exact commits")
    parser.add_argument("--oaif-commit", help="Exact OAIF commit")
    parser.add_argument("--zarc-commit", help="Exact ZARC commit")
    parser.add_argument("--studio-commit", help="Exact Studio commit")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    revisions = (args.oaif_commit, args.zarc_commit, args.studio_commit)
    if args.candidate_parity:
        if not all(valid_digest(revision, HEX40) for revision in revisions):
            parser.error("candidate parity requires three exact commit IDs")
        try:
            report = verify_candidate_parity(root.parent, revisions[0],
                                             args.zarc, revisions[1],
                                             args.studio, revisions[2])
        except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
            parser.exit(1, f"Candidate parity refused: {error}\n")
        print(json.dumps(report, indent=2, sort_keys=True))
        return
    if any(revision is not None for revision in revisions):
        parser.error("commit arguments require --candidate-parity")
    census = json.loads((root / "current-source-census.json").read_text(encoding="utf-8"))
    inventory = json.loads((root / "interface-inventory.json").read_text(encoding="utf-8"))
    try:
        errors = verify_git_sources(census, inventory, {
            "zarc-labs/ZARC": args.zarc,
            "zarc-labs/ZARC-Studio": args.studio,
        })
    except OSError as error:
        parser.exit(1, f"Unable to run Git: {error}\n")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"Verified the pinned Git trees and {len(census['entries'])} census entries.")


if __name__ == "__main__":
    main()
