#!/usr/bin/env python3
"""Audit the current OAIF contract release plan.

The release tree is contract-only. Older implementation and technology
backlog registers are not release inputs and must not be used to manufacture
an OAIF readiness failure. This audit checks retained contract areas, the
current work-package disposition, and portable authoring examples. It does
not assess implementation, legal rights, independent review, or authorization.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_DIRS = ("specification", "grammar", "schemas", "bindings", "conformance",
                 "governance", "docs", "examples", "oaif", "tests")
PLAN = ROOT / "governance" / "edition5-scope.json"
REQUIRED_WORK_PACKAGES = tuple(f"WP{i}" for i in range(9))
ALLOWED_STATES = {"COMPLETE", "CONTRACT_REVIEW_CANDIDATE", "OUT_OF_SCOPE"}


def _validate_examples() -> list[str]:
    failures: list[str] = []
    for path in sorted((ROOT / "examples").glob("*.yaml")):
        result = subprocess.run([sys.executable, "-m", "oaif", "validate", str(path)],
                                cwd=ROOT, capture_output=True, text=True)
        if result.returncode:
            failures.append(f"example validation failed: {path}: {result.stderr.strip()}")
    return failures


def main() -> int:
    failures: list[str] = []
    for directory in REQUIRED_DIRS:
        if not (ROOT / directory).is_dir():
            failures.append(f"required contract area is absent: {directory}/")
    plan: dict = {}
    if not PLAN.is_file():
        failures.append("governance/edition5-scope.json is missing")
    else:
        try:
            plan = json.loads(PLAN.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            failures.append(f"edition5-scope.json is not valid JSON: {exc}")
        if plan.get("candidate_version") != "5.0.0":
            failures.append("edition5-scope.json candidate_version is not 5.0.0")
        packages = plan.get("work_packages", {})
        missing = [name for name in REQUIRED_WORK_PACKAGES if name not in packages]
        if missing:
            failures.append("edition5-scope.json is missing work packages: " + ", ".join(missing))
        for name in REQUIRED_WORK_PACKAGES:
            record = packages.get(name)
            if not isinstance(record, dict):
                failures.append(f"{name} must be a structured work-package record")
                continue
            state = record.get("state")
            if state not in ALLOWED_STATES:
                failures.append(f"{name} has invalid state {state!r}")
            if not isinstance(record.get("acceptance"), str) or not record["acceptance"].strip():
                failures.append(f"{name} has no acceptance criteria")
            evidence = record.get("evidence")
            if not isinstance(evidence, list) or not evidence:
                failures.append(f"{name} has no evidence list")
            else:
                for item in evidence:
                    if not isinstance(item, str) or not (ROOT / item).is_file():
                        failures.append(f"{name} evidence is missing: {item}")
            if record.get("mandatory") is True and state != "COMPLETE":
                failures.append(f"mandatory work package {name} is unresolved: {state}")
    failures.extend(_validate_examples())
    report = {
        "format": "oaif.plan-audit/3", "candidate_version": "5.0.0",
        "scope": "OAIF contract and interface specification only",
        "required_contract_areas": list(REQUIRED_DIRS),
        "work_packages": plan.get("work_packages", {}),
        "legacy_register": {"used": False,
            "reason": "superseded implementation, native, research and technology backlog; not an OAIF contract release input"},
        "status": "BLOCKED" if failures else "COMPLETE", "failures": failures,
        "non_claims": ["No independent review is inferred.",
                       "No legal or rights clearance is inferred.",
                       "No external interoperability, native support or qualification is inferred.",
                       "No production release authorization is inferred."],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
