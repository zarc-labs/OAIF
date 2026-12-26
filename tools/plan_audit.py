#!/usr/bin/env python3
"""Audit the OAIF plan against the committed completion register.

The report distinguishes repository-owned implementation work from evidence that must
come from outside this repository. It never changes a disposition or gate state.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "governance" / "completion-register.json"

def main() -> int:
    document = json.loads(REGISTER.read_text(encoding="utf-8"))
    rows = document.get("rows", [])
    internal = []
    external = []
    malformed = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("id"):
            malformed.append(row)
            continue
        blockers = row.get("external_blockers") or row.get("acceptance_gate", "")
        if blockers:
            external.append(row)
        else:
            internal.append(row)

    missing_sources = []
    for row in rows:
        for key in ("source", "evidence", "specification", "test"):
            value = row.get(key)
            if isinstance(value, str) and value and not value.startswith(("http://", "https://")):
                path = value.split("#", 1)[0].split(":", 1)[0]
                if path and not (ROOT / path).is_file():
                    missing_sources.append({"id": row.get("id"), "field": key, "path": path})

    counts = document.get("counts", {})
    report = {
        "format": "oaif.plan-audit/1",
        "register_rows": len(rows),
        "register_counts": counts,
        "repository_owned_rows": len(internal),
        "external_evidence_rows": len(external),
        "malformed_rows": len(malformed),
        "missing_source_paths": missing_sources,
        "status": "BLOCKED" if malformed or missing_sources or internal or external else "COMPLETE",
        "repository_owned_rule": "Rows without an external blocker are unfinished OAIF work until their acceptance criteria and evidence are satisfied.",
        "external_rule": "Rows requiring rights, independent assessment, hardware, OEM/supplier access or external specifications cannot be completed by repository edits alone.",
        "scope": "audit only; no approval, qualification or release authorization",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["status"] != "COMPLETE" else 0

if __name__ == "__main__":
    raise SystemExit(main())
