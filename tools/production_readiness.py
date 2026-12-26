#!/usr/bin/env python3
"""Fail-closed production-readiness audit for an OAIF release candidate.

This tool checks repository-internal invariants only. It never treats a local claim as
independent qualification, rights clearance, or release approval.
"""
from __future__ import annotations
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
REQUIRED_DIRS = (
    "specification", "grammar", "schemas", "bindings", "conformance",
    "tools", "tests", "governance", "docs", "examples",
)
EXTERNAL_GATES = (
    "rights_clearance",
    "independent_review",
    "independent_implementations",
    "external_binding_qualification",
    "hardware_and_runtime_qualification",
    "production_qualification",
    "security_and_trust_qualification",
    "supply_chain_integrity",
)

def fail(message: str, failures: list[str]) -> None:
    failures.append(message)

def tracked_files() -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-z"], text=False
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeError("git ls-files is required for a complete repository audit") from exc
    return sorted(item for item in out.decode().split("\0") if item)

def main() -> int:
    failures: list[str] = []
    version_path = ROOT / "VERSION"
    init_path = ROOT / "oaif" / "__init__.py"
    gates_path = ROOT / "governance" / "release-gates.json"

    if not version_path.is_file():
        fail("VERSION is missing", failures)
        release = ""
    else:
        release = version_path.read_text(encoding="utf-8").strip()
        if not SEMVER.fullmatch(release):
            fail(f"VERSION is not one semantic-version line: {release!r}", failures)

    if not init_path.is_file():
        fail("oaif/__init__.py is missing", failures)
    else:
        source = init_path.read_text(encoding="utf-8")
        matches = re.findall(r'^__version__\s*=\s*"([^"]+)"$', source, re.MULTILINE)
        if len(matches) != 1:
            fail("oaif/__init__.py must contain exactly one __version__ authority", failures)
        elif release and matches[0] != release:
            fail(f"VERSION={release!r} disagrees with oaif.__version__={matches[0]!r}", failures)

    if not gates_path.is_file():
        fail("governance/release-gates.json is missing", failures)
        gates = {}
    else:
        try:
            document = json.loads(gates_path.read_text(encoding="utf-8"))
            gates = document.get("gates", {})
            if document.get("candidate_version") != release:
                fail("release-gates.json candidate_version disagrees with VERSION", failures)
            if not isinstance(gates, dict):
                fail("release-gates.json gates must be an object", failures)
        except (OSError, ValueError) as exc:
            fail(f"release-gates.json is not valid JSON: {exc}", failures)
            gates = {}

    for name in EXTERNAL_GATES:
        value = gates.get(name)
        if value not in {"APPROVED", "PASSED", "QUALIFIED", "GRANTED"}:
            fail(f"{name} is not cleared ({value!r})", failures)

    files = tracked_files()
    if not files:
        fail("git ls-files returned no tracked files", failures)
    for directory in REQUIRED_DIRS:
        if not any(item == directory or item.startswith(directory + "/") for item in files):
            fail(f"required repository area is empty or absent: {directory}/", failures)

    forbidden = {".env", ".pem", ".key", "dist/", "build/"}
    for item in files:
        lower = item.lower()
        if lower.endswith((".pem", ".key")) or lower.startswith(("dist/", "build/")):
            fail(f"forbidden release content is tracked: {item}", failures)

    report = {
        "format": "oaif.production-readiness/1",
        "candidate_version": release,
        "tracked_file_count": len(files),
        "required_areas": list(REQUIRED_DIRS),
        "external_gates": {name: gates.get(name) for name in EXTERNAL_GATES},
        "status": "BLOCKED" if failures else "READY_FOR_OWNER_RELEASE_REVIEW",
        "failures": failures,
        "scope": "repository-internal checks; no independent qualification or legal approval",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
