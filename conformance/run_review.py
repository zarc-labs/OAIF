"""Standalone review runner; report exact fixture identities and actual results."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "registry/draft-interfaces.json"


def read_file(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError("invalid review path")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("invalid or absent review path")
    return path.read_bytes()


def inventory(root):
    raw = read_file(root, REGISTRY)
    registry = json.loads(raw)
    if (registry["status"] != "REVIEW_ONLY" or registry["normative_admission"] is not False
            or registry["schema"] != "oaif.draft-interface-registry/1"):
        raise ValueError("not a supported review registry")
    seen = set()
    hashes = {REGISTRY: hashlib.sha256(raw).hexdigest()}
    for entry in registry["entries"]:
        if entry["id"] in seen or entry["status"] != "DRAFT" or entry["rights_clearance"] != "NOT_RECORDED":
            raise ValueError("invalid draft entry")
        seen.add(entry["id"])
        for field in ("specification", "vectors", "schema"):
            if field in entry:
                path = entry[field]
                hashes[path] = hashlib.sha256(read_file(root, path)).hexdigest()
        fixture = json.loads(read_file(root, entry["vectors"]))
        if fixture["status"] != "REVIEW_ONLY":
            raise ValueError("unexpected fixture status")
        if "vector_section" in entry:
            if not isinstance(fixture.get(entry["vector_section"]), list) or not fixture[entry["vector_section"]]:
                raise ValueError("missing fixture section")
        elif (fixture.get("contract") != entry["id"] or fixture.get("revision") != entry["revision"]
              or not isinstance(fixture.get("vectors"), list) or not fixture["vectors"]):
            raise ValueError("fixture identity mismatch")
    if not seen:
        raise ValueError("empty registry")
    return dict(sorted(hashes.items())), sorted(seen)


def run_command(name, command):
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=90)
        return {"name": name, "status": "PASS" if result.returncode == 0 else "FAIL",
                "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"name": name, "status": "NOT_COMPLETED", "detail": str(error)}


def run_review():
    hashes, contracts = inventory(ROOT)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT))
    commands = [
        ("python-profile-tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*profile*.py", "-v"]),
        ("javascript-observation", ["node", "conformance/check-observations.mjs"]),
        ("javascript-binary32", ["node", "conformance/check-binary32.mjs"]),
        ("javascript-envelope-json", ["node", "conformance/check-envelope-json.mjs"]),
        ("native-numeric", [sys.executable, "-m", "conformance.check_numeric_native"]),
    ]
    results = [run_command(name, cmd) for name, cmd in commands]
    return {"schema": "oaif.draft-conformance-report/1", "source_commit": revision,
            "tracked_worktree_dirty": dirty, "scope": "REVIEW_ONLY",
            "normative_admission": False, "independent_qualification": "NOT RUN",
            "contracts": contracts, "fixture_and_specification_sha256": hashes,
            "results": results, "status": "PASS" if not dirty and all(r["status"] == "PASS" for r in results) else "FAIL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_review()
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(raw, encoding="utf-8")
    else:
        print(raw, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
