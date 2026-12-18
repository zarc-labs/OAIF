"""Offline composition review. No discovery, allocation, or runtime admission."""
from .contract import check_tree, structural, validate, digest, fail

def validate_composition(composition: dict, contracts: list[dict]) -> dict:
    check_tree(composition)
    structural(composition, "composition.schema.json")
    pins = composition["contracts"]
    components = composition["components"]
    identities = [(p["id"], p["version"], p["sha256"]) for p in pins.values()]
    if len(set(identities)) != len(identities):
        fail("contracts", "exact contract may have only one alias")
    if len({(i,v) for i,v,_ in identities}) != len(identities):
        fail("contracts", "same ID and version cannot identify conflicting digests")
    if len(contracts) > 128:
        fail("contracts", "too many supplied contracts")
    supplied = set()
    for doc in contracts:
        validate(doc)
        identity = doc["id"], doc["version"], digest(doc)
        if identity in supplied:
            fail("contracts", "duplicate supplied contract")
        supplied.add(identity)
    if supplied != set(identities):
        fail("contracts", "supply exactly the documents matching all pinned contracts")
    used = set()
    required = set()
    for name, component in components.items():
        roles = set(component["provides"]) | set(component["requires"])
        if not roles or not roles <= pins.keys():
            fail(f"components.{name}", "component needs at least one known contract role")
        used.update(roles)
        required.update((name, alias) for alias in component["requires"])
    if used != pins.keys():
        fail("contracts", "every pinned contract must have a component role")
    resolved = set()
    for edge in composition["connections"]:
        p,c,a = edge["provider"],edge["consumer"],edge["contract"]
        if p not in components or c not in components or a not in pins:
            fail("connections", "unknown component or contract alias")
        if a not in components[p]["provides"] or a not in components[c]["requires"]:
            fail("connections", "connection must match provider and consumer roles")
        resolved.add((c,a))
    missing = [{"consumer":c,"contract":a} for c,a in sorted(required-resolved)]
    return {"status": "REQUIRED_CONNECTION_BLOCKED" if missing else "VALID_REVIEW_GRAPH",
            "unresolved": missing, "sha256": digest(composition),
            "runtime_conformance": "NOT_ASSESSED",
            "deployment_eligibility": "NOT_ASSESSED"}
