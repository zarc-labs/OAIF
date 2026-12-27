#!/usr/bin/env python3
"""Fail-closed readiness audit for an OAIF contract-specification release.

This checker evaluates OAIF's declared contract scope only. It does not require
runtime, hardware, product, consumer-cutover or SDK qualification, and it never
turns self-attested or missing external evidence into approval.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
REQUIRED_DIRS = (
    "specification",
    "grammar",
    "schemas",
    "bindings",
    "conformance",
    "governance",
    "docs",
    "examples",
)
CORE_CLASSES = {
    "requirement",
    "interface_capability",
    "review_finding",
    "verification_activity",
}
RELEASE_GATES = (
    "rights_clearance",
    "independent_review",
    "security_semantics_review",
    "supply_chain_integrity",
    "binding_catalog_integrity",
    "requirements_traceability",
    "contract_conformance",
    "release_authorization",
)
WAIVED_GATES = {"rights_clearance", "independent_review", "release_authorization"}
POSITIVE_GATE_VALUES = {"APPROVED", "PASSED", "QUALIFIED", "GRANTED", "LOCAL_PASS"}
VERIFIED_VALUES = {"SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED"}


def tracked_files() -> list[str]:
    import subprocess

    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-z"], text=False
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeError("git ls-files is required for a complete repository audit") from exc
    return sorted(item for item in out.decode().split("\0") if item)


def unresolved_core(row: dict) -> bool:
    """Check only contract-release evidence, not downstream implementation state."""
    if row.get("external_blockers"):
        return False
    if not row.get("disposition"):
        return True
    return row.get("verification_status") not in VERIFIED_VALUES


def main() -> int:
    failures: list[str] = []
    version_path = ROOT / "VERSION"
    init_path = ROOT / "oaif" / "__init__.py"
    gates_path = ROOT / "governance" / "release-gates.json"

    release = version_path.read_text(encoding="utf-8").strip() if version_path.is_file() else ""
    if not version_path.is_file():
        failures.append("VERSION is missing")
    elif not SEMVER.fullmatch(release):
        failures.append(f"VERSION is not one semantic-version line: {release!r}")

    if init_path.is_file():
        matches = re.findall(
            r'^__version__\s*=\s*"([^"]+)"$',
            init_path.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        if len(matches) != 1:
            failures.append("oaif/__init__.py contains an invalid duplicate version authority")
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

    waived = set()
    policy_path = ROOT / "governance" / "production-readiness.json"
    if policy_path.is_file():
        try:
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            waived = set(policy.get("owner_waived_gates", []))
        except (OSError, ValueError):
            failures.append("production-readiness.json owner_waived_gates is unreadable")
    if not waived.issubset(WAIVED_GATES):
        failures.append("production-readiness.json names an unsupported owner-waived gate")

    for name in RELEASE_GATES:
        value = gates.get(name)
        if name in waived and value == "OWNER_WAIVED":
            continue
        if value not in POSITIVE_GATE_VALUES:
            failures.append(f"{name} is not cleared ({value!r})")

    audit: dict = {}
    audit_path = ROOT / "tools" / "contract_scope_audit.py"
    if not audit_path.is_file():
        failures.append("tools/contract_scope_audit.py is missing")
    else:
        result = subprocess.run(["python", str(audit_path)], cwd=ROOT,
                                capture_output=True, text=True)
        try:
            audit = json.loads(result.stdout)
        except ValueError:
            failures.append("contract scope audit did not emit valid JSON")
        if result.returncode or audit.get("status") != "LOCAL_PASS":
            failures.append("repository-owned contract scope audit is not passing")

    files = tracked_files()
    if not files:
        failures.append("git ls-files returned no tracked files")
    for directory in REQUIRED_DIRS:
        if not any(item == directory or item.startswith(directory + "/") for item in files):
            failures.append(f"required contract area is empty or absent: {directory}/")
    for item in files:
        lower = item.lower()
        if lower.endswith((".pem", ".key")) or lower.startswith(("dist/", "build/")):
            failures.append(f"forbidden release content is tracked: {item}")

    report = {
        "format": "oaif.production-readiness/5",
        "scope": "OAIF contract and interface specification release only",
        "candidate_version": release,
        "release_gate_status": status,
        "tracked_file_count": len(files),
        "contract_scope_audit": audit,
        "release_gates": {name: gates.get(name) for name in RELEASE_GATES},
        "status": "BLOCKED" if failures else "READY_FOR_OWNER_RELEASE_REVIEW",
        "failures": failures,
        "non_scope_note": (
            "The superseded implementation/technology completion register is not "
            "an OAIF contract-release input. Runtime, hardware, product, consumer "
            "cutover, SDK and native qualification remain out of scope."
        ),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
