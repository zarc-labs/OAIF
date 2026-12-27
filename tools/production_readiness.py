#!/usr/bin/env python3
"""Fail-closed audit for the OAIF contract review candidate."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_GATES = ("contract_conformance", "binding_catalog_integrity",
                  "requirements_traceability", "design_baseline_freeze")
POSITIVE = {"LOCAL_PASS", "FROZEN"}


def tracked_files() -> list[str]:
    result = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True,
                            capture_output=True)
    return sorted(item for item in result.stdout.decode().split("\0") if item)


def main() -> int:
    failures: list[str] = []
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    gates_path = ROOT / "governance/release-gates.json"
    gates = json.loads(gates_path.read_text(encoding="utf-8"))
    if gates.get("format") != "oaif.contract-release/1":
        failures.append("release-gates format is not the contract-only format")
    if gates.get("candidate_version") != version:
        failures.append("release-gates candidate version disagrees with VERSION")
    if gates.get("status") != "CONTRACT_REVIEW_CANDIDATE":
        failures.append("release-gates status is not CONTRACT_REVIEW_CANDIDATE")
    if set(gates.get("gates", {})) != set(REQUIRED_GATES):
        failures.append("release-gates contains an out-of-scope or missing gate")
    for name in REQUIRED_GATES:
        if gates.get("gates", {}).get(name) not in POSITIVE:
            failures.append(f"{name} is not passing")
        evidence = gates.get("evidence", {}).get(name)
        if not isinstance(evidence, str) or not (ROOT / evidence).is_file():
            failures.append(f"{name} evidence is missing")

    audit = {}
    result = subprocess.run([sys.executable, str(ROOT / "tools/contract_scope_audit.py")],
                            cwd=ROOT, capture_output=True, text=True)
    try:
        audit = json.loads(result.stdout)
    except ValueError:
        failures.append("contract scope audit did not emit valid JSON")
    if result.returncode or audit.get("status") != "LOCAL_PASS":
        failures.append("contract scope audit is not passing")

    baseline = {}
    result = subprocess.run([sys.executable, "-m", "oaif", "baseline-verify"], cwd=ROOT,
                            capture_output=True, text=True)
    try:
        baseline = json.loads(result.stdout)
    except ValueError:
        failures.append("baseline verification did not emit valid JSON")
    if result.returncode or baseline.get("status") != "FROZEN_REVIEW_CANDIDATE":
        failures.append("frozen baseline verification failed")

    files = tracked_files()
    forbidden = [path for path in files if path.lower().endswith((".pem", ".key"))]
    failures.extend(f"forbidden release content is tracked: {path}" for path in forbidden)
    expected_pinned = len(files) - 1 if "governance/baseline-5.0.0.json" in files else len(files)
    if baseline.get("files_verified") != expected_pinned:
        failures.append("frozen baseline does not cover the complete tracked inventory")
    report = {
        "format": "oaif.contract-readiness-report/1",
        "candidate_version": version,
        "scope": "OAIF contract and declarative interface specification only",
        "tracked_file_count": len(files),
        "release_gates": gates.get("gates", {}),
        "contract_scope_audit": audit,
        "baseline_verification": baseline,
        "status": "BLOCKED" if failures else "READY_FOR_CONTRACT_REVIEW",
        "failures": failures,
        "non_scope_note": "Runtime, SDK, native, protocol, hardware, product, legal, independent-review and production-authorization decisions are outside OAIF.",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
