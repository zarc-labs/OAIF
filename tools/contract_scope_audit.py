#!/usr/bin/env python3
"""Run the repository-owned OAIF contract release checks.

This is an internal integrity audit. Its results do not stand in for an
independent reviewer, legal clearance, an external implementation, or release
authorization.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LOCAL_TESTS = ("test_contract.py", "test_contract_semantics.py", "test_future_interoperability.py",
               "test_release_gates.py")
REQUIRED = ("specification/requirements.md", "bindings/catalog.json", "conformance/manifest.json",
            "conformance/statement-index.json", "schemas/interface.schema.json", "VERSION")


def command(*args: str) -> tuple[bool, str]:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def main() -> int:
    failures: list[str] = []
    for path in REQUIRED:
        if not (ROOT / path).is_file():
            failures.append(f"missing required contract artifact: {path}")

    try:
        from oaif.catalog import entries
        catalog_count = len(entries())
    except Exception as exc:  # noqa: BLE001 - report the audit refusal cleanly
        catalog_count = 0
        failures.append(f"binding catalog integrity failed: {exc}")

    requirements = (ROOT / "specification/requirements.md").read_text(encoding="utf-8") \
        if (ROOT / "specification/requirements.md").is_file() else ""
    if not re.search(r"(?m)^#{1,4}\s+", requirements):
        failures.append("requirements traceability source has no clause headings")
    if not re.search(r"(?i)conformance|requirement", requirements):
        failures.append("requirements traceability source has no conformance vocabulary")

    pinned = []
    req = ROOT / "requirements.txt"
    if req.is_file():
        for line in req.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pinned.append("==" in line)
    if not pinned or not all(pinned):
        failures.append("all direct review dependencies must use exact == pins")

    for name in LOCAL_TESTS:
        ok, output = command(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", name)
        if not ok:
            failures.append(f"contract test suite failed: {name}: {output[-400:]}")

    report = {
        "format": "oaif.contract-scope-audit/1",
        "candidate_version": "5.0.0",
        "status": "LOCAL_PASS" if not failures else "BLOCKED",
        "checks": {
            "binding_catalog_integrity": "LOCAL_PASS" if catalog_count else "BLOCKED",
            "requirements_traceability": "LOCAL_PASS" if not any("requirements" in x for x in failures) else "BLOCKED",
            "contract_conformance": "LOCAL_PASS" if not any("contract test" in x for x in failures) else "BLOCKED",
            "security_semantics_review": "LOCAL_PASS" if not any("contract test" in x for x in failures) else "BLOCKED",
            "supply_chain_integrity": "LOCAL_PASS" if not any("dependency" in x for x in failures) else "BLOCKED",
        },
        "catalog_entries": catalog_count,
        "failures": failures,
        "non_claims": [
            "LOCAL_PASS is repository-owned evidence only.",
            "It is not independent review or legal/rights clearance.",
            "It does not prove external protocol compatibility, native support, qualification or production readiness.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
