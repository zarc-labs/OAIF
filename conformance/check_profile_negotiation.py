"""Review-only conformance check for the negotiated-admission profile negotiation model.

Runs every negotiated-admission vector (negotiation, selection, composition, resource) through
the Python metamodel, requires each outcome to match the expected projection,
verifies input immutability and structured refusals, and rejects mutated
catalogs. Prints a canonical JSON summary; exits non-zero on any failure.
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from metamodel.profile_declaration_model import (  # noqa: E402
    DIMENSIONS, REFUSAL_STATUSES, compose, negotiate, select_capabilities,
)

VECTORS = "d06-negotiation-vectors-v1.json"
RESOURCE_VECTORS = "d06-resource-requirement-vectors-v1.json"
CATALOG = "d06-abstract-catalog-v1.json"


def read(name):
    return json.loads((ROOT / "test-vectors" / name).read_text(encoding="utf-8"))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def require(condition, message):
    """Raise explicitly so validation also holds under ``python -O``."""
    if not condition:
        raise ValueError(message)


def check_outcome(result, expected, vector_id, expect_matrix=False):
    require(isinstance(result, dict), vector_id + ": not a structured outcome")
    status = result.get("status")
    require(isinstance(status, str) and status, vector_id + ": missing status")
    require(status == expected["status"], vector_id + ": status " + status)
    if status == "OK" and expect_matrix:
        require("matrix" in result, vector_id + ": missing matrix")
        require(set(result["matrix"]) == set(DIMENSIONS), vector_id + ": matrix dimensions")
        require(all(v in ("COMPATIBLE", "INCOMPATIBLE") for v in result["matrix"].values()),
                vector_id + ": matrix verdicts")
        require(all(v == "COMPATIBLE" for v in result["matrix"].values()),
                vector_id + ": OK with incompatible dimension")
    elif "matrix" in result:
        require(set(result["matrix"]) == set(DIMENSIONS), vector_id + ": matrix dimensions")
        require(all(v in ("COMPATIBLE", "INCOMPATIBLE") for v in result["matrix"].values()),
                vector_id + ": matrix verdicts")
        if status != "OK":
            require(any(v == "INCOMPATIBLE" for v in result["matrix"].values()),
                    vector_id + ": refusal without incompatible dimension")
    if status == "OK":
        require(set(expected) <= set(result), vector_id + ": missing result keys")
    else:
        require(status in REFUSAL_STATUSES, vector_id + ": unknown refusal status")
        details = result.get("details")
        require(isinstance(details, dict) and details, vector_id + ": empty refusal details")
    require(set(expected) <= set(result), vector_id + ": missing result keys")
    projected = {key: result[key] for key in expected}
    require(canonical(projected) == canonical(expected),
            vector_id + ": outcome " + canonical(projected) + " != " + canonical(expected))


def run_vector(run, inputs, expected, vector_id, expect_matrix=False):
    before = canonical(inputs)
    result = run()
    require(canonical(inputs) == before, vector_id + ": input mutated")
    check_outcome(result, expected, vector_id, expect_matrix)
    return result


def invalid_catalog_mutations(catalog):
    mutations = {
        "normative-admission": lambda d: d.update(normative_admission=True),
        "approved-status": lambda d: d.update(status="APPROVED"),
        "wrong-format": lambda d: d.update(format="other"),
        "empty-profiles": lambda d: d.update(profiles=[]),
        "duplicate-profile": lambda d: d["profiles"].append(copy.deepcopy(d["profiles"][0])),
        "self-requiring-capability": lambda d: d["profiles"][0]["capabilities"][0]
            .update(requires=[d["profiles"][0]["capabilities"][0]["id"]]),
        "zero-resource-amount": lambda d: d["profiles"][0]["capabilities"][0]
            ["resources"][0].update(amount=0),
        "self-dependency": lambda d: d["profiles"][1]["depends"].append(
            {"id": d["profiles"][1]["id"], "revision": d["profiles"][1]["revision"]}),
        "unknown-dependency": lambda d: d["profiles"][0]["depends"].append(
            {"id": "missing.profile", "revision": "1.0.0"}),
        "unknown-exclusion": lambda d: d["profiles"][0]["excludes"].append(
            {"id": "missing.profile", "revision": "1.0.0"}),
        "duplicate-capability": lambda d: d["profiles"][0]["capabilities"].append(
            copy.deepcopy(d["profiles"][0]["capabilities"][0])),
        "empty-representations": lambda d: d["profiles"][0]["capabilities"][0]
            .update(representations=[]),
        "depends-cycle": lambda d: (
            d["profiles"][0].update(depends=[{"id": "beta.controller", "revision": "2.1.0"}]),
            d["profiles"][1].update(depends=[{"id": "alpha.telemetry", "revision": "1.0.0"}]),
        ),
    }
    return [(name, mutate) for name, mutate in mutations.items()]


def run():
    catalog = read(CATALOG)
    negotiation = read(VECTORS)
    resources = read(RESOURCE_VECTORS)
    for document, fmt in ((negotiation, "oaif.d06-negotiation-vectors/1"),
                          (resources, "oaif.d06-resource-vectors/1")):
        require(document["format"] == fmt, "vector format")
        require(document["status"] == "REVIEW_ONLY", "vector status")
        require(document["normative_admission"] is False, "vector admission")
    ids = [v["id"] for v in negotiation["negotiation_vectors"]]
    ids += [v["id"] for v in negotiation["selection_vectors"]]
    ids += [v["id"] for v in negotiation["composition_vectors"]]
    ids += [v["id"] for v in resources["vectors"]]
    require(len(ids) == len(set(ids)), "duplicate vector ids")

    negotiation_count = selection_count = composition_count = resource_count = 0
    refusals = 0
    for vector in negotiation["negotiation_vectors"]:
        provider = copy.deepcopy(vector["provider"])
        consumer = copy.deepcopy(vector["consumer"])
        run_vector(lambda: negotiate(catalog, provider, consumer),
                   {"provider": provider, "consumer": consumer},
                   vector["expected"], vector["id"], expect_matrix=True)
        negotiation_count += 1
    for vector in negotiation["selection_vectors"]:
        profile = copy.deepcopy(vector["profile"])
        requested = copy.deepcopy(vector["requested"])
        run_vector(lambda: select_capabilities(catalog, profile, requested),
                   {"profile": profile, "requested": requested},
                   vector["expected"], vector["id"])
        selection_count += 1
    for vector in negotiation["composition_vectors"]:
        refs = copy.deepcopy(vector["refs"])
        run_vector(lambda: compose(catalog, refs), {"refs": refs},
                   vector["expected"], vector["id"])
        composition_count += 1
    for vector in resources["vectors"]:
        provider = copy.deepcopy(vector["provider"])
        consumer = copy.deepcopy(vector["consumer"])
        run_vector(lambda: negotiate(catalog, provider, consumer),
                   {"provider": provider, "consumer": consumer},
                   vector["expected"], vector["id"], expect_matrix=True)
        resource_count += 1
    for vector in (negotiation["negotiation_vectors"] + resources["vectors"]):
        if vector["expected"]["status"] != "OK":
            refusals += 1
    for vector in (negotiation["selection_vectors"] + negotiation["composition_vectors"]):
        if vector["expected"]["status"] != "OK":
            refusals += 1

    valid_provider = {"profile": {"id": "alpha.telemetry", "revision": "1.0.0"},
                      "offers": ["sampling"]}
    valid_consumer = {"profile": {"id": "beta.controller", "revision": "2.1.0"},
                      "needs": [{"id": "sampling"}],
                      "representations": ["parsed-json"],
                      "budget": {"memory_bytes": 8192}}
    invalid_catalogs = 0
    for name, mutate in invalid_catalog_mutations(catalog):
        broken = copy.deepcopy(catalog)
        mutate(broken)
        for outcome in (negotiate(broken, valid_provider, valid_consumer),
                        select_capabilities(broken, valid_provider["profile"], ["sampling"]),
                        compose(broken, [valid_provider["profile"]])):
            require(outcome["status"] == "INVALID_CATALOG", "bad catalog " + name)
            require(isinstance(outcome.get("details"), dict) and outcome["details"],
                    "bad catalog details " + name)
            invalid_catalogs += 1
    invalid_endpoints = 0
    bad_endpoints = [
        {"profile": {"id": "alpha.telemetry"}, "offers": ["sampling"]},
        {"profile": {"id": "alpha.telemetry", "revision": "1.0.0"}, "offers": []},
        {"profile": {"id": "alpha.telemetry", "revision": "1.0.0"},
         "offers": ["sampling"], "extra": 1},
    ]
    bad_consumers = [
        {"profile": {"id": "beta.controller", "revision": "2.1.0"},
         "needs": [{"id": "sampling"}, {"id": "sampling"}],
         "representations": ["parsed-json"], "budget": {}},
        {"profile": {"id": "beta.controller", "revision": "2.1.0"},
         "needs": [{"id": "sampling", "version": "01.2.3"}],
         "representations": ["parsed-json"], "budget": {}},
        {"profile": {"id": "beta.controller", "revision": "2.1.0"},
         "needs": [{"id": "sampling"}], "representations": [], "budget": {}},
        {"profile": {"id": "beta.controller", "revision": "2.1.0"},
         "needs": [{"id": "sampling"}], "representations": ["parsed-json"],
         "budget": {"memory_bytes": -1}},
    ]
    for endpoint in bad_endpoints:
        require(negotiate(catalog, endpoint, valid_consumer)["status"] == "INVALID_ENDPOINT",
                "bad provider endpoint")
        invalid_endpoints += 1
    for endpoint in bad_consumers:
        require(negotiate(catalog, valid_provider, endpoint)["status"] == "INVALID_ENDPOINT",
                "bad consumer endpoint")
        invalid_endpoints += 1
    return {
        "composition_vectors": composition_count,
        "format": "oaif.d06-negotiation-check/1",
        "invalid_catalogs": invalid_catalogs,
        "invalid_endpoints": invalid_endpoints,
        "negotiation_vectors": negotiation_count,
        "normative_admission": False,
        "refusal_outcomes": refusals,
        "resource_vectors": resource_count,
        "selection_vectors": selection_count,
        "status": "PASS",
    }


if __name__ == "__main__":
    print(canonical(run()))