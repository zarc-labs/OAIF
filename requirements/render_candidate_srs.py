# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Render the review-only SRS from candidate records and alignment."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "requirements/draft-increment-01"


def render(data, alignment):
    rows = {r["requirement"]: r for r in alignment["rows"]}
    lines = [
        "# OAIF System Requirements Specification — candidate review edition",
        "",
        "**DRAFT — NOT APPROVED OR FROZEN.** No normative admission, production qualification or release authorization.",
        "",
        "Generated from candidates.json and alignment.json. Needs, clauses, prerequisites and release allocations are provisional. All evidence is unverified.",
        "",
        f"Candidate requirements: {len(data['records'])}. Decision references: {len(data['decision_trace'])}.",
        "",
    ]
    for clause in alignment["clauses"]:
        lines += [f"## {clause['id']} — {clause['title']}", ""]
        for r in data["records"]:
            a = rows[r["id"]]
            if a["clause"] != clause["id"]:
                continue
            lines += [
                f"### {r['id']} — {r['title']}", "",
                r["statement"], "",
                f"- Applicability: {r['applicability']}",
                f"- Target: {r['target']}",
                "- Decisions: " + ", ".join(r["decisions"]),
                "- Candidate needs: " + ", ".join(a["needs"]),
                "- Proposed design prerequisites: " + (", ".join(a["proposed_design_prerequisites"]) or "none identified"),
                f"- Acceptance: {r['acceptance']}",
                f"- Verification method: {r['method']}",
                f"- Evidence: {r['evidence']}", "",
            ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads((BASE / "candidates.json").read_text(encoding="utf-8"))
    alignment = json.loads((BASE / "alignment.json").read_text(encoding="utf-8"))
    output = BASE / "OAIF-SRS-draft.md"
    content = render(data, alignment).encode("utf-8")
    if args.check:
        return 0 if output.read_bytes() == content else 1
    output.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
