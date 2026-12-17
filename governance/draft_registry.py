# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Common validation for the review registry, fixtures and package inventory."""
import json
import re

REGISTRY = "registry/draft-interfaces.json"
ID = re.compile(r"draft\.oaif\.[a-z][a-z0-9-]*/[1-9][0-9]*")
REVISION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
PATH = re.compile(r"(?:specifications|schemas|test-vectors|idl)/[A-Za-z0-9][A-Za-z0-9._-]*")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON member")
        result[key] = value
    return result


def load(raw):
    value = json.loads(raw, object_pairs_hook=object_pairs)
    require(isinstance(value, dict), "expected JSON object")
    return value


def inventory(read):
    raw = read(REGISTRY)
    registry = load(raw)
    require(registry.get("schema") == "oaif.draft-interface-registry/1"
            and registry.get("status") == "REVIEW_ONLY"
            and registry.get("normative_admission") is False, "unsupported review registry")
    entries = registry.get("entries")
    require(isinstance(entries, list) and bool(entries), "empty registry")
    identities, files, coverage = set(), {REGISTRY: raw}, {}
    for entry in entries:
        require(isinstance(entry, dict), "invalid draft entry")
        identifier, revision = entry.get("id"), entry.get("revision")
        require(isinstance(identifier, str) and ID.fullmatch(identifier)
                and isinstance(revision, str) and REVISION.fullmatch(revision)
                and identifier not in identities
                and entry.get("status") == "DRAFT" and entry.get("rights_clearance") == "NOT_RECORDED",
                "invalid or duplicate draft identity")
        identities.add(identifier)
        for field in ("specification", "vectors", "schema", "idl"):
            if field in ("schema", "idl") and field not in entry:
                continue
            name = entry.get(field)
            prefix = {"specification":"specifications/", "vectors":"test-vectors/", "schema":"schemas/", "idl":"idl/"}[field]
            require(isinstance(name, str) and PATH.fullmatch(name) and name.startswith(prefix),
                    "invalid or absent review path")
            if name not in files:
                files[name] = read(name)
            require(bool(files[name]), "empty review file")
        fixture = load(files[entry["vectors"]])
        require(fixture.get("status") == "REVIEW_ONLY", "invalid fixture status")
        if "vector_section" in entry:
            section = entry["vector_section"]
            require(isinstance(section, str) and fixture.get("section_identities", {}).get(section)
                    == {"contract": identifier, "revision": revision}, "fixture section identity mismatch")
            vectors = fixture.get(section)
        else:
            require(fixture.get("contract") == identifier and fixture.get("revision") == revision,
                    "fixture identity mismatch")
            vectors = fixture.get("vectors")
        require(isinstance(vectors, list) and bool(vectors)
                and all(isinstance(v, dict) and isinstance(v.get("id"), str) and v["id"] for v in vectors),
                "invalid review vectors")
        require(len({v["id"] for v in vectors}) == len(vectors), "duplicate vector identity")
        checks = entry.get("review_checks")
        require(isinstance(checks, list) and bool(checks)
                and all(isinstance(c, str) and c for c in checks) and len(set(checks)) == len(checks),
                "missing or duplicate review checks")
        coverage[identifier] = {"revision": revision, "vectors": [v["id"] for v in vectors],
                                "checks": checks, "independent_review": "NOT RUN"}
    return files, coverage
