"""Registry-driven standalone review runner; exact committed source execution."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import zipfile

from governance.draft_registry import inventory as registry_inventory, REGISTRY

ROOT = Path(__file__).resolve().parents[1]
PYTHON = {
    "py-observation": "test_observation_profile.py",
    "py-numeric": "test_numeric_profile.py",
    "py-binary32": "test_binary32_profile.py",
    "py-stateful": "test_stateful_profiles.py",
    "py-envelope": "test_observation_envelope_profile.py",
    "py-generated-envelope": "test_generated_envelope_profile.py",
    "py-governed-service": "test_governed_service_profile.py",
    "py-negotiated-admission": "test_negotiated_admission_profile.py",
    "py-envelope-json": "test_envelope_json_profile.py",
    "py-measurement-diagnostic": "test_measurement_diagnostic_profiles.py",
    "py-numeric-semantics": "test_numeric_semantics_vectors.py",
    "py-observation-stream-epoch": "test_observation_stream_epoch_model.py",
    "py-observation-envelope-extension": "test_observation_stream_observation_extensions.py",
}
COMMANDS = {
    **{key: [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", name, "-v"]
       for key, name in PYTHON.items()},
    "js-observation": ["node", "conformance/check-observations.mjs"],
    "js-binary32": ["node", "conformance/check-binary32.mjs"],
    "js-envelope": ["node", "conformance/check-envelope-json.mjs"],
    "js-stateful": ["node", "conformance/check-stateful.mjs"],
    "native-numeric": [sys.executable, "-B", "-m", "conformance.check_numeric_native"],
}


def read_file(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError("invalid review path")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("invalid or absent review path")
    return path.read_bytes()


def inventory(root):
    files, coverage = registry_inventory(lambda name: read_file(root, name))
    return ({name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(files.items())},
            sorted(coverage))


def run_command(name, command, root=ROOT):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    try:
        result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, timeout=90)
        return {"name": name, "status": "PASS" if result.returncode == 0 else "FAIL",
                "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"name": name, "status": "NOT_COMPLETED", "detail": str(error)}


def verify_execution(result, expected_vectors):
    if result["status"] != "PASS":
        return result
    name = result["name"]
    output = result["stdout"] + "\n" + result["stderr"]
    if name in PYTHON:
        counts = re.findall(r"^Ran ([0-9]+) tests? in [0-9.]+s$", output, re.MULTILINE)
        valid = (type(result.get("exit_code")) is int and result["exit_code"] == 0
                 and len(counts) == 1 and int(counts[0]) > 0
                 and re.search(r"^OK$", output, re.MULTILINE) is not None
                 and re.search(r"^FAILED(?:\s|\(|$)", output, re.MULTILINE) is None)
        result["tests_executed"] = int(counts[0]) if len(counts) == 1 else 0
    else:
        expected = {
            "js-observation": ("JavaScript review vectors passed: ", "draft.oaif.observation/1"),
            "js-binary32": ("Binary32 JavaScript vectors passed: ", "draft.oaif.binary32-conversion/1"),
            "js-envelope": ("Envelope JSON canonical vectors passed: ", "draft.oaif.envelope-json/1"),
        }
        pairs = ([("C11 numeric review vectors passed: ", "draft.oaif.numeric-scaling/1"),
                  ("C11 binary32 review vectors passed: ", "draft.oaif.binary32-conversion/1")]
                 if name == "native-numeric" else [
                    ("JavaScript clock stateful vectors passed: ", "draft.oaif.clock-quality/1"),
                    ("JavaScript sequence stateful vectors passed: ", "draft.oaif.record-sequence/1"),
                    ("JavaScript service stateful vectors passed: ", "draft.oaif.service-lifecycle/1"),
                    ("JavaScript compatibility stateful vectors passed: ", "draft.oaif.compatibility/1"),
                 ] if name == "js-stateful" else [expected[name]])
        valid = True
        for prefix, contract in pairs:
            count = expected_vectors[contract]
            valid &= re.search(re.escape(prefix) + str(count) + r"(?![0-9])", output) is not None
    if not valid:
        result["status"] = "FAIL"
        result["detail"] = "expected execution evidence missing"
    return result


def run_review():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT))
    archive = subprocess.check_output(["git", "archive", "--format=zip", revision], cwd=ROOT)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            for member in zipped.infolist():
                name = member.filename
                if (not name or name.startswith("/") or "\\" in name
                        or ".." in Path(name).parts):
                    raise ValueError("unsafe review archive member")
            zipped.extractall(root)
        files, coverage = registry_inventory(lambda name: read_file(root, name))
        hashes = {name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(files.items())}
        selected = sorted({c for row in coverage.values() for c in row["checks"]})
        if set(selected) != set(COMMANDS):
            raise ValueError("unrecognized or omitted review check")
        expected = {key: len(row["vectors"]) for key, row in coverage.items()}
        results = [verify_execution(run_command(name, COMMANDS[name], root), expected) for name in selected]
        tools = [run_command(name, command, root) for name, command in (
            ("node", ["node","--version"]), ("cc", ["cc","--version"]), ("c++", ["c++","--version"]))]
    outcomes = {r["name"]: r["status"] for r in results}
    for row in coverage.values():
        row["status"] = "PASS" if all(outcomes[c] == "PASS" for c in row["checks"]) else "FAIL"
    return {"schema": "oaif.draft-conformance-report/2", "source_commit": revision,
            "tracked_worktree_dirty": dirty, "execution_source": "EXACT_COMMIT_ARCHIVE",
            "scope": "REVIEW_ONLY", "normative_admission": False,
            "independent_qualification": "NOT RUN", "contracts": sorted(coverage),
            "coverage": coverage, "fixture_and_specification_sha256": hashes,
            "environment": {"python": sys.version, "platform": platform.platform(), "tools": tools},
            "results": results, "status": "PASS" if not dirty and all(r["status"] == "PASS" for r in results + tools) else "FAIL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_review()
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        print(raw, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
