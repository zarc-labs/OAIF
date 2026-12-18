# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle golden-vector runner: standalone review-only execution of the shared
verification-bundle positive/negative/boundary golden vectors.

The runner is deliberately registry-free (registry wiring is an integration
item) and executes the existing review-only Python evaluators
(conformance.observation, conformance.numeric, conformance.binary32,
conformance.envelope) against every ``test-vectors/d08-golden-*.json``
vector file. It never modifies vectors and never claims normative admission.

Oracle provenance (finding OAIF-C02)
------------------------------------
Every vector file MUST carry a top-level ``oracle_provenance`` block that states
how each expectation was produced. The runner treats that block as a hard
structural requirement: a vector file with no provenance block, with a
derivation outside ``DERIVATIONS``, or whose ``per_case`` map does not cover
exactly its own case ids, makes the whole run fail (not silently pass).

The expectations are still compared against the checked-out implementation, so
``oracle_class`` on every result row is ``SELF_CONFIRMING_SAME_REPO``: passing a
golden vector proves the implementation did not change, NOT that it matches the
specification. Provenance makes that distinction machine-readable instead of
implicit. ``--require-independent`` refuses any case whose expectation was
captured from the implementation or which lacks a recorded independent
sign-off; it is the gate to enable once the corpus has been re-derived from
specification clauses by an author who did not read the implementation first.
"""
import argparse
import collections
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
VECTOR_GLOB = "d08-golden-*.json"
FORMAT = "oaif.d08-golden-vectors/1"
KINDS = ("positive", "negative", "boundary")
PROVENANCE_SCHEMA = "oaif.vector-provenance/1"
DERIVATIONS = ("SPECIFICATION_CLAUSE", "AUTHORITATIVE_REFERENCE",
               "HAND_COMPUTED", "IMPLEMENTATION_CAPTURED")
INDEPENDENT_DERIVATIONS = ("SPECIFICATION_CLAUSE", "AUTHORITATIVE_REFERENCE", "HAND_COMPUTED")
ORACLE_CLASS = "SELF_CONFIRMING_SAME_REPO"
UNRECORDED = "NOT_RECORDED"


def provenance_gate(doc, path):
    """Validate the oracle_provenance block; raise on any structural absence."""
    block = doc.get("oracle_provenance")
    if not isinstance(block, dict):
        raise ValueError(f"golden vector file declares no oracle_provenance: {path}")
    if block.get("schema") != PROVENANCE_SCHEMA:
        raise ValueError(f"unsupported oracle_provenance schema: {path}")
    derivation = block.get("derivation")
    if derivation not in DERIVATIONS:
        raise ValueError(f"oracle_provenance.derivation must be one of {DERIVATIONS}: {path}")
    for field in ("clause", "reference", "author", "date", "independent_signoff"):
        if field not in block:
            raise ValueError(f"oracle_provenance.{field} is required: {path}")
    if not isinstance(block["clause"], list) or not block["clause"]:
        raise ValueError(f"oracle_provenance.clause must cite at least one clause: {path}")
    if block["independent_signoff"] != UNRECORDED and not block["independent_signoff"]:
        raise ValueError(f"oracle_provenance.independent_signoff must be explicit: {path}")
    per_case = block.get("per_case")
    if not isinstance(per_case, dict):
        raise ValueError(f"oracle_provenance.per_case is required: {path}")
    ids = {vector["id"] for vector in doc["vectors"]}
    if set(per_case) != ids:
        raise ValueError(
            f"oracle_provenance.per_case must cover exactly the vector ids: {path} "
            f"(missing={sorted(ids - set(per_case))} unexpected={sorted(set(per_case) - ids)})")
    for case_id, row in per_case.items():
        if not isinstance(row, dict) or row.get("derivation") not in DERIVATIONS:
            raise ValueError(f"per_case[{case_id}].derivation invalid: {path}")
        if not isinstance(row.get("method"), str) or not row["method"].strip():
            raise ValueError(f"per_case[{case_id}].method must state how the expectation "
                             f"was produced: {path}")
    return block


CATEGORY_SCHEMA = "oaif.vector-coverage-category/1"
CATEGORY_FIELDS = ("positive", "negative", "boundary", "version_compat")


def category_gate(doc, path):
    """Validate the declared coverage taxonomy against the cases actually present."""
    block = doc.get("coverage_categories")
    if not isinstance(block, dict):
        raise ValueError(f"golden vector file declares no coverage_categories: {path}")
    if block.get("schema") != CATEGORY_SCHEMA or block.get("case_field") != "kind":
        raise ValueError(f"unsupported coverage_categories declaration: {path}")
    if block.get("declared") != list(KINDS):
        raise ValueError(f"coverage_categories.declared must be {list(KINDS)}: {path}")
    counts = block.get("counts")
    if not isinstance(counts, dict) or any(name not in counts for name in CATEGORY_FIELDS):
        raise ValueError(f"coverage_categories.counts must state {list(CATEGORY_FIELDS)}: {path}")
    actual = collections.Counter(v["kind"] for v in doc["vectors"])
    for name in KINDS:
        if counts[name] != actual[name]:
            raise ValueError(f"coverage_categories.counts.{name}={counts[name]} but "
                             f"{actual[name]} cases of that kind exist: {path}")
    if any(not isinstance(counts[name], int) or counts[name] < 0 for name in CATEGORY_FIELDS):
        raise ValueError(f"coverage_categories.counts must be non-negative integers: {path}")
    return block


def load_vector_file(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT or doc.get("status") != "REVIEW_ONLY":
        raise ValueError(f"unsupported golden vector format: {path}")
    if doc.get("normative_admission") is not False:
        raise ValueError(f"golden vectors must stay non-normative: {path}")
    if not isinstance(doc.get("vectors"), list) or not doc["vectors"]:
        raise ValueError(f"empty golden vector list: {path}")
    identifiers = set()
    for vector in doc["vectors"]:
        if vector.get("kind") not in KINDS:
            raise ValueError(f"unknown vector kind in {path}: {vector.get('id')}")
        if vector.get("id") in identifiers:
            raise ValueError(f"duplicate vector id in {path}: {vector['id']}")
        identifiers.add(vector.get("id"))
        if not isinstance(vector.get("input"), dict):
            raise ValueError(f"vector input must be an object: {path}:{vector.get('id')}")
        if not isinstance(vector.get("expected"), dict):
            raise ValueError(f"vector expectation must be an object: {path}:{vector.get('id')}")
    if not isinstance(doc.get("requirements"), list) or not doc["requirements"]:
        raise ValueError(f"golden vectors must cite requirement ids: {path}")
    provenance_gate(doc, path)
    category_gate(doc, path)
    return doc


def case_derivation(block, case_id):
    """Return (derivation, method) for one case, falling back to the file default."""
    row = block["per_case"][case_id]
    return row["derivation"], row["method"]


def evaluate(doc, require_independent=False):
    """Return one result row per vector without mutating any input."""
    contract = doc["contract"]
    block = doc["oracle_provenance"]
    if contract == "d08.golden.observation/1":
        from conformance.observation import admit
        def check(vector):
            return {"admit": admit(vector["input"])}
    elif contract == "d08.golden.envelope/1":
        from conformance.envelope import admit
        def check(vector):
            return {"admit": admit(vector["input"])}
    elif contract == "d08.golden.numeric/1":
        from conformance.numeric import scale
        def check(vector):
            status, result = scale(**vector["input"])
            return {"status": status, "result": result}
    elif contract == "d08.golden.binary32/1":
        from conformance.binary32 import convert
        def check(vector):
            status, result = convert(vector["input"]["bits"])
            return {"status": status, "result": result}
    else:
        raise ValueError(f"no verification-bundle evaluator registered for contract: {contract}")
    rows = []
    for vector in doc["vectors"]:
        actual = check(vector)
        derivation, method = case_derivation(block, vector["id"])
        independent = (derivation in INDEPENDENT_DERIVATIONS
                       and block["independent_signoff"] != UNRECORDED)
        row = {"id": vector["id"], "kind": vector["kind"],
               "expected": vector["expected"], "actual": actual,
               "pass": actual == vector["expected"],
               "evaluator": doc.get("evaluator"), "oracle_class": ORACLE_CLASS,
               "derivation": derivation, "derivation_method": method,
               "independent_signoff": block["independent_signoff"],
               "independent": independent}
        if require_independent and not independent:
            row["pass"] = False
            row["refused"] = ("oracle not independent: derivation " + derivation
                              + ", independent_signoff " + str(block["independent_signoff"]))
        rows.append(row)
    return rows


def derivation_counts(rows):
    return dict(sorted(collections.Counter(row["derivation"] for row in rows).items()))


def run_all(root=ROOT, require_independent=False):
    paths = sorted(Path(root).glob(f"test-vectors/{VECTOR_GLOB}"))
    if not paths:
        raise ValueError("no verification-bundle golden vector files found")
    files = []
    all_rows = []
    for path in paths:
        doc = load_vector_file(path)
        rows = evaluate(doc, require_independent)
        all_rows.extend(rows)
        failures = [row for row in rows if not row["pass"]]
        files.append({"path": f"test-vectors/{path.name}", "contract": doc["contract"],
                      "domain": doc["domain"], "requirements": doc["requirements"],
                      "evaluator": doc.get("evaluator"),
                      "oracle_derivation": doc["oracle_provenance"]["derivation"],
                      "independent_signoff": doc["oracle_provenance"]["independent_signoff"],
                      "oracle_class": ORACLE_CLASS,
                      "derivations": derivation_counts(rows),
                      "coverage_categories": doc.get("coverage_categories", {}),
                      "vectors": len(rows), "failed": len(failures),
                      "failures": failures})
    total = sum(row["vectors"] for row in files)
    failed = sum(row["failed"] for row in files)
    counts = derivation_counts(all_rows)
    category_counts = {name: sum(row["coverage_categories"].get("counts", {}).get(name, 0)
                                 for row in files) for name in CATEGORY_FIELDS}
    independent = sum(1 for row in all_rows if row["independent"])
    return {"schema": "oaif.d08-golden-report/1", "status": "REVIEW_ONLY",
            "normative_admission": False, "files": files,
            "oracle_class": ORACLE_CLASS,
            "oracle_provenance_required": True,
            "derivation_counts": counts,
            "category_counts": category_counts,
            "mutation_or_fuzz_cases": 0,
            "cases_independent": independent,
            "cases_self_confirming": len(all_rows) - independent,
            "independence_gate": ("REQUIRED" if require_independent else "NOT_REQUIRED"),
            "vectors_total": total, "vectors_failed": failed,
            "status_summary": "PASS" if failed == 0 else "FAIL"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        help="write the deterministic JSON report here")
    parser.add_argument("--require-independent", action="store_true",
                        help="refuse every case whose expectation is implementation-captured "
                             "or lacks a recorded independent sign-off (gate for the "
                             "re-derived corpus; fails while the corpus is captured)")
    args = parser.parse_args(argv)
    report = run_all(require_independent=args.require_independent)
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    for row in report["files"]:
        print(f"{row['path']}: {row['vectors'] - row['failed']}/{row['vectors']} "
              f"golden vectors passed ({row['contract']})")
    print(f"oracle derivation classes: "
          + ", ".join(f"{name}={report['derivation_counts'].get(name, 0)}" for name in DERIVATIONS)
          + f" (total {report['vectors_total']})")
    print(f"independently derived golden cases with recorded sign-off: "
          f"{report['cases_independent']} of {report['vectors_total']} "
          f"(oracle class {ORACLE_CLASS}; gate {report['independence_gate']})")
    print(f"verification-bundle golden vectors passed: {report['vectors_total'] - report['vectors_failed']}"
          f" of {report['vectors_total']}")
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        sys.stdout.write(raw)
    return 0 if report["status_summary"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
