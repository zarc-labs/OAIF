# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only exact-revision composition; no implicit feature enablement.

Version domain: OAIF-CL-VDM-001/002/004 in ``idl/version-domain-v1.json`` — an
unsigned 0..65535 component, at most five digits, no leading zero; malformed
input is rejected with no coercion.
"""
import re

MAX_COMPONENT = 65535
MAX_COMPONENT_DIGITS = 5
REVISION_TRIPLE = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")


def token(value):
    return type(value) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", value) is not None


def revision(value):
    return (type(value) is str
            and REVISION_TRIPLE.fullmatch(value) is not None
            and all(int(part) <= MAX_COMPONENT for part in value.split(".")))


def fields(value, expected):
    return type(value) is dict and set(value) == set(expected)


def unique_tokens(value):
    return type(value) is list and all(token(x) for x in value) and len(set(value)) == len(value)


def pair(value):
    return fields(value, ("id", "revision")) and token(value["id"]) and revision(value["revision"])


def ref(value):
    return value["id"] + "@" + value["revision"]


def pair_list(value):
    return (type(value) is list and all(pair(x) for x in value)
            and len({ref(x) for x in value}) == len(value))


def acyclic(graph):
    # Iterative topological validation also handles long, acyclic chains.
    remaining = {node: set(edges) for node, edges in graph.items()}
    if any(not edges <= graph.keys() for edges in remaining.values()):
        raise ValueError("missing reference")
    while remaining:
        roots = {node for node, edges in remaining.items() if not edges}
        if not roots:
            raise ValueError("cycle")
        remaining = {node: edges - roots for node, edges in remaining.items() if node not in roots}


def validate_registry(rows):
    if type(rows) is not list or not rows:
        raise ValueError("registry")
    registry = {}
    for item in rows:
        if (type(item) is not dict or not token(item.get("id")) or not revision(item.get("revision"))
                or ref(item) in registry or not pair_list(item.get("dependencies"))
                or not pair_list(item.get("excludes")) or type(item.get("features")) is not list):
            raise ValueError("descriptor")
        features = item["features"]
        if (not all(fields(f, ("id", "requires")) and token(f["id"])
                    and unique_tokens(f["requires"]) for f in features)
                or len({f["id"] for f in features}) != len(features)):
            raise ValueError("feature descriptor")
        registry[ref(item)] = item
    acyclic({key: [ref(d) for d in item["dependencies"]] for key, item in registry.items()})
    for key, item in registry.items():
        if any(ref(x) not in registry or ref(x) == key for x in item["excludes"]):
            raise ValueError("invalid exclusion")
        acyclic({f["id"]: f["requires"] for f in item["features"]})
    return registry


def compose(rows, selection):
    try:
        registry = validate_registry(rows)
    except ValueError:
        return {"status": "INVALID_REGISTRY"}
    if (type(selection) is not list or not selection
            or not all(fields(s, ("id", "revision", "features")) and token(s["id"])
                       and revision(s["revision"]) and unique_tokens(s["features"]) for s in selection)
            or len({s["id"] for s in selection}) != len(selection)):
        return {"status": "INVALID_SELECTION"}
    selected = {s["id"]: s for s in selection}
    ordered = sorted(selection, key=lambda s: s["id"])
    for item in ordered:
        key = ref(item)
        profile = registry.get(key)
        if profile is None:
            return {"status": "UNKNOWN_REVISION", "profile": key}
        feature_map = {f["id"]: f["requires"] for f in profile["features"]}
        for feature in sorted(item["features"]):
            if feature not in feature_map:
                return {"status": "UNKNOWN_FEATURE", "profile": key, "feature": feature}
            for dependency in sorted(feature_map[feature]):
                if dependency not in item["features"]:
                    return {"status": "MISSING_FEATURE_DEPENDENCY", "profile": key,
                            "feature": feature, "dependency": dependency}
        for dependency in sorted(profile["dependencies"], key=ref):
            found = selected.get(dependency["id"])
            if found is None:
                return {"status": "MISSING_DEPENDENCY", "profile": key, "dependency": ref(dependency)}
            if found["revision"] != dependency["revision"]:
                return {"status": "INCOMPATIBLE_DEPENDENCY", "profile": key, "dependency": ref(dependency)}
        for exclusion in profile["excludes"]:
            if selected.get(exclusion["id"], {}).get("revision") == exclusion["revision"]:
                return {"status": "INCOMPATIBLE_COMBINATION", "profile": key, "conflict": ref(exclusion)}
    return {"status": "OK", "selected": [
        {"id": s["id"], "revision": s["revision"], "features": sorted(s["features"])} for s in ordered]}
