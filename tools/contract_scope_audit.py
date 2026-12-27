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
TRACE = ROOT / "governance/requirements-traceability.json"
REQUIRED = ("specification/requirements.md", "bindings/catalog.json", "conformance/manifest.json",
            "schemas/interface.schema.json", "VERSION")


def command(*args: str) -> tuple[bool, str]:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def validate_trace(failures: list[str]) -> int:
    if not TRACE.is_file():
        failures.append("requirements-traceability.json is missing")
        return 0
    try:
        trace = json.loads(TRACE.read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "conformance/manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        failures.append(f"requirements trace cannot be loaded: {exc}")
        return 0
    vectors = {row.get("vector") for row in manifest.get("vectors", [])}
    records = trace.get("requirements")
    ids = trace.get("requirement_ids")
    if not isinstance(records, list) or not records or ids != [row.get("id") for row in records]:
        failures.append("requirements trace IDs and records are not a deterministic ordered set")
        return 0
    document = (ROOT / "specification/requirements.md").read_text(encoding="utf-8")
    document_ids = set(re.findall(r"(?m)^\|\s*(R\d+)\s*\|", document))
    if document_ids != set(ids):
        failures.append("requirements document IDs do not match machine-readable trace")
    for row in records:
        rid = row.get("id", "<missing>")
        for field in ("clause", "schema", "tests", "positive_vectors", "negative_vectors", "expected_result"):
            if not row.get(field):
                failures.append(f"{rid} has no {field}")
        source = str(row.get("clause", "")).split("#", 1)[0]
        if source and not (ROOT / source).is_file():
            failures.append(f"{rid} clause source is missing: {source}")
        if row.get("schema") and not (ROOT / row["schema"]).is_file():
            failures.append(f"{rid} schema is missing: {row['schema']}")
        for test in row.get("tests", []):
            if not (ROOT / test).is_file():
                failures.append(f"{rid} test is missing: {test}")
        for vector in row.get("positive_vectors", []) + row.get("negative_vectors", []):
            if vector not in vectors:
                failures.append(f"{rid} vector is missing from conformance manifest: {vector}")
    return len(records)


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

    trace_count = validate_trace(failures)
    ok, output = command(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py")
    if not ok:
        failures.append(f"complete contract test suite failed: {output[-1000:]}")

    report = {
        "format": "oaif.contract-scope-audit/1",
        "candidate_version": "5.0.0",
        "status": "LOCAL_PASS" if not failures else "BLOCKED",
        "checks": {
            "binding_catalog_integrity": "LOCAL_PASS" if catalog_count else "BLOCKED",
            "contract_conformance": "LOCAL_PASS" if not any("test suite" in x for x in failures) else "BLOCKED",
            "requirements_traceability": "LOCAL_PASS" if trace_count and not any("requirements" in x or "trace" in x for x in failures) else "BLOCKED",
            "supply_chain_integrity": "LOCAL_PASS" if not any("dependency" in x for x in failures) else "BLOCKED",
        },
        "catalog_entries": catalog_count,
        "requirements_traced": trace_count,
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
