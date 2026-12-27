"""Declarative wire-binding catalog checks."""
from .contract import data_path, digest, fail, load, structural, validate
from .profile_registry import ALL_PROFILES, PROFILE_GROUPS, PROFILE_VERSION, WIRE_PROFILES

NOT_ASSESSED_BY_REFERENCE_TOOL = "NOT_ASSESSED_BY_REFERENCE_TOOL"


def entries() -> list[dict]:
    catalog = load(data_path("bindings/catalog.json"))
    structural(catalog, "binding-catalog.schema.json")
    rows = catalog["entries"]
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        fail("catalog", "duplicate technology ID")
    executable = [row for row in rows if row["state"] == "EXECUTABLE_SLICE"]
    if {row["profile"] for row in executable} != set(ALL_PROFILES):
        fail("catalog", "wire profile registry mismatch")
    if any(row["profile_version"] != PROFILE_VERSION or row["exercise_kind"] != "WIRE"
           for row in executable):
        fail("catalog", "wire profile version or exercise category mismatch")
    if any(row["state"] != "EXECUTABLE_SLICE" for row in rows):
        fail("catalog", "only shipped declarative wire mappings may appear in this catalog")
    return rows


def summary(include_remaining: bool = False) -> dict:
    rows = entries()
    result = {
        "catalog_entries": len(rows),
        "executable_slices": len(rows),
        "wire_slices": len(WIRE_PROFILES),
        "model_slices": 0,
        "native_slices": 0,
        "planned_not_tested": 0,
        "fully_qualified": 0,
        "completion": "DECLARATIVE_ONLY",
        "qualification": "NOT_ASSESSED_BY_REFERENCE_TOOL",
        "external_qualification": "NOT_CLAIMED",
    }
    if include_remaining:
        result["remaining"] = []
    return result
