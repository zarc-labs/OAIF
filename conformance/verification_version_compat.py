# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle version-compatibility check harness (standalone, review-only).

Probes how the existing review-only evaluators behave across contract
versions:

- observation major/minor admission matrix (``conformance.observation.admit``)
- envelope exact-revision pinning probes (``conformance.envelope.admit``)
- revision/feature negotiation probes (``conformance.stateful.negotiate``),
  referencing the shared ``test-vectors/draft-stateful-v1.json`` semantics
  without duplicating its vectors
- compatibility endpoint boundary cases derived clause by clause from
  ``idl/version-domain-v1.json`` (OAIF-CL-VDM-001..010)
- version-domain triple cases asserting that the versioning policy model and
  the negotiated-admission revisor now agree on the same domain
- a shared-vector fixture revision inventory: every pinned draft vector file
  must declare its expected contract/revision, so a silent version drift in
  the shared fixtures is detected before any cross-language execution.

Every expectation above lives in ``test-vectors/d08-version-compat-v1.json``,
not in this file. That is deliberate: while the probe matrices were Python
source literals an external implementer could not execute this category at all,
only read it. They remain **review expectations, not a standard** — an external
implementation may choose different matrices, but must then say so rather than
claim conformance to them. The provenance of each family is recorded in that
file's ``oracle_provenance`` block.

Review-only: no normative admission, no production qualification.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "test-vectors/d08-version-compat-v1.json"
VECTORS_RELATIVE = "test-vectors/d08-version-compat-v1.json"

# Loaded once at import. The module exports no expectation of its own; every
# value below is read from the registered vector file, so editing the matrix
# never requires editing Python.
VECTORS_DOC = json.loads(VECTORS.read_text(encoding="utf-8"))

OBSERVATION_BASE = VECTORS_DOC["observation_base"]
ENVELOPE_BASE = VECTORS_DOC["envelope_base"]

OBSERVATION_PROBES = [(row["id"], row["major"], row["minor"], row["expected"])
                      for row in VECTORS_DOC["observation_probes"]]
ENVELOPE_PROBES = [(row["id"], row["revision"], row["expected"])
                   for row in VECTORS_DOC["envelope_probes"]]
NEGOTIATION_PROBES = [(row["id"], row["left"], row["right"], row["expected"])
                      for row in VECTORS_DOC["negotiation_probes"]]
COMPATIBILITY_CASES = VECTORS_DOC["compatibility_boundary_cases"]
VERSION_DOMAIN_CASES = VECTORS_DOC["version_domain_boundary_cases"]
FIXTURE_INVENTORY = {name: (pair[0], pair[1])
                     for name, pair in VECTORS_DOC["fixture_inventory"].items()}
ORACLE_PROVENANCE = VECTORS_DOC["oracle_provenance"]
VERSION_DOMAIN_RECORD = VECTORS_DOC["version_domain"]


def _record(base, **over):
    record = json.loads(json.dumps(base))
    record.update(over)
    return record


def observation_matrix():
    from conformance.observation import admit
    rows = []
    for probe, major, minor, expected in OBSERVATION_PROBES:
        actual = admit(_record(OBSERVATION_BASE, major=major, minor=minor))
        rows.append({"family": "observation", "probe": probe,
                     "version": {"major": major, "minor": minor},
                     "expected": expected, "actual": bool(actual),
                     "match": bool(actual) == expected})
    return rows


def envelope_matrix():
    from conformance.envelope import admit
    rows = []
    for probe, revision, expected in ENVELOPE_PROBES:
        actual = admit(_record(ENVELOPE_BASE, revision=revision))
        rows.append({"family": "envelope", "probe": probe,
                     "version": {"revision": revision},
                     "expected": expected, "actual": bool(actual),
                     "match": bool(actual) == expected})
    return rows


def negotiation_matrix():
    from conformance.stateful import negotiate
    rows = []
    for probe, left, right, expected in NEGOTIATION_PROBES:
        actual = list(negotiate(left, right))
        rows.append({"family": "negotiation", "probe": probe,
                     "version": {"left": left["revisions"], "right": right["revisions"]},
                     "expected": expected, "actual": actual, "match": actual == expected})
    return rows


def compatibility_boundary_matrix():
    """Clause-derived endpoint boundary cases (OAIF-CL-VDM-001..010)."""
    from conformance.stateful import negotiate
    rows = []
    for case in COMPATIBILITY_CASES:
        actual = list(negotiate(case["left"], case["right"]))
        rows.append({"family": "compatibility-boundary", "probe": case["id"],
                     "version": {"left": case["left"].get("revisions"),
                                 "right": case["right"].get("revisions")},
                     "clause": case["clause"],
                     "expected": case["expected"], "actual": actual,
                     "match": actual == case["expected"]})
    return rows


def version_domain_matrix():
    """One version domain, two evaluators: both must reach the same verdict.

    Before OAIF-M04 was fixed the versioning policy model accepted components
    above 65535 while the negotiated-admission revisor rejected them. Each row
    asserts the clause-derived verdict from both, and asserts they agree.
    """
    from conformance.negotiated import revision_key
    from metamodel.versioning_model import parse
    rows = []
    for case in VERSION_DOMAIN_CASES:
        policy = parse(case["revision"])
        pinned = revision_key(case["revision"])
        expected = case["expected"]
        rows.append({"family": "version-domain", "probe": case["id"],
                     "version": {"revision": case["revision"]},
                     "clause": case["clause"],
                     "expected": expected,
                     "actual": [list(policy) if policy else None,
                                list(pinned) if pinned else None],
                     "match": (list(policy) if policy else None) == expected[0]
                              and (list(pinned) if pinned else None) == expected[1]
                              and policy == pinned})
    return rows


def fixture_inventory(root=ROOT):
    rows = []
    directory = Path(root) / "test-vectors"
    found = sorted(p.name for p in directory.glob("draft-*.json"))
    if found != sorted(FIXTURE_INVENTORY):
        rows.append({"family": "fixture-inventory", "probe": "file-set",
                     "version": None, "expected": sorted(FIXTURE_INVENTORY),
                     "actual": found, "match": found == sorted(FIXTURE_INVENTORY)})
    for name, (contract, revision) in sorted(FIXTURE_INVENTORY.items()):
        document = json.loads((directory / name).read_text(encoding="utf-8"))
        declared = [document.get("format") or document.get("contract"),
                    document.get("revision")]
        status = document.get("status")
        rows.append({"family": "fixture-inventory", "probe": name,
                     "version": {"declared": declared, "status": status},
                     "expected": [[contract, revision], "REVIEW_ONLY"],
                     "actual": [declared, status],
                     "match": declared == [contract, revision]
                     and status == "REVIEW_ONLY"})
    return rows


def run_all(root=ROOT):
    rows = observation_matrix() + envelope_matrix() + negotiation_matrix() \
        + compatibility_boundary_matrix() + version_domain_matrix() \
        + fixture_inventory(root)
    findings = [row for row in rows if not row["match"]]
    return {"schema": "oaif.d08-version-compat/1", "status": "REVIEW_ONLY",
            "normative_admission": False,
            "independent_qualification": "NOT RUN",
            "expectation_source": VECTORS_RELATIVE,
            "version_domain": VERSION_DOMAIN_RECORD,
            "oracle_provenance": ORACLE_PROVENANCE,
            "expectation_kind": "REVIEW_EXPECTATION_NOT_A_STANDARD",
            "rows": rows, "probes_total": len(rows), "findings": len(findings),
            "status_summary": "PASS" if not findings else "FAIL"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = run_all()
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    print(f"verification-bundle version-compatibility probes: "
          f"{report['probes_total'] - report['findings']}/{report['probes_total']} "
          f"match the declared support matrix ({report['status_summary']})")
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        sys.stdout.write(raw)
    return 0 if report["status_summary"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())