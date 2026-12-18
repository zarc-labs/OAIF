# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural review checks, not normative admission or semantic conformance."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/review-01"
STATES = {"REFERENCED", "NOT_APPLICABLE", "OPEN"}
ATTRIBUTES = frozenset(["purpose","scope","authority","applicability","capabilities","inputs","outputs","types","quantities","preconditions","postconditions","invariants","lifecycle","outcomes","recovery","timing","determinism","resources","concurrency","ownership","security","safety","compatibility","extensions","representations","bindings","dependencies","traceability","conformance","evidence","provenance_rights","limitations"])
INTEGER = re.compile(r"(?:0|-?[1-9][0-9]*)")
REVISION = re.compile(r"[a-f0-9]{40}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)


def validate(model, coverage, registry, candidates):
    require(model["status"] == "REVIEW_ONLY" and model["normative_admission"] is False,
            "review scope only")
    fields = model["required_attributes"]
    require(len(fields) == len(ATTRIBUTES) and set(fields) == ATTRIBUTES, "attribute definition")
    registered = {(r["id"], r["revision"]): r for r in registry["entries"]}
    requirements = {r["id"] for r in candidates["records"]}
    seen = set()
    for row in model["contracts"]:
        key = row["id"], row["revision"]
        require(key in registered and key not in seen, "contract identity")
        seen.add(key)
        require(row["status"] == "REVIEW_ONLY", "contract scope")
        require(row["source_commit"] == model["source_commit"], "source revision")
        # ``source_commit`` is the revision the review series was opened against and is
        # never rewritten. ``evidence_commit`` is the revision the sources cited by this
        # row were actually inspected at, so a row added after the series base pin cannot
        # silently claim inspection at a revision that did not yet contain its sources.
        evidence = row.get("evidence_commit")
        require(isinstance(evidence, str) and REVISION.fullmatch(evidence),
                "missing evidence revision")
        require((ROOT / row["specification"]).is_file(), "absent specification")
        require(row["specification"] == registered[key]["specification"], "source specification")
        require(bool(row["requirements"]) and set(row["requirements"]) <= requirements,
                "candidate trace")
        require(set(row["attributes"]) == ATTRIBUTES, "attribute coverage")
        for value in row["attributes"].values():
            require(set(value) == {"state", "detail"}, "attribute shape")
            require(value["state"] in STATES, "attribute state")
            require(isinstance(value["detail"], str) and bool(value["detail"].strip()),
                    "missing rationale")
        require(row["attributes"]["provenance_rights"]["state"] == "OPEN",
                "rights not established in examples")
    covered = set()
    require(coverage["status"] == "REVIEW_ONLY" and
            coverage["source_commit"] == model["source_commit"], "coverage scope")
    for row in coverage["entries"]:
        key = row["id"], row["revision"]
        require(key in registered and key not in covered, "coverage identity")
        covered.add(key)
        expected = "WORKED_METADATA_EXAMPLE" if key in seen else "MAPPING_PENDING"
        require(row["disposition"] == expected, "coverage disposition")
        require(row["rights"] == registered[key]["rights_clearance"], "rights mismatch")
        require((ROOT / row["specification"]).is_file(), "absent coverage specification")
        require(row["specification"] == registered[key]["specification"], "coverage source")
    require(covered == set(registered), "registry coverage missing")


def exact_int(value):
    require(isinstance(value, str) and INTEGER.fullmatch(value), "invalid exact integer")
    return int(value)


def ratio(value):
    numerator = exact_int(value["numerator"])
    denominator = exact_int(value["denominator"])
    require(numerator > 0 and denominator > 0, "positive scale required")


def validate_types(model):
    require(model["status"] == "REVIEW_ONLY", "type scope")
    types = {r["id"]: r for r in model["types"]}
    units = {r["id"]: r for r in model["units"]}
    require(len(types) == len(model["types"]) and len(units) == len(model["units"]),
            "duplicate type or unit")
    for row in types.values():
        kind = row["kind"]
        if kind == "integer":
            require(exact_int(row["lower"]) <= exact_int(row["upper"]), "reversed bounds")
            require(row["boolean_allowed"] is False, "boolean is not integer")
        elif kind == "scaled_integer":
            require(types.get(row["storage_type"], {}).get("kind") == "integer",
                    "missing integer storage")
            ratio(row["scale"])
        elif kind == "enumeration":
            members = row["members"]
            require(bool(members) and len(set(members)) == len(members), "enum members")
        else:
            raise ValueError("unknown example type kind")
    for row in units.values():
        ratio(row["scale"])
    for row in model["quantities"]:
        require(row["value_type"] in types, "unknown quantity type")
        value_unit = units[row["value_unit"]]
        declared_unit = units[row["declared_unit"]]
        require(value_unit["dimension"] == declared_unit["dimension"], "dimension mismatch")
    variants = model["clock_variants"]
    require(len(variants) == 4 and {r["quality"]: set(r["required"]) for r in variants} == {
        "synchronized": {"timestamp_ms", "uncertainty_us"},
        "holdover": {"timestamp_ms", "uncertainty_us"},
        "local": {"timestamp_ms"}, "lost": set()}, "clock variant mismatch")


def main():
    validate(read(BASE / "contracts.json"), read(BASE / "coverage.json"),
             read(ROOT / "registry/draft-interfaces.json"),
             read(ROOT / "requirements/draft-increment-01/candidates.json"))
    validate_types(read(BASE / "types.json"))
    print("Review metadata structure validated; normative admission remains false.")


if __name__ == "__main__":
    main()
