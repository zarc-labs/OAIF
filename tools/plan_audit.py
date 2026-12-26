#!/usr/bin/env python3
"""Audit the OAIF plan against the committed completion register.

This is a contract-scope audit. It distinguishes unfinished OAIF-owned rows from
rows that need evidence or decisions outside this repository, and it understands
the register's shared-reference vocabulary. It never changes a disposition or
gate state.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "governance" / "completion-register.json"
CORE_CLASSES = {
    "requirement",
    "interface_capability",
    "review_finding",
    "verification_activity",
}
COMPLETE_IMPLEMENTATION = {
    "IMPLEMENTED",
    "INTEGRATED",
    "SOFTWARE_VERIFIED",
    "INDEPENDENTLY_VERIFIED",
}
COMPLETE_INTEGRATION = {"INTEGRATED", "INTEROPERABILITY_VERIFIED", "NOT_APPLICABLE"}
COMPLETE_VERIFICATION = {"SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED"}


def values(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        yield from (item for item in value if isinstance(item, str))


def unresolved_core(row: dict) -> bool:
    """Return whether a core row is explicitly unfinished in the register.

    External blockers are reported separately. A row is not considered complete
    merely because an implementation exists: its disposition, integration and
    verification fields must also state completion.
    """
    if row.get("external_blockers"):
        return False
    if not row.get("disposition"):
        return True
    if row.get("implementation_status") not in COMPLETE_IMPLEMENTATION:
        return True
    if row.get("integration_status") not in COMPLETE_INTEGRATION:
        return True
    return row.get("verification_status") not in COMPLETE_VERIFICATION


def inspect_references(rows: list[dict]) -> tuple[list[dict], list[str]]:
    missing: list[dict] = []
    shared: list[str] = []
    for row in rows:
        for key in ("source", "evidence", "specification", "test"):
            for value in values(row.get(key)):
                if value.startswith(("http://", "https://")):
                    continue
                if value.startswith("shared:"):
                    shared.append(value)
                    continue
                path = value.split("#", 1)[0]
                if ":" in path:
                    path = path.split(":", 1)[0]
                if path and not (ROOT / path).is_file():
                    missing.append({"id": row.get("id"), "field": key, "path": path})
    return missing, sorted(set(shared))


def main() -> int:
    document = json.loads(REGISTER.read_text(encoding="utf-8"))
    rows = document.get("rows", [])
    malformed = [row for row in rows if not isinstance(row, dict) or not row.get("id")]
    valid_rows = [row for row in rows if isinstance(row, dict) and row.get("id")]

    unresolved = [
        row for row in valid_rows
        if row.get("record_class") in CORE_CLASSES and unresolved_core(row)
    ]
    external = [
        row for row in valid_rows
        if row.get("record_class") in CORE_CLASSES and row.get("external_blockers")
    ]
    out_of_scope = [
        row for row in valid_rows if row.get("record_class") not in CORE_CLASSES
    ]
    missing_sources, shared_references = inspect_references(valid_rows)

    report = {
        "format": "oaif.plan-audit/2",
        "register_rows": len(rows),
        "register_counts": document.get("counts", {}),
        "core_classes": sorted(CORE_CLASSES),
        "repository_owned_rows": len(unresolved),
        "completed_core_rows": len([
            row for row in valid_rows
            if row.get("record_class") in CORE_CLASSES and row not in unresolved
        ]),
        "external_evidence_rows": len(external),
        "out_of_scope_rows": len(out_of_scope),
        "malformed_rows": len(malformed),
        "missing_source_paths": missing_sources,
        "shared_references": shared_references,
        "status": "BLOCKED" if malformed or missing_sources or unresolved else "COMPLETE",
        "repository_owned_rule": (
            "A core row is complete only when its disposition, implementation, "
            "integration and verification fields explicitly state completion."
        ),
        "external_rule": (
            "Rows requiring rights, independent assessment, hardware, OEM/supplier "
            "access or external specifications cannot be completed by repository edits alone."
        ),
        "scope": "OAIF contract and interface specification only; no approval, qualification or release authorization",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["status"] != "COMPLETE" else 0


if __name__ == "__main__":
    raise SystemExit(main())
