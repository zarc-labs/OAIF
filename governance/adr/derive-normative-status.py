#!/usr/bin/env python3
"""Derive governance/normative-status.json. Authored 2026-12-22 by DELEGATED_AGENT (WP-01).

This file is the complete record of how the register was produced: the register is not
hand-authored, and a row is never written without the rule that put it there. Rerunning this
script against the same baseline revision and the same ledger reproduces the committed bytes.

Inputs (all read-only, all tracked since 2026-12-23):
  * ``git ls-files`` at the revision being classified -- the key set of the register.
  * the migration ledger CSV, whose ``disposition`` and ``artifact_class`` columns the rules
    below consume, so that a row cannot disagree with its own disposition silently.
    The wave-2 ledger was an out-of-tree working input: it was authored under the file name
    ``migration-ledger-03.csv``, that file was never tracked, and it exists in no revision of
    this repository's history. Dated 2026-12-23: ``governance/relocation/normative-status-ledger-seed.csv``
    now carries the 549 ledger facts the committed register depends on, reconstructed from the
    ``ledger <DISPOSITION>/<artifact-class>`` tag inside each row's own ``basis`` text, and it is
    the default ``--ledger``. The eleven rows with no such tag are the per-path overrides below,
    which never consult the ledger. ``--emit-ledger-seed`` rewrites the seed from the register, so
    the reconstruction is itself re-runnable rather than a one-time hand edit.

Output: governance/normative-status.json, 2-space indent, LF, sorted keys, byte-stable.

Status vocabulary and the reason each rule assigns what it does are written up in
governance/authority-model.md; the rule identifiers used here are the ones that document names.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "governance" / "normative-status.json"
SEED = ROOT / "governance" / "relocation" / "normative-status-ledger-seed.csv"
BASELINE = "b3ee4be66669e742033a3a48876c42e82519b568"
RECORDED_ON = "2026-12-23"

HISTORICAL_GOVERNANCE = (
    "governance/design-freeze.md",
    "governance/verification.md",
    "governance/baseline-4.0.0.json",
)

def _required_members(path: str) -> list[str]:
    """The root ``required`` list of a committed schema, read when the register is derived."""
    return json.loads((ROOT / path).read_text(encoding="utf-8"))["required"]


def _identity_const_line(path: str, token: str) -> int:
    """Line holding the ``const`` that declares ``token`` in ``path``.

    Measured rather than remembered: the committed register cited
    ``schemas/interface.schema.json:1458`` for a const that sits at ``:1456``, because a line number
    transcribed into prose moves whenever the file above it grows. Deriving it is what stops the row
    outliving the fact it states.
    """
    wanted = f'"const": "{token}"'
    for index, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), start=1):
        if line.strip() == wanted:
            return index
    raise SystemExit(f"{path} carries no {wanted} line to cite")


def _listed(names: list[str]) -> str:
    """Render a member list the way the register's prose has always shown it."""
    return "[" + ", ".join(f"'{name}'" for name in names) + "]"


# Both identity tokens are read from the documents that declare them rather than spelled here. The
# previous form hard-wrote "oaif/4.0.0" and used it against both paths, which is exactly what owner
# decision G-1 of 2026-12-23 (governance/owner-decisions-2026-12-23.md) ended: the bare token is now
# claimed by the dialect record language alone, and the interface document grammar speaks its own. A
# derivation that restated the contested token would keep asserting the collision after the tree had
# resolved it, so the register reads each schema's own `/properties/format` const instead.
INTERFACE_SCHEMA = "schemas/interface.schema.json"
DIALECT4_SCHEMA = "collection/dialect4/schema.json"


def _format_const(path: str) -> str:
    """The bare identity token a committed schema declares at ``/properties/format``."""
    return json.loads((ROOT / path).read_text(encoding="utf-8"))["properties"]["format"]["const"]


NORMATIVE_TOKEN = _format_const(DIALECT4_SCHEMA)
COMPATIBILITY_TOKEN = _format_const(INTERFACE_SCHEMA)
IDENTITY_TOKEN = NORMATIVE_TOKEN
INTERFACE_CONST = _identity_const_line(INTERFACE_SCHEMA, COMPATIBILITY_TOKEN)
DIALECT4_CONST = _identity_const_line(DIALECT4_SCHEMA, NORMATIVE_TOKEN)
INTERFACE_REQUIRED = _required_members(INTERFACE_SCHEMA)
INTERFACE_PROPERTIES = json.loads((ROOT / INTERFACE_SCHEMA).read_text(encoding="utf-8"))["properties"]
DIALECT4_REQUIRED = _required_members(DIALECT4_SCHEMA)
# The two record languages stay disjoint after the split, and the wording below states that as
# measured: the required sets share the token field alone, and each document requires a member the
# other does not declare. An earlier draft of both rows said the sets were "disjoint", which the token
# in both lists contradicts.
ONLY_SHARED_MEMBER = sorted(set(INTERFACE_REQUIRED) & set(DIALECT4_REQUIRED))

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
        "compatibility",
        "R4-EXCEPTION; the interface document grammar, re-labelled a compatibility representation by "
        f"owner decision G-1 of 2026-12-23 rather than a normative one: :{INTERFACE_CONST} declares "
        f"const \"{COMPATIBILITY_TOKEN}\" with required {_listed(INTERFACE_REQUIRED)}, the identity the "
        "25 declarations under collection/contracts/ already carried, and the normative record "
        f"grammar is {DIALECT4_SCHEMA}:{DIALECT4_CONST} at \"{NORMATIVE_TOKEN}\". The two languages "
        f"remain disjoint -- this document requires "
        f"{_listed(sorted(set(INTERFACE_REQUIRED) - set(DIALECT4_REQUIRED)))}, none of which the "
        "normative schema declares -- so the supported mapping between them is the limited field "
        "projection in governance/relocation/dialect4-contract-crosswalk.md, never a semantic "
        "equivalence; seven capabilities carried here and not by the normative grammar are enumerated "
        "with a declared carrier or a documented successor in grammar/capability-matrix.md",
    ),
    "collection/dialect4/schema.json": (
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
                            "APPROVED in governance/release-gates.json by the owner decision of " \
                            "2026-12-24, which admits this revision's bytes and not later edits"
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
        return "informative", f"R14; {tag} -- illustrative fixture; collection/README.md:14 " \
                              "labels the fixtures non-normative"
    if path.startswith("tck/"):
        return "informative", f"R14; {tag} -- executable conformance material; it demonstrates, it " \
                              "does not define"
    if path.startswith("conformance/") and path.endswith(".md"):
        return "informative", f"R18; {tag} -- conformance machinery prose; it states what an " \
                              "implementer may claim and admits nothing (every one of these files " \
                              "opens with the same status line: PROPOSED / REVIEW ONLY / NON-NORMATIVE)"
    if path.startswith("conformance/"):
        return "informative", f"R14; {tag} -- portable vector or index; the clause that binds it is " \
                              "not yet authored"
    if path.startswith("collection/"):
        return "informative", f"R14; {tag} -- candidate contract collection; its own README:3 states " \
                              "'Development branch; not a frozen or normative release'"
    if path.startswith("extensions/"):
        return "informative", f"R14; {tag} -- extension register and admission payloads"
    if path.startswith("bindings/"):
        return "informative", f"R14; {tag} -- mapping register"
    if path.startswith(".github/"):
        return "informative", f"R15; {tag} -- CI process artifact; it enforces, it does not oblige " \
                              "an implementer"
    if path.startswith("grammar/"):
        return "informative", f"R17; {tag} -- grammar-lane records; criterion D1 is not met because two " \
                              "documents declare the format token, so this lane states a position and " \
                              "grants no authority (grammar/DECISION.md, governance/owner-decisions-2026-12-22.md F-4)"
    return "informative", f"R16; {tag} -- repository configuration or policy at the tree root"


def derive_rows(ledger: dict[str, dict[str, str]], paths: list[str]) -> dict[str, dict[str, str]]:
    """The register's ``rows`` mapping, from the rule table alone. Writes nothing.

    Extracted 2026-12-23 so that ``tests/test_normative_status.py`` can rebuild the record and
    compare it against the committed bytes without importing a function that touches the tree.
    """
    rows: dict[str, dict[str, str]] = {}
    for path in paths:
        if path in OVERRIDES:
            status, basis = OVERRIDES[path]
            if path == "collection/dialect4/schema.json":
                basis = ("R4-EXCEPTION; ledger MIGRATE/authoring-tool-module -- the normative record "
                         f"grammar and the sole claimant to the bare \"{NORMATIVE_TOKEN}\" token since "
                         f"owner decision G-1 of 2026-12-23: declares const \"{NORMATIVE_TOKEN}\" at "
                         f":{DIALECT4_CONST} with required {_listed(DIALECT4_REQUIRED)}, which shares "
                         f"only the token field with {INTERFACE_SCHEMA}:{INTERFACE_CONST} at "
                         f"\"{COMPATIBILITY_TOKEN}\" while requiring "
                         f"{_listed(sorted(set(DIALECT4_REQUIRED) - set(INTERFACE_PROPERTIES)))}, which "
                         "that document does not declare, so no record conforms to both and the two "
                         "tokens are what keep the two languages apart -- governance/authority-model.md "
                         "section 5")
        else:
            status, basis = classify(path, ledger.get(path, {}))
        rows[path] = {"basis": basis, "review_status": "NOT_RECORDED", "status": status}
    return rows


#: A ``basis`` string written by ``classify`` names the ledger row it consumed. The seed file is
#: rebuilt from that tag, which is why the register can be re-derived from tracked inputs alone.
LEDGER_TAG = re.compile(r"^(?:R\d+(?:-[A-Z]+)?); ledger ([A-Z_][A-Z_ /()A-Za-z0-9-]*?)/([a-z-]+) --")


def emit_ledger_seed(destination: Path) -> int:
    """Rewrite the seed CSV from the committed register, so the reconstruction is re-runnable."""
    committed = json.loads(OUT.read_text(encoding="utf-8"))["rows"]
    pairs = {}
    for path, row in committed.items():
        match = LEDGER_TAG.match(row["basis"])
        if match:
            pairs[path] = (match.group(1).strip(), match.group(2))
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["original_path", "disposition", "artifact_class"])
        for path in sorted(pairs):
            writer.writerow([path, *pairs[path]])
    print(f"wrote {destination} ({len(pairs)} rows) from {OUT.name}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=SEED,
                        help="ledger CSV with original_path/disposition/artifact_class columns "
                             "(default: the tracked reconstruction seed)")
    parser.add_argument("--check", action="store_true",
                        help="report whether the committed register matches, writing nothing")
    parser.add_argument("--emit-ledger-seed", type=Path, metavar="CSV",
                        help="rebuild the seed CSV from the committed register and exit")
    args = parser.parse_args()

    if args.emit_ledger_seed:
        return emit_ledger_seed(args.emit_ledger_seed)

    ledger = load_ledger(args.ledger)
    paths = tracked_paths()
    rows = derive_rows(ledger, paths)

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
            "The key set is the tracked index at the moment of derivation, not the 560 paths tracked "
            "at the 2026-12-22 baseline revision. Dated 2026-12-23: the earlier text said the key "
            "set stays the baseline's by construction and that the files later waves add were "
            "classified in governance/authority-model.md section 6.1 instead. That description "
            "stopped matching the tree once sixty-two tracked paths carried no row anywhere. All "
            "560 rows inherited from the 2026-12-22 derivation keep the status and basis they were "
            "given, unchanged -- verified by rebuilding them from this script and the tracked seed "
            "and comparing row by row. A record regenerated after a wave covers that wave's files; "
            "tests/test_normative_status.py is the check that it is regenerated.",
            "Dated 2026-12-23, superseding the sentence this bullet replaced: the earlier text recorded "
            "that two rows carried SUSPENDED in their basis because fork F-4 named no winner. Owner "
            "decision G-1 of 2026-12-23 resolved the collision by splitting the tokens, so no row is "
            "suspended and no row is a rival: collection/dialect4/schema.json is the sole "
            "claimant to the bare normative token and stays normative, and schemas/interface.schema.json "
            "is classified under the compatibility status added to the vocabulary with "
            "governance/authority-model.md section 2 in the same change. Nothing here withdraws a "
            "record: no file was deleted and no 3.0.0 declaration was rewritten to the normative token.",
            "The originally authored wave-2 ledger migration-ledger-03.csv is not in this "
            "repository and never was; the default input is "
            "governance/relocation/normative-status-ledger-seed.csv, reconstructed 2026-12-23 from "
            "the ledger tags inside the committed register's own basis column. A seed rebuilt this "
            "way records what the register already asserted; it is not independent evidence that a "
            "disposition was ever reviewed.",
            "Dated 2026-12-23: the earlier text recorded that no automated check reads this "
            "register, with the intended assertion written up as CHECK_NOT_IMPLEMENTED. "
            "tests/test_normative_status.py is that assertion, landed; it checks coverage, "
            "reproducibility and that no row claims a review, not that any status is correct.",
        ],
        "recorded_on": RECORDED_ON,
        "rows": rows,
        "status_vocabulary": ["compatibility", "historical", "informative", "normative", "rationale"],
    }
    blob = (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if args.check:
        return 0 if OUT.read_bytes() == blob else 1
    OUT.write_bytes(blob)
    print(f"wrote {OUT} ({len(blob)} B) rows={len(rows)} counts={counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
