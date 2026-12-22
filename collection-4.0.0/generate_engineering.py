"""Generate the OAIF 4.0.0 identifier-syntax vocabulary and the engineering-document
field-level mapping from the measured source schemas.

Requires an explicit checkout of the source schemas; refuses without one. This is a
non-portable authoring tool: the committed artifacts are the deliverables.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIALECT = HERE / "dialect4"
MEASURED_AT = "2026-12-22"
SCHEMA_DIR = Path("interfaces/schemas/local-engineering")
STUDIO_DIR = Path("contracts/zarc-interfaces/local-engineering")

# Generous per-part caps: the classes declare SHAPE, not length. The representational
# length ceiling lives on the text type that references them, so narrowing is declared
# once instead of being baked into every class.
LONG = 1024

ALPHABETS = {
    "upper_alnum_dash": [["A", "Z"], ["0", "9"], ["-", "-"]],
    "upper_alnum_us_dash": [["A", "Z"], ["0", "9"], ["_", "_"], ["-", "-"]],
    "digit": [["0", "9"]],
    "lower_hex": [["0", "9"], ["a", "f"]],
    "lower": [["a", "z"]],
    "snake_body": [["a", "z"], ["0", "9"], ["_", "_"]],
    "kebab_body": [["a", "z"], ["0", "9"], ["-", "-"]],
    "lower_kebab": [["a", "z"], ["-", "-"]],
    "path_segment": [["A", "Z"], ["a", "z"], ["0", "9"], [".", "."], ["_", "_"], ["-", "-"]],
}


def prefixed(literal, alphabet="upper_alnum_dash", minimum=1, maximum=LONG):
    return {"parts": [{"literal": literal}, {"alphabet": alphabet, "min": minimum, "max": maximum}]}


CLASSES = {
    "workspace_id": prefixed("WS-"),
    "configuration_id": prefixed("CFG-"),
    "item_id": prefixed("ITM-"),
    "supplier_id": prefixed("SUP-"),
    "evidence_id": prefixed("EVD-"),
    "fact_id": prefixed("FACT-"),
    "zarc_issue_reference": prefixed("ZARC-"),
    "change_id": prefixed("CR-"),
    "declaration_id": prefixed("CD-"),
    "deviation_id": prefixed("DEV-"),
    "design_id": prefixed("DES-"),
    "package_id": prefixed("PKG-"),
    "decision_id": prefixed("DEC-"),
    "inventory_id": prefixed("INV-"),
    "need_id": prefixed("NEED-"),
    "requirement_id": prefixed("REQ-"),
    "verification_id": prefixed("VER-"),
    "artifact_id": prefixed("ART-", "upper_alnum_us_dash"),
    "component_id": prefixed("CMP-", "digit", 3, 3),
    "interface_id": prefixed("INT-", "digit", 3, 3),
    "sha256_digest": {"parts": [{"alphabet": "lower_hex", "min": 64, "max": 64}]},
    "attribute_name": {"parts": [{"alphabet": "lower", "min": 1, "max": 1},
                                 {"alphabet": "snake_body", "min": 0, "max": LONG - 1}]},
    "role_name": {"parts": [{"alphabet": "lower", "min": 1, "max": 1},
                            {"alphabet": "kebab_body", "min": 0, "max": LONG - 1}]},
    "dependency_reference": {"parts": [{"alphabet": "upper_alnum_dash", "min": 1, "max": LONG - 2},
                                       {"literal": "."},
                                       {"alphabet": "lower", "min": 1, "max": 1},
                                       {"alphabet": "snake_body", "min": 0, "max": LONG - 2}]},
    "workspace_path": {"parts": [{"segmented": {"alphabet": "path_segment", "min": 1, "max": LONG,
                                                "separator": "/", "count_min": 1, "count_max": 64}}]},
    "schema_reference": {"parts": [{"literal": "zarc."},
                                   {"alphabet": "lower_kebab", "min": 1, "max": LONG - 30},
                                   {"literal": "/"},
                                   {"alphabet": "digit", "min": 1, "max": 10},
                                   {"literal": "."},
                                   {"alphabet": "digit", "min": 1, "max": 10},
                                   {"literal": "."},
                                   {"alphabet": "digit", "min": 1, "max": 10}]},
}

PATTERN_TO_CLASS = {
    "^WS-[A-Z0-9-]+$": "workspace_id",
    "^CFG-[A-Z0-9-]+$": "configuration_id",
    "^ITM-[A-Z0-9-]+$": "item_id",
    "^SUP-[A-Z0-9-]+$": "supplier_id",
    "^EVD-[A-Z0-9-]+$": "evidence_id",
    "^FACT-[A-Z0-9-]+$": "fact_id",
    "^ZARC-[A-Z0-9-]+$": "zarc_issue_reference",
    "^CR-[A-Z0-9-]+$": "change_id",
    "^CD-[A-Z0-9-]+$": "declaration_id",
    "^DEV-[A-Z0-9-]+$": "deviation_id",
    "^DES-[A-Z0-9-]+$": "design_id",
    "^PKG-[A-Z0-9-]+$": "package_id",
    "^DEC-[A-Z0-9-]+$": "decision_id",
    "^INV-[A-Z0-9-]+$": "inventory_id",
    "^NEED-[A-Z0-9-]+$": "need_id",
    "^REQ-[A-Z0-9-]+$": "requirement_id",
    "^VER-[A-Z0-9-]+$": "verification_id",
    "^ART-[A-Z0-9_-]+$": "artifact_id",
    "^CMP-[0-9]{3}$": "component_id",
    "^INT-[0-9]{3}$": "interface_id",
    "^[0-9a-f]{64}$": "sha256_digest",
    "^[a-z][a-z0-9_]*$": "attribute_name",
    "^[a-z][a-z0-9-]*$": "role_name",
    "^[A-Z0-9-]+\\.[a-z][a-z0-9_]*$": "dependency_reference",
    "^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*$": "workspace_path",
    "^zarc\\.[a-z-]+/[0-9]+\\.[0-9]+\\.[0-9]+$": "schema_reference",
}


def walk(node, path, rec):
    if not isinstance(node, dict):
        return
    entry = {}
    kind = node.get("type")
    if kind is not None:
        entry["type"] = kind if isinstance(kind, str) else list(kind)
    for key in ("pattern", "minLength", "maxLength", "minItems", "maxItems", "enum", "const", "format"):
        if key in node:
            entry[key] = node[key]
    if node.get("uniqueItems"):
        entry["uniqueItems"] = True
    if entry:
        rec[path] = entry
    for key, value in (node.get("properties") or {}).items():
        walk(value, f"{path}/{key}", rec)
    if "items" in node:
        walk(node["items"], f"{path}[]", rec)


def blob(root: Path, relative: str) -> str:
    result = subprocess.run(["git", "hash-object", str(root / relative)],
                            capture_output=True, text=True, check=True)
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zarc-root", type=Path, required=True)
    parser.add_argument("--studio-root", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    zarc = args.zarc_root.resolve()
    studio = args.studio_root.resolve()
    if not (zarc / SCHEMA_DIR / "registry.json").is_file():
        raise SystemExit(f"no engineering schema registry under {zarc}")

    names = sorted(p.name for p in (zarc / SCHEMA_DIR).glob("*.schema.json"))
    documents = {}
    identities = {}
    for name in names:
        stem = name.replace(".schema.json", "")
        zarc_path = SCHEMA_DIR / name
        studio_path = STUDIO_DIR / name
        zarc_blob = blob(zarc, zarc_path)
        studio_blob = blob(studio, studio_path) if (studio / studio_path).is_file() else None
        doc = json.loads((zarc / zarc_path).read_text(encoding="utf-8"))
        rec = {}
        walk(doc, "", rec)
        documents[stem] = rec
        identities[stem] = {
            "$id": doc.get("$id"),
            "title": doc.get("title"),
            "zarc_blob": zarc_blob,
            "studio_blob": studio_blob,
            "byte_identical": zarc_blob == studio_blob,
            "required": doc.get("required", []),
        }
        if not identities[stem]["byte_identical"]:
            print(f"WARNING: {stem} differs between ZARC and Studio", flush=True)

    # pattern -> class -> attribution
    attribution = {}
    for stem, rec in documents.items():
        for path, entry in rec.items():
            if "pattern" in entry:
                pattern = entry["pattern"]
                if pattern not in PATTERN_TO_CLASS:
                    raise SystemExit(f"unmapped source pattern {pattern!r} in {stem}:{path}")
                attribution.setdefault(pattern, []).append(f"{stem}:{path or '(root)'}")
    unmapped = set(PATTERN_TO_CLASS) - set(attribution)
    if unmapped:
        raise SystemExit(f"declared classes with no measured use: {sorted(unmapped)}")

    classes = {}
    for class_name, definition in CLASSES.items():
        used = sorted(p for p, c in PATTERN_TO_CLASS.items() if c == class_name)
        classes[class_name] = {
            "parts": definition["parts"],
            "source_patterns": used,
            "source_locations": sorted(loc for p in used for loc in attribution.get(p, [])),
        }

    syntax = {
        "format": "oaif.syntax-classes/4.0.0",
        "revision": "4.0.0",
        "status": "DRAFT_REPRESENTATIONAL",
        "purpose": "Closed identifier-syntax vocabulary for ordinary engineering document values. "
                   "Classes declare shape only; length ceilings belong to the referencing text type.",
        "alphabet_vocabulary": ALPHABETS,
        "classes": classes,
        "narrowing_policy": {
            "statement": "Every source pattern in this vocabulary declares a shape with no maximum length. "
                         "Each class caps its variable parts at the declared per-part maximum, and the "
                         "referencing text type declares the representational whole-value bound. Both are "
                         "representation bounds, not operating limits and not agreed source limits.",
            "agreed_upper_bounds": "OPEN - an owner or standards decision; no source schema declares one.",
        },
        "provenance": {
            "measured_at": MEASURED_AT,
            "method": "git hash-object over the source schema files in both repositories",
            "distinct_source_patterns": len(attribution),
            "schemas": identities,
        },
        "limitations": [
            "Equivalence is proved as soundness (a class never admits a value the source pattern refuses) "
            "and completeness within the declared per-part caps. It is not proved as language equality: the "
            "source patterns are unbounded, so the classes are a deliberate narrowing.",
            "Pattern text is recorded here, not fetched at verification time. Its identity is pinned by the "
            "source schema blob SHA recorded above; re-measure before relying on it.",
            "No claim of OEM, supplier or regional interoperability.",
        ],
    }

    mapping = {
        "format": "oaif.collection.engineering-document-mapping/4.0.0",
        "revision": "4.0.0",
        "status": "DRAFT_REPRESENTATIONAL",
        "purpose": "Field-level mapping from the twelve ordinary engineering document schemas to the "
                   "independent OAIF 4.0.0 dialect, with an explicit disposition per field.",
        "disposition_vocabulary": {
            "PRESERVED": "the source constraint is faithfully expressible in the independent dialect",
            "NOT_APPLICABLE": "the source declares no constraint of this kind",
            "REPRESENTATIONAL": "the dialect must declare a bound the source does not; recorded, not agreed",
            "OPEN": "an owner, standards or domain decision is required before a mapping can be fixed",
        },
        "source_authority": {
            "repositories": ["zarc-labs/ZARC", "zarc-labs/ZARC-Studio"],
            "measured_at": MEASURED_AT,
            "schemas": identities,
        },
        "documents": {},
        "census": {},
    }

    for stem in sorted(documents):
        fields = {}
        for path, entry in sorted(documents[stem].items()):
            kinds = entry.get("type")
            kinds = kinds if isinstance(kinds, list) else ([kinds] if kinds else [])
            pattern = entry.get("pattern")
            syntax_class = PATTERN_TO_CLASS.get(pattern) if pattern else None
            fields[path or "(root)"] = {
                "source_constraints": entry,
                "syntax_class": syntax_class,
                "syntax_disposition": ("PRESERVED" if syntax_class else "NOT_APPLICABLE"),
                "unique": bool(entry.get("uniqueItems")),
                "bound_disposition": (
                    "PRESERVED" if ("maxLength" in entry or entry.get("type") in ("boolean",)
                                    or "enum" in entry or "const" in entry)
                    else ("REPRESENTATIONAL" if kinds and "string" in kinds or "array" in kinds
                          else "NOT_APPLICABLE")
                ),
                "agreed_bound": "OPEN" if ("minLength" in entry and "maxLength" not in entry)
                                or ("minItems" in entry and "maxItems" not in entry) else None,
            }
        mapping["documents"][stem] = {"$id": identities[stem]["$id"], "fields": fields}

    census = {
        "documents": len(documents),
        "field_paths": sum(len(v) for v in documents.values()),
        "distinct_patterns": len(attribution),
        "unique_items_fields": sum(1 for rec in documents.values() for e in rec.values() if e.get("uniqueItems")),
        "unbounded_text_fields": sum(1 for rec in documents.values() for e in rec.values()
                                     if "minLength" in e and "maxLength" not in e),
        "unbounded_list_fields": sum(1 for rec in documents.values() for e in rec.values()
                                     if "minItems" in e and "maxItems" not in e),
        "unconstrained_fields": sum(1 for rec in documents.values() for e in rec.values()
                                    if not any(k in e for k in ("pattern", "minLength", "maxLength",
                                                                "minItems", "maxItems", "enum", "const", "format"))),
    }
    mapping["census"] = census

    outputs = {
        "dialect4/syntax-classes.json": syntax,
        "dialect4/engineering-document-mapping.json": mapping,
    }
    for target, data in outputs.items():
        payload = (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        path = HERE / target
        if args.check:
            # Byte comparison, matching the other generators: .gitattributes stores LF, so a
            # text-mode write would leave CRLF bytes that the newline-translating read hides.
            if not path.is_file() or path.read_bytes() != payload:
                raise SystemExit("mapping drift: " + target)
        else:
            path.write_bytes(payload)
            print(f"wrote {target}", flush=True)
    print(f"schemas={census['documents']} field_paths={census['field_paths']} "
          f"patterns={census['distinct_patterns']} unique={census['unique_items_fields']} "
          f"unbounded_text={census['unbounded_text_fields']} unbounded_list={census['unbounded_list_fields']} "
          f"unconstrained={census['unconstrained_fields']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())