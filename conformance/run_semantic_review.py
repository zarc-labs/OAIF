# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Execute existing supplemental semantic review suites at an exact Git revision."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from conformance.run_review import ROOT, run_command

SUITES = {
    "behavior": "test_behavior_review.py",
    "branching-service": "test_branching_service_review.py",
    "clock-comparison": "test_clock_comparison_review.py",
    "communication": "test_communication_review.py",
    "communication-python": "test_communication_python_review.py",
    "compatibility": "test_compatibility_review.py",
    "compatibility-python": "test_compatibility_python_review.py",
    "counter-sdk": "test_counter_sdk_review.py",
    "installed-sdk-inventory": "test_installed_sdk_inventory.py",
    "installed-sdk-execution": "test_installed_sdk_execution.py",
    "dependency": "test_dependency_model.py",
    "floating-point": "test_floating_point_model.py",
    "observation-projection": "test_observation_projection.py",
    "outcome-model": "test_common_outcome_model.py",
    "outcome-metamodel": "test_outcome_review.py",
    "outcome-python": "test_outcome_python_review.py",
    "physical-quantities": "test_physical_quantity_model.py",
    "portable-types": "test_portable_type_model.py",
    "quantity-metamodel": "test_quantity_review.py",
    "representation": "test_representation_review.py",
    "semantic-index": "test_semantic_index.py",
    "semantic-integration": "test_semantic_integration.py",
    "sequence-continuity": "test_sequence_continuity_review.py",
    "trace-reconciliation": "test_trace_reconciliation_review.py",
    "storage-ownership": "test_storage_ownership_review.py",
    "structured-types": "test_structured_type_model.py",
    "typed-observation": "test_typed_observation_review.py",
}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)


def assess_execution(result):
    """Require actual nonempty unittest execution in addition to exit status."""
    if result["status"] != "PASS":
        return result
    output = result["stdout"] + "\n" + result["stderr"]
    counts = re.findall(r"^Ran ([0-9]+) tests? in [0-9.]+s$", output, re.MULTILINE)
    if (result.get("exit_code") != 0 or len(counts) != 1 or int(counts[0]) < 1
            or not re.search(r"^OK$", output, re.MULTILINE)):
        return {**result, "status": "FAIL", "detail": "nonempty successful unittest evidence required"}
    return {**result, "tests_executed": int(counts[0])}


def tracked_tree(root, revision):
    entries = {}
    for item in git(root, "ls-tree", "-r", "-z", revision).split(b"\0"):
        if not item:
            continue
        metadata, raw_path = item.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if kind != "blob":
            raise ValueError(f"unsupported tracked object: {path}")
        entries[path] = {"mode": mode, "git_blob": blob}
    return entries


def campaign(root=ROOT):
    revision = git(root, "rev-parse", "HEAD").decode().strip()
    if git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("tracked checkout changes are not admitted")
    tree = git(root, "rev-parse", revision + "^{tree}").decode().strip()
    inventory = tracked_tree(root, revision)
    if not set("tests/" + path for path in SUITES.values()) <= set(inventory):
        raise ValueError("semantic suite inventory incomplete")
    results = []
    # Some existing suites reproduce historical source pins and require Git
    # history; reuse an isolated detached worktree rather than an archive.
    with tempfile.TemporaryDirectory(prefix="oaif-semantic-") as directory:
        checkout = Path(directory) / "checkout"
        git(root, "worktree", "add", "--detach", str(checkout), revision)
        try:
            if git(checkout, "rev-parse", "HEAD").decode().strip() != revision:
                raise ValueError("execution revision mismatch")
            if git(checkout, "status", "--porcelain", "--untracked-files=no"):
                raise ValueError("execution worktree is dirty")
            for name, filename in sorted(SUITES.items()):
                result = assess_execution(run_command(name, [sys.executable, "-B", "-m",
                    "unittest", "discover", "-s", "tests", "-p", filename, "-v"], checkout))
                results.append({**result, "test_path": "tests/" + filename,
                    "test_git_blob": inventory["tests/" + filename]["git_blob"]})
            clean = not bool(git(checkout, "status", "--porcelain", "--untracked-files=no"))
        finally:
            git(root, "worktree", "remove", "--force", str(checkout))
    return {"schema": "oaif.supplemental-semantic-review/1", "source_commit": revision,
        "source_tree": tree, "scope": "REVIEW_ONLY", "normative_admission": False,
        "independent_qualification": "NOT RUN", "execution_source": "EXACT_DETACHED_WORKTREE",
        "tracked_inventory": inventory, "execution_worktree_clean": clean,
        "results": results, "status": "PASS" if clean and
        all(row["status"] == "PASS" for row in results) else "FAIL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = campaign()
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8", newline="")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Semantic review campaign refused: {error}\n")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
