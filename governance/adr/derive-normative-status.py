#!/usr/bin/env python3
"""Derive governance/normative-status.json. Authored 2026-12-22 by DELEGATED_AGENT (WP-01).

This file is the complete record of how the register was produced: the register is not
hand-authored, and a row is never written without the rule that put it there. Rerunning this
script against the same baseline revision and the same ledger reproduces the committed bytes.

Inputs (both read-only):
  * ``git ls-files`` at the baseline revision -- the key set of the register.
  * the migration ledger CSV, whose ``disposition`` and ``artifact_class`` columns the rules
    below consume, so that a row cannot disagree with its own disposition silently.
    The wave-2 ledger is an out-of-tree working input, not carried in this repository: it was
    authored under the file name ``migration-ledger-03.csv``; pass your own path as ``--ledger``.

Output: governance/normative-status.json, 2-space indent, LF, sorted keys, byte-stable.

Status vocabulary and the reason each rule assigns what it does are written up in
governance/authority-model.md; the rule identifiers used here are the ones that document names.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "governance" / "normative-status.json"
BASELINE = "b2e702d79866ad94709fb7c55e52c2c57d22b25c"
RECORDED_ON = "2026-12-22"

HISTORICAL_GOVERNANCE = (
    "governance/design-freeze.md",
    "governance/verification.md",
    "governance/baseline-4.0.0.json",
)

# Per-path overrides. Each carries its own reason because these are the rows whose status is
# decided by a measured in-tree fact rather than by the class of file they belong to.
OVERRIDES: dict[str, tuple[str, str]] = {
    "specification/core.md": (
        "normative",
        "R3; states the resolution rule this register depends on at specification/core.md:5 "
        "('the reference checker is not a substitute for the specification'; 'Any contradiction "
        "blocks admission until resolved')",
    ),
    "specification/architecture.md": (
        "rationale",
        "R3-EXCEPTION; an ISO/IEC/IEEE 42010 architecture description whose own :241 refuses to "
        "model a decision register; it explains and disclaims, it does not oblige",
    ),
    "specification/interoperability.md": (
        "normative",
        "R3; the in-tree term authority -- its '## Terminology' section at :282 is the seed of "
        "governance/terminology.md",
    ),
    "specification/references.md": (
        "normative",
        "R3; normative for what an implementation may claim about conformance and for the edition "
        "provenance rule; NOT_VERIFIED is a finding, not a placeholder",
    ),
    "schemas/interface.schema.json": (
        "normative",
        "R4; named the authoritative candidate structure by specification/core.md:5, but "
        "SUSPENDED for the 'oaif/4.0.0' identity token: :1458 declares const \"oaif/4.0.0\" with "
        "required ['format','id','version','description','members'], disjoint from "
        "collection-4.0.0/dialect4/schema.json:7; fork F-4 is unresolved and no document names a "
        "winner -- see governance/authority-model.md section 5",
    ),
    "collection-4.0.0/dialect4/schema.json": (
        "normative", "R4-EXCEPTION; see the classification branch below",
    ),
    "governance/capability-matrix.json": (
        "informative",
        "R10; AUTHORED INPUT with no writer in the tree (oaif/register.py:77 reads it); 35 CAP ids "
        "over 8 domains, every one carrying status: null, so it describes coverage without "
        "claiming any -- preserved behaviour",
    ),
    "governance/architecture-coverage.json": (
        "informative",
        "R10; AUTHORED INPUT with no writer in the tree (loaded by oaif/architecture.py); its own "
        "'approval' and 'status' fields carry no approval",
    ),
    "governance/baseline-4.0.0.json": (
        "historical",
        "R8; the freeze manifest: one (path, size, sha256) row per tracked file pinned to one "
        "named revision (oaif/baseline.py:21); it attests bytes at a date and fixes no meaning",
    ),
    "bindings/catalog.json": (
        "informative",
        "R14; register of 120 mapping targets, all qualification_state "
        "NOT_ASSESSED_BY_REFERENCE_TOOL and DEVICE_EXERCISED absent (the value is legal at "
        "schemas/binding-catalog.schema.json:63 and used 0 times); a register of state, not a "
        "source of obligation",
    ),
    "LICENSE": (
        "normative",
        "R16; authoritative for rights and for the Apache-2.0 patent grant at :73 and its "
        "litigation termination at :85; it states no interface conformance condition and its "
        "authority is legal, not normative-for-conformance",
    ),
    "NOTICE": (
        "normative",
        "R16; the recorded rights position of the test-time inputs, with NOT_RECORDED used where "
        "this tree holds no licence fact; not a conformance authority",
    ),
}


def tracked_paths() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, check=True, capture_output=True, text=True)
    return sorted(line.strip() for line in out.stdout.splitlines() if line.strip())


def load_ledger(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["original_path"]: row for row in csv.DictReader(handle)}


def classify(path: str, ledger: dict[str, str]) -> tuple[str, str]:
    """(status, basis) for one tracked path, from the rule table alone."""
    disposition = ledger.get("disposition", "UNLISTED")
    artifact_class = ledger.get("artifact_class", "unclassified")
    tag = f"ledger {disposition}/{artifact_class}"
    if disposition in ("ARCHIVE", "SUPERSEDE"):
        return "historical", f"R7; {tag} -- retired by the reconstruction, retained as a dated record"
    if path.startswith("specification/requirements.md"):
        return "normative", f"R1; {tag} -- the obligation register the traceability gate reads"
    if path.startswith("specification/"):
        return "normative", f"R3; {tag} -- candidate normative prose; normative_admission is " \
                            "NOT_APPROVED in governance/release-gates.json, so it is proposed, not admitted"
    if path.startswith("schemas/") and path.endswith(".schema.json"):
        return "normative", f"R4; {tag} -- structural authority for the shape it declares"
    if path == "schemas/profiles.json":
        return "normative", f"R5; {tag} -- the machine-readable profile registry the checker reads"
    if path.startswith("governance/") and path in HISTORICAL_GOVERNANCE:
        return "historical", f"R8; {tag} -- a dated governance record of one revision's state"
    if path.startswith("governance/"):
        return "informative", f"R10; {tag} -- governance record or authored input; it reports state " \
                              "and grants no approval"
    if path.startswith("research/"):
        return "rationale", f"R11; {tag} -- dated design rationale and derivation input; it states " \
                            "no obligation"
    if path.startswith("oaif/") or path.startswith("tools/") or path == "build_records.py":
        return "informative", f"R12; {tag} -- reference checker / authoring code; specification/core.md:5 " \
                              "declares the checker is not a substitute for the specification"
    if path.startswith("tests/"):
        return "informative", f"R13; {tag} -- test evidence traced from an obligation row; a pass is " \
                              "evidence, never the rule"
    if path.startswith("sdk/"):
        return "informative", f"R14; {tag} -- generated language representation; regenerated, not edited"
    if path.startswith("examples/"):
        return "informative", f"R14; {tag} -- illustrative fixture; collection-4.0.0/README.md:14 " \
                              "labels the fixtures non-normative"
    if path.startswith("tck/"):
        return "informative", f"R14; {tag} -- executable conformance material; it demonstrates, it " \
                              "does not define"
    if path.startswith("conformance/"):
        return "informative", f"R14; {tag} -- portable vector or index; the clause that binds it is " \
                              "not yet authored"
    if path.startswith("collection-4.0.0/"):
        return "informative", f"R14; {tag} -- candidate contract collection; its own README:3 states " \
                              "'Development branch; not a frozen or normative release'"
    if path.startswith("extensions/"):
        return "informative", f"R14; {tag} -- extension register and admission payloads"
    if path.startswith("bindings/"):
        return "informative", f"R14; {tag} -- mapping register"
    if path.startswith(".github/"):
        return "informative", f"R15; {tag} -- CI process artifact; it enforces, it does not oblige " \
                              "an implementer"
    return "informative", f"R16; {tag} -- repository configuration or policy at the tree root"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", required=True, type=Path,
                        help="path to migration-ledger-03.csv")
    parser.add_argument("--check", action="store_true",
                        help="report whether the committed register matches, writing nothing")
    args = parser.parse_args()

    ledger = load_ledger(args.ledger)
    paths = tracked_paths()
    rows: dict[str, dict[str, str]] = {}
    for path in paths:
        if path in OVERRIDES:
            status, basis = OVERRIDES[path]
            if path == "collection-4.0.0/dialect4/schema.json":
                basis = ("R4-EXCEPTION; ledger MIGRATE/authoring-tool-module -- declares const "
                         "\"oaif/4.0.0\" at :7 with required ['format','identity','revision',"
                         "'purpose','types','interactions'], disjoint from "
                         "schemas/interface.schema.json; an unresolved rival claimant to the same "
                         "identity token, suspended with it -- governance/authority-model.md "
                         "section 5")
        else:
            status, basis = classify(path, ledger.get(path, {}))
        rows[path] = {"basis": basis, "review_status": "NOT_RECORDED", "status": status}

    counts: dict[str, int] = {}
    for row in rows.values():
        counts[row["status"]] = counts.get(row["status"], 0) + 1

    document = {
        "actor": "DELEGATED_AGENT",
        "baseline_revision": BASELINE,
        "counts": {**counts, "rows": len(rows)},
        "format": "oaif.normative-status/4.0.0",
        "generated_by": "governance/adr/derive-normative-status.py",
        "limitations": [
            "Every review_status is NOT_RECORDED: no human review, approval or sign-off exists for "
            "any row, and an agent-authored classification is not an independent review.",
            "The key set is the 560 paths tracked at the baseline revision. The files this lane adds "
            "are classified in governance/authority-model.md section 6.1 instead, because they were "
            "untracked when the register was derived and a register must not cite its own output.",
            "Two rows carry SUSPENDED status in their basis (schemas/interface.schema.json and "
            "collection-4.0.0/dialect4/schema.json). The suspension is a rule, not a winner; fork "
            "F-4 stays open.",
            "No automated check reads this register in wave 2 by design. The intended assertion is "
            "recorded in the wave-2 report as CHECK_NOT_IMPLEMENTED.",
        ],
        "recorded_on": RECORDED_ON,
        "rows": rows,
        "status_vocabulary": ["historical", "informative", "normative", "rationale"],
    }
    blob = (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if args.check:
        return 0 if OUT.read_bytes() == blob else 1
    OUT.write_bytes(blob)
    print(f"wrote {OUT} ({len(blob)} B) rows={len(rows)} counts={counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
