#!/usr/bin/env python3
"""Fail-closed production-readiness audit for an OAIF release candidate.

The audit checks repository-internal invariants and consumes the committed completion
register. It never turns self-attested or missing external evidence into approval.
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
    register_path = ROOT / "governance" / "completion-register.json"

    release = version_path.read_text(encoding="utf-8").strip() if version_path.is_file() else ""
    if not version_path.is_file():
        failures.append("VERSION is missing")
    elif not SEMVER.fullmatch(release):
        failures.append(f"VERSION is not one semantic-version line: {release!r}")

    if not init_path.is_file():
        failures.append("oaif/__init__.py is missing")
    else:
        matches = re.findall(r'^__version__\s*=\s*"([^"]+)"$',
                            init_path.read_text(encoding="utf-8"), re.MULTILINE)
        if len(matches) != 1:
            failures.append("oaif/__init__.py must contain exactly one __version__ authority")
        elif release and matches[0] != release:
            failures.append(f"VERSION={release!r} disagrees with oaif.__version__={matches[0]!r}")

    gates: dict = {}
    status = ""
    if not gates_path.is_file():
        failures.append("governance/release-gates.json is missing")
    else:
        try:
            document = json.loads(gates_path.read_text(encoding="utf-8"))
            gates = document.get("gates", {})
            status = document.get("status", "")
            if document.get("candidate_version") != release:
                failures.append("release-gates.json candidate_version disagrees with VERSION")
            if status not in {"RELEASE_CANDIDATE", "PRODUCTION_READY"}:
                failures.append(f"release-gates status is not release-ready: {status!r}")
            if not isinstance(gates, dict):
                failures.append("release-gates.json gates must be an object")
        except (OSError, ValueError) as exc:
            failures.append(f"release-gates.json is not valid JSON: {exc}")

    for name in EXTERNAL_GATES:
        value = gates.get(name)
        if value not in {"APPROVED", "PASSED", "QUALIFIED", "GRANTED"}:
            failures.append(f"{name} is not cleared ({value!r})")

    register = {}
    if not register_path.is_file():
        failures.append("governance/completion-register.json is missing")
    else:
        try:
            register = json.loads(register_path.read_text(encoding="utf-8"))
            counts = register.get("counts", {})
            if not isinstance(counts, dict):
                failures.append("completion-register counts must be an object")
            else:
                remaining = counts.get("remaining")
                gate_ready = counts.get("gate_ready")
                if not isinstance(remaining, int) or remaining != 0:
                    failures.append(f"completion-register remaining is not zero: {remaining!r}")
                if not isinstance(gate_ready, int) or gate_ready != counts.get("total"):
                    failures.append(
                        f"completion-register gate_ready does not equal total: "
                        f"{gate_ready!r}/{counts.get('total')!r}"
                    )
                if counts.get("independently_verified", 0) != counts.get("total", -1):
                    failures.append("completion-register is not independently verified for every applicable row")
                if counts.get("hardware_qualified", 0) != counts.get("total", -1):
                    failures.append("completion-register is not hardware-qualified for every applicable row")
        except (OSError, ValueError) as exc:
            failures.append(f"completion-register.json is not valid JSON: {exc}")

    files = tracked_files()
    if not files:
        failures.append("git ls-files returned no tracked files")
    for directory in REQUIRED_DIRS:
        if not any(item == directory or item.startswith(directory + "/") for item in files):
            failures.append(f"required repository area is empty or absent: {directory}/")
    for item in files:
        lower = item.lower()
        if lower.endswith((".pem", ".key")) or lower.startswith(("dist/", "build/")):
            failures.append(f"forbidden release content is tracked: {item}")

    counts = register.get("counts", {}) if isinstance(register, dict) else {}
    report = {
        "format": "oaif.production-readiness/2",
        "candidate_version": release,
        "release_gate_status": status,
        "tracked_file_count": len(files),
        "completion_register": {
            "total": counts.get("total"),
            "remaining": counts.get("remaining"),
            "gate_ready": counts.get("gate_ready"),
            "independently_verified": counts.get("independently_verified"),
            "hardware_qualified": counts.get("hardware_qualified"),
            "external_blockers": register.get("external_blockers") if isinstance(register, dict) else None,
        },
        "external_gates": {name: gates.get(name) for name in EXTERNAL_GATES},
        "status": "BLOCKED" if failures else "READY_FOR_OWNER_RELEASE_REVIEW",
        "failures": failures,
        "scope": "repository-internal checks; no independent qualification or legal approval",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
