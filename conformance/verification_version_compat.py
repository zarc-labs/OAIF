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
- a shared-vector fixture revision inventory: every pinned draft vector file
  must declare its expected contract/revision, so a silent version drift in
  the shared fixtures is detected before any cross-language execution.

The harness declares its expectations explicitly; any disagreement between a
probe and the declared support matrix is reported as a compatibility finding.
Review-only: no normative admission, no production qualification.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

OBSERVATION_BASE = {
    "contract": "draft.oaif.observation/1", "major": 1, "minor": 0,
    "producer": "lab.source", "epoch": "boot.1", "sequence": 0,
    "clock_domain": "lab.clock", "timestamp_ms": 100,
    "quality": "local", "status": "unavailable", "unit": "1", "mandatory": [],
}

ENVELOPE_BASE = {
    "contract": "draft.oaif.observation-envelope/1", "revision": "1.0.0",
    "producer": "lab.source", "stream": "propulsion.temp", "quantity": "temperature",
    "build": "lab.build-1", "configuration": "lab.config-1", "epoch": "boot.1",
    "clock_domain": "lab.clock", "sequence": 0,
    "clock": {"quality": "lost"}, "status": "unavailable", "unit": "1",
}

# Explicit declared support matrix (review expectation, not a standard).
OBSERVATION_PROBES = [
    # (probe id, major, minor, expected admission)
    ("supported-major-1-minor-0", 1, 0, True),
    ("unsupported-minor-7-draft-pins-minor-0", 1, 7, False),
    ("unsupported-major-0", 0, 0, False),
    ("unsupported-major-2", 2, 0, False),
    ("invalid-negative-minor", 1, -1, False),
]

ENVELOPE_PROBES = [
    # (probe id, revision, expected admission)
    ("pinned-revision-1.0.0", "1.0.0", True),
    ("patch-drift-1.0.1", "1.0.1", False),
    ("minor-drift-1.1.0", "1.1.0", False),
    ("future-major-2.0.0", "2.0.0", False),
]

NEGOTIATION_PROBES = [
    # (probe id, left, right, expected [status, result])
    ("highest-common-revision",
     {"contract": "draft.x/1", "revisions": [[1, 0], [1, 1], [2, 0]],
      "offered": ["a", "b"], "required": ["a"]},
     {"contract": "draft.x/1", "revisions": [[1, 0], [1, 1]],
      "offered": ["a", "c"], "required": []},
     ["OK", {"revision": [1, 1], "features": ["a"]}]),
    ("no-common-revision",
     {"contract": "draft.x/1", "revisions": [[1, 0]], "offered": ["a"], "required": []},
     {"contract": "draft.x/1", "revisions": [[3, 0]], "offered": ["a"], "required": []},
     ["INCOMPATIBLE", None]),
    ("contract-mismatch",
     {"contract": "draft.x/1", "revisions": [[1, 0]], "offered": ["a"], "required": []},
     {"contract": "draft.y/1", "revisions": [[1, 0]], "offered": ["a"], "required": []},
     ["INCOMPATIBLE", None]),
    ("required-feature-gap",
     {"contract": "draft.x/1", "revisions": [[1, 0]], "offered": ["a"], "required": ["a"]},
     {"contract": "draft.x/1", "revisions": [[1, 0]], "offered": ["b"], "required": []},
     ["INCOMPATIBLE", None]),
    ("invalid-endpoint",
     {"contract": "draft.x/1", "revisions": [], "offered": ["a"], "required": []},
     {"contract": "draft.x/1", "revisions": [[1, 0]], "offered": ["a"], "required": []},
     ["INVALID", None]),
]

# Declared inventory of the pinned shared vector fixtures (review
# expectation): file -> (declared format or contract, declared revision).
FIXTURE_INVENTORY = {
    "draft-binary32-v1.json": ("draft.oaif.binary32-conversion/1", "1.0.0"),
    "draft-common-outcome-model-v1.json": ("oaif.common-outcome-vectors/1", None),
    "draft-dependency-model-v1.json": ("oaif.dependency-vectors/1", None),
    "draft-diagnostic-correlation-v1.json": ("draft.oaif.diagnostic-correlation/1", "1.0.0"),
    "draft-envelope-json-v1.json": ("draft.oaif.envelope-json/1", "1.0.0"),
    "draft-floating-point-model-v1.json": ("oaif.floating-point-vectors/1", None),
    "draft-governed-service-v1.json": ("draft.oaif.governed-service/1", "1.0.0"),
    "draft-negotiated-admission-v1.json": ("draft.oaif.negotiated-admission/1", "1.0.0"),
    "draft-numeric-v1.json": ("draft.oaif.numeric-scaling/1", "1.0.0"),
    "draft-observation-envelope-v1.json": ("draft.oaif.observation-envelope/1", "1.0.0"),
    "draft-observation-v1.json": ("draft.oaif.observation/1", "1.0.0"),
    "draft-physical-quantity-model-v1.json": ("oaif.physical-quantity-vectors/1", None),
    "draft-portable-type-model-v1.json": ("oaif.portable-type-vectors/1", None),
    "draft-resource-measurement-v1.json": ("draft.oaif.resource-measurement/1", "1.0.0"),
    "draft-semantic-integration-v1.json": ("oaif.semantic-integration-vectors/1", None),
    "draft-stateful-v1.json": (None, None),
    "draft-structured-type-model-v2.json": ("oaif.structured-type-vectors/1", None),
}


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
        + fixture_inventory(root)
    findings = [row for row in rows if not row["match"]]
    return {"schema": "oaif.d08-version-compat/1", "status": "REVIEW_ONLY",
            "normative_admission": False, "independent_qualification": "NOT RUN",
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