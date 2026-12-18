# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle golden-vector runner: standalone review-only execution of the shared
verification-bundle positive/negative/boundary golden vectors.

The runner is deliberately registry-free (registry wiring is an integration
item) and executes the existing review-only Python evaluators
(conformance.observation, conformance.numeric, conformance.binary32,
conformance.envelope) against every ``test-vectors/d08-golden-*.json``
vector file. It never modifies vectors and never claims normative admission.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
VECTOR_GLOB = "d08-golden-*.json"
FORMAT = "oaif.d08-golden-vectors/1"
KINDS = ("positive", "negative", "boundary")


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
    return doc


def evaluate(doc):
    """Return one result row per vector without mutating any input."""
    contract = doc["contract"]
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
        rows.append({"id": vector["id"], "kind": vector["kind"],
                     "expected": vector["expected"], "actual": actual,
                     "pass": actual == vector["expected"]})
    return rows


def run_all(root=ROOT):
    paths = sorted(Path(root).glob(f"test-vectors/{VECTOR_GLOB}"))
    if not paths:
        raise ValueError("no verification-bundle golden vector files found")
    files = []
    for path in paths:
        doc = load_vector_file(path)
        rows = evaluate(doc)
        failures = [row for row in rows if not row["pass"]]
        files.append({"path": f"test-vectors/{path.name}", "contract": doc["contract"],
                      "domain": doc["domain"], "requirements": doc["requirements"],
                      "vectors": len(rows), "failed": len(failures),
                      "failures": failures})
    total = sum(row["vectors"] for row in files)
    failed = sum(row["failed"] for row in files)
    return {"schema": "oaif.d08-golden-report/1", "status": "REVIEW_ONLY",
            "normative_admission": False, "files": files,
            "vectors_total": total, "vectors_failed": failed,
            "status_summary": "PASS" if failed == 0 else "FAIL"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        help="write the deterministic JSON report here")
    args = parser.parse_args(argv)
    report = run_all()
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    for row in report["files"]:
        print(f"{row['path']}: {row['vectors'] - row['failed']}/{row['vectors']} "
              f"golden vectors passed ({row['contract']})")
    print(f"verification-bundle golden vectors passed: {report['vectors_total'] - report['vectors_failed']}"
          f" of {report['vectors_total']}")
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        sys.stdout.write(raw)
    return 0 if report["status_summary"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())