# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Deterministically generate review metadata for the non-envelope OAIF IDLs.

Reads the six non-envelope review IDLs under idl/ and emits byte-stable
metadata artifacts for C, Python and JavaScript consumption under NEW
paths only (never bindings/generated/** or schemas/**). Review-only:
no normative admission, no ABI claim, no release authorization.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = "model-metadata/1"

# SPDX annotations for generated artifacts (ASCII-only by contract).
SPDX_IDENTIFIER = "SPDX-License-Identifier: Apache-2.0"
SPDX_COPYRIGHT = "SPDX-FileCopyrightText: Copyright 2024-2026 ZARC Labs"

MODELS = (
    ("common-outcomes", "idl/draft-common-outcome-model-v1.json",
     "oaif.common-outcomes-review/1"),
    ("dependency", "idl/draft-dependency-model-v1.json",
     "oaif.dependency-review/1"),
    ("floating-point", "idl/draft-floating-point-model-v1.json",
     "oaif.floating-point-review/1"),
    ("physical-quantity", "idl/draft-physical-quantity-model-v1.json",
     "oaif.physical-quantity-review/1"),
    ("portable-types-1", "idl/draft-portable-type-model-v1.json",
     "oaif.portable-types-review/1"),
    ("portable-types-2", "idl/draft-portable-type-model-v2.json",
     "oaif.portable-types-review/2"),
)

OUTPUTS = (
    "bindings/model-metadata/generated/model_metadata.json",
    "bindings/model-metadata/generated/model_metadata.py",
    "bindings/model-metadata/generated/model_metadata.mjs",
    "bindings/c/include/oaif/model_metadata/model_metadata.h",
    "bindings/c/model_metadata.c",
)

GENERATED_FROM = ("Generated from: "
                  + ", ".join(path for _name, path, _fmt in MODELS))


def dump(value):
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n"


def py_dump(value, level=0):
    """Deterministic Python source literal for review metadata (JSON-compatible content)."""
    pad = "  " * level
    if isinstance(value, dict):
        if not value:
            return "{}"
        rows = [f"{pad}  {py_dump(k, level + 1)}: {py_dump(v, level + 1)},"
                for k, v in sorted(value.items())]
        return "{\n" + "\n".join(rows) + "\n" + pad + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        rows = [f"{pad}  {py_dump(v, level + 1)}," for v in value]
        return "[\n" + "\n".join(rows) + "\n" + pad + "]"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if value is True:
        return "True"
    if value is False:
        return "False"
    if value is None:
        return "None"
    return repr(value)


def _normalize(value):
    """Deterministic deep copy of review JSON content."""
    return json.loads(json.dumps(value, sort_keys=True, ensure_ascii=True))


def _validate(definitions):
    for key, (path, expected, definition) in definitions.items():
        if (definition.get("format") != expected
                or definition.get("status") != "REVIEW_ONLY"
                or definition.get("normative_admission") is not False):
            raise ValueError(f"unsupported review IDL: {path}")


def load_definitions(root=ROOT):
    definitions = {}
    for key, path, expected in MODELS:
        definition = json.loads((root / path).read_text(encoding="ascii"))
        definitions[key] = (path, expected, definition)
    _validate(definitions)
    return definitions


def _payload(key, definition):
    if key.startswith("portable-types"):
        return {"format_models": "types", "types": _normalize(definition["types"])}
    if key == "common-outcomes":
        return {"operations": _normalize(definition["operations"])}
    if key == "dependency":
        return {"contracts": _normalize(definition["contracts"])}
    if key == "floating-point":
        return {"formats": _normalize(definition["formats"]),
                "rounding_modes": _normalize(definition["rounding_modes"])}
    if key == "physical-quantity":
        return {"dimension_order": _normalize(definition["dimension_order"]),
                "quantities": _normalize(definition["quantities"]),
                "units": _normalize(definition["units"])}
    raise ValueError(f"unknown model: {key}")


def build_metadata(definitions):
    metadata = {"generator": GENERATOR, "status": "REVIEW_ONLY",
                "normative_admission": False, "models": {}}
    for key, (path, expected, definition) in sorted(definitions.items()):
        metadata["models"][key] = {"format": expected, "source": path,
                                   "payload": _payload(key, definition)}
    return metadata


def _c_string(value):
    return json.dumps(value, ensure_ascii=True)


def _c_array(name, values):
    lines = [f"static const char *const {name}[{len(values)}] = {{"]
    lines.extend("    " + _c_string(v) + "," for v in values)
    lines.append("};")
    return "\n".join(lines) + "\n"


def _c_header(metadata):
    models = metadata["models"]
    fp = models["floating-point"]["payload"]
    pq = models["physical-quantity"]["payload"]
    binary32 = next(f for f in fp["formats"] if f["id"] == "binary32")
    quality = next(t for t in models["portable-types-1"]["payload"]["types"]
                   if t["id"] == "quality")
    h = ["/* Generated by generators.model_metadata; review metadata, not an ABI. */",
         f"/* {GENERATED_FROM} */",
         f"/* {SPDX_IDENTIFIER} */",
         f"/* {SPDX_COPYRIGHT} */",
         "#ifndef OAIF_D07_MODEL_METADATA_H",
         "#define OAIF_D07_MODEL_METADATA_H",
         "",
         f'#define OAIF_D07_GENERATOR {_c_string(GENERATOR)}',
         f'#define OAIF_D07_STATUS "REVIEW_ONLY"',
         f"#define OAIF_D07_MODEL_COUNT {len(models)}"]
    for key, _path, expected_format in sorted(MODELS, key=lambda model: model[0]):
        macro = "OAIF_D07_" + key.upper().replace("-", "_") + "_FORMAT"
        h.append(f"#define {macro} {_c_string(expected_format)}")
    h += [
        f"#define OAIF_D07_PORTABLE_TYPES_V1_TYPE_COUNT "
        f"{len(models['portable-types-1']['payload']['types'])}",
        f"#define OAIF_D07_PORTABLE_TYPES_V2_TYPE_COUNT "
        f"{len(models['portable-types-2']['payload']['types'])}",
        f"#define OAIF_D07_COMMON_OUTCOME_OPERATION_COUNT "
        f"{len(models['common-outcomes']['payload']['operations'])}",
        f"#define OAIF_D07_DEPENDENCY_CONTRACT_COUNT "
        f"{len(models['dependency']['payload']['contracts'])}",
        f"#define OAIF_D07_FLOATING_POINT_FORMAT_COUNT {len(fp['formats'])}",
        f"#define OAIF_D07_ROUNDING_MODE_COUNT {len(fp['rounding_modes'])}",
        f"#define OAIF_D07_QUALITY_MEMBER_COUNT {len(quality['members'])}",
        f"#define OAIF_D07_QUANTITY_COUNT {len(pq['quantities'])}",
        f"#define OAIF_D07_UNIT_COUNT {len(pq['units'])}",
        f"#define OAIF_D07_DIMENSION_COUNT {len(pq['dimension_order'])}",
        f"#define OAIF_D07_BINARY32_EXPONENT_BITS {binary32['exponent_bits']}",
        f"#define OAIF_D07_BINARY32_FRACTION_BITS {binary32['fraction_bits']}",
        f"#define OAIF_D07_BINARY32_BIAS {binary32['bias']}",
        "",
        "/* Contract for every declaration below. Review-only: no ABI, no normative",
        " * admission, no platform-support claim. This block is the documented",
        " * interface contract; the generator emits it verbatim so the C, Python and",
        " * JavaScript views cannot drift apart silently.",
        " *",
        " * Ownership and lifetime: every const char * result points into static,",
        " * read-only, process-lifetime tables in the generated translation unit. It",
        " * is never NULL-owned heap memory, never a caller-supplied buffer, and",
        " * needs no release. The pointer stays valid for the whole run, so a caller",
        " * may keep it. The referenced bytes are never modified after load.",
        " *",
        " * Threading: the tables are immutable, so any number of threads may call",
        " * these functions concurrently. No _Atomic object appears here, nothing is",
        " * synchronised, and no memory-ordering, lock-free or signal-safety property",
        " * is asserted. Callers must not write to a returned table.",
        " *",
        " * Numeric representation: unit scale numerator and denominator, and every",
        " * other rational in this metadata, are exposed as DECIMAL STRINGS in their",
        " * canonical wire form - the exact text recorded in the source review IDL.",
        " * The C view performs no numeric conversion, so no value can overflow here;",
        " * magnitudes beyond the IEEE-754 binary64 exact-integer range (2^53) are",
        " * representable and unchanged. Consumers that need arithmetic convert to an",
        " * exact integer type (Python int, JavaScript BigInt) and must NOT downcast",
        " * the result to a floating-point type. OAIF_D07_BINARY32_* and the",
        " * unsigned *_count()/oaif_model_metadata_binary32_fields() outputs are",
        " * small structural counts and bit widths, carried as unsigned int.",
        " *",
        " * Error contract (the single convention, matching bindings/python and",
        " * bindings/js, which return None and null for the same misses):",
        " *   - a string-valued accessor returns NULL when the index is >= the",
        " *     matching *_count() value, when the model index addresses no portable-",
        " *     type model, or when a key argument is unknown or NULL;",
        " *   - a *_count() accessor returns 0u for an index outside the declared",
        " *     model range rather than failing;",
        " *   - oaif_model_metadata_binary32_fields() returns 0 and writes nothing",
        " *     when any output pointer is NULL, and 1 after writing all three;",
        " *   - no function sets errno, aborts, or reports a distinct code per cause:",
        " *     absence and out-of-range are one and the same answer, NULL.",
        " * No out-of-range index is ever used to address a table.",
        " */",
        "#ifdef __cplusplus",
        "extern \"C\" {",
        "#endif",
        "unsigned oaif_model_metadata_model_count(void);",
        "const char *oaif_model_metadata_model_key(unsigned index);",
        "const char *oaif_model_metadata_model_format(const char *key);",
        "unsigned oaif_model_metadata_portable_type_count(unsigned model_index);",
        "const char *oaif_model_metadata_portable_type_id(unsigned model_index, unsigned type_index);",
        "const char *oaif_model_metadata_portable_type_kind(unsigned model_index, unsigned type_index);",
        "unsigned oaif_model_metadata_rounding_mode_count(void);",
        "const char *oaif_model_metadata_rounding_mode(unsigned index);",
        "unsigned oaif_model_metadata_quality_member_count(void);",
        "const char *oaif_model_metadata_quality_member(unsigned index);",
        "unsigned oaif_model_metadata_dimension_count(void);",
        "const char *oaif_model_metadata_dimension(unsigned index);",
        "unsigned oaif_model_metadata_quantity_count(void);",
        "const char *oaif_model_metadata_quantity_id(unsigned index);",
        "unsigned oaif_model_metadata_unit_count(void);",
        "const char *oaif_model_metadata_unit_id(unsigned index);",
        "const char *oaif_model_metadata_unit_quantity(unsigned index);",
        "const char *oaif_model_metadata_unit_scale_numerator(unsigned index);",
        "const char *oaif_model_metadata_unit_scale_denominator(unsigned index);",
        "unsigned oaif_model_metadata_operation_count(void);",
        "const char *oaif_model_metadata_operation_id(unsigned index);",
        "unsigned oaif_model_metadata_contract_count(void);",
        "const char *oaif_model_metadata_contract_id(unsigned index);",
        "int oaif_model_metadata_binary32_fields(unsigned *exponent_bits, unsigned *fraction_bits,"
        " unsigned *bias);",
        "#ifdef __cplusplus",
        "}",
        "#endif",
        "#endif",
    ]
    return "\n".join(h) + "\n"


def _c_source(metadata):
    models = metadata["models"]
    keys = sorted(models)
    fp = models["floating-point"]["payload"]
    pq = models["physical-quantity"]["payload"]
    parts = [
        "/* Generated by generators.model_metadata; review metadata, not an ABI. */",
        f"/* {GENERATED_FROM} */",
        f"/* {SPDX_IDENTIFIER} */",
        f"/* {SPDX_COPYRIGHT} */",
        '#include "oaif/model_metadata/model_metadata.h"',
        "/* All tables below are static, read-only and process-lifetime; the",
        " * ownership, numeric and error contracts are stated once in the header. */",
        "#include <stddef.h>",
        "#include <string.h>",
        "",
    ]
    parts.append(_c_array("oaif_model_metadata_model_keys", keys))
    v1 = models["portable-types-1"]["payload"]["types"]
    v2 = models["portable-types-2"]["payload"]["types"]
    parts.append(_c_array("oaif_model_metadata_v1_type_ids", [t["id"] for t in v1]))
    parts.append(_c_array("oaif_model_metadata_v1_type_kinds", [t["kind"] for t in v1]))
    parts.append(_c_array("oaif_model_metadata_v2_type_ids", [t["id"] for t in v2]))
    parts.append(_c_array("oaif_model_metadata_v2_type_kinds", [t["kind"] for t in v2]))
    parts.append(_c_array("oaif_model_metadata_rounding_modes", fp["rounding_modes"]))
    quality = next(t for t in v1 if t["id"] == "quality")
    parts.append(_c_array("oaif_model_metadata_quality_members", quality["members"]))
    parts.append(_c_array("oaif_model_metadata_dimensions", pq["dimension_order"]))
    parts.append(_c_array("oaif_model_metadata_quantity_ids", [q["id"] for q in pq["quantities"]]))
    units = pq["units"]
    parts.append(_c_array("oaif_model_metadata_unit_ids", [u["id"] for u in units]))
    parts.append(_c_array("oaif_model_metadata_unit_quantities", [u["quantity"] for u in units]))
    parts.append(_c_array("oaif_model_metadata_unit_scale_numerators",
                          [u["scale"]["numerator"] for u in units]))
    parts.append(_c_array("oaif_model_metadata_unit_scale_denominators",
                          [u["scale"]["denominator"] for u in units]))
    ops = models["common-outcomes"]["payload"]["operations"]
    parts.append(_c_array("oaif_model_metadata_operation_ids", [o["id"] for o in ops]))
    contracts = models["dependency"]["payload"]["contracts"]
    parts.append(_c_array("oaif_model_metadata_contract_ids", [c["id"] for c in contracts]))
    parts.append(f"""
unsigned oaif_model_metadata_model_count(void) {{ return {len(keys)}u; }}

const char *oaif_model_metadata_model_key(unsigned index) {{
    return index < {len(keys)}u ? oaif_model_metadata_model_keys[index] : NULL;
}}

const char *oaif_model_metadata_model_format(const char *key) {{
    if (key == NULL) return NULL;
    if (strcmp(key, "common-outcomes") == 0) return OAIF_D07_COMMON_OUTCOMES_FORMAT;
    if (strcmp(key, "dependency") == 0) return OAIF_D07_DEPENDENCY_FORMAT;
    if (strcmp(key, "floating-point") == 0) return OAIF_D07_FLOATING_POINT_FORMAT;
    if (strcmp(key, "physical-quantity") == 0) return OAIF_D07_PHYSICAL_QUANTITY_FORMAT;
    if (strcmp(key, "portable-types-1") == 0) return OAIF_D07_PORTABLE_TYPES_1_FORMAT;
    if (strcmp(key, "portable-types-2") == 0) return OAIF_D07_PORTABLE_TYPES_2_FORMAT;
    return NULL;
}}

unsigned oaif_model_metadata_portable_type_count(unsigned model_index) {{
    if (model_index == 0u) return OAIF_D07_PORTABLE_TYPES_V1_TYPE_COUNT;
    if (model_index == 1u) return OAIF_D07_PORTABLE_TYPES_V2_TYPE_COUNT;
    return 0u;
}}

const char *oaif_model_metadata_portable_type_id(unsigned model_index, unsigned type_index) {{
    if (model_index == 0u)
        return type_index < OAIF_D07_PORTABLE_TYPES_V1_TYPE_COUNT ? oaif_model_metadata_v1_type_ids[type_index] : NULL;
    if (model_index == 1u)
        return type_index < OAIF_D07_PORTABLE_TYPES_V2_TYPE_COUNT ? oaif_model_metadata_v2_type_ids[type_index] : NULL;
    return NULL;
}}

const char *oaif_model_metadata_portable_type_kind(unsigned model_index, unsigned type_index) {{
    if (model_index == 0u)
        return type_index < OAIF_D07_PORTABLE_TYPES_V1_TYPE_COUNT ? oaif_model_metadata_v1_type_kinds[type_index] : NULL;
    if (model_index == 1u)
        return type_index < OAIF_D07_PORTABLE_TYPES_V2_TYPE_COUNT ? oaif_model_metadata_v2_type_kinds[type_index] : NULL;
    return NULL;
}}

unsigned oaif_model_metadata_rounding_mode_count(void) {{ return OAIF_D07_ROUNDING_MODE_COUNT; }}

const char *oaif_model_metadata_rounding_mode(unsigned index) {{
    return index < OAIF_D07_ROUNDING_MODE_COUNT ? oaif_model_metadata_rounding_modes[index] : NULL;
}}

unsigned oaif_model_metadata_quality_member_count(void) {{ return OAIF_D07_QUALITY_MEMBER_COUNT; }}

const char *oaif_model_metadata_quality_member(unsigned index) {{
    return index < OAIF_D07_QUALITY_MEMBER_COUNT ? oaif_model_metadata_quality_members[index] : NULL;
}}

unsigned oaif_model_metadata_dimension_count(void) {{ return OAIF_D07_DIMENSION_COUNT; }}

const char *oaif_model_metadata_dimension(unsigned index) {{
    return index < OAIF_D07_DIMENSION_COUNT ? oaif_model_metadata_dimensions[index] : NULL;
}}

unsigned oaif_model_metadata_quantity_count(void) {{ return OAIF_D07_QUANTITY_COUNT; }}

const char *oaif_model_metadata_quantity_id(unsigned index) {{
    return index < OAIF_D07_QUANTITY_COUNT ? oaif_model_metadata_quantity_ids[index] : NULL;
}}

unsigned oaif_model_metadata_unit_count(void) {{ return OAIF_D07_UNIT_COUNT; }}

const char *oaif_model_metadata_unit_id(unsigned index) {{
    return index < OAIF_D07_UNIT_COUNT ? oaif_model_metadata_unit_ids[index] : NULL;
}}

const char *oaif_model_metadata_unit_quantity(unsigned index) {{
    return index < OAIF_D07_UNIT_COUNT ? oaif_model_metadata_unit_quantities[index] : NULL;
}}

const char *oaif_model_metadata_unit_scale_numerator(unsigned index) {{
    return index < OAIF_D07_UNIT_COUNT ? oaif_model_metadata_unit_scale_numerators[index] : NULL;
}}

const char *oaif_model_metadata_unit_scale_denominator(unsigned index) {{
    return index < OAIF_D07_UNIT_COUNT ? oaif_model_metadata_unit_scale_denominators[index] : NULL;
}}

unsigned oaif_model_metadata_operation_count(void) {{ return OAIF_D07_COMMON_OUTCOME_OPERATION_COUNT; }}

const char *oaif_model_metadata_operation_id(unsigned index) {{
    return index < OAIF_D07_COMMON_OUTCOME_OPERATION_COUNT ? oaif_model_metadata_operation_ids[index] : NULL;
}}

unsigned oaif_model_metadata_contract_count(void) {{ return OAIF_D07_DEPENDENCY_CONTRACT_COUNT; }}

const char *oaif_model_metadata_contract_id(unsigned index) {{
    return index < OAIF_D07_DEPENDENCY_CONTRACT_COUNT ? oaif_model_metadata_contract_ids[index] : NULL;
}}

int oaif_model_metadata_binary32_fields(unsigned *exponent_bits, unsigned *fraction_bits, unsigned *bias) {{
    if (exponent_bits == NULL || fraction_bits == NULL || bias == NULL) return 0;
    *exponent_bits = OAIF_D07_BINARY32_EXPONENT_BITS;
    *fraction_bits = OAIF_D07_BINARY32_FRACTION_BITS;
    *bias = OAIF_D07_BINARY32_BIAS;
    return 1;
}}
""")
    return "\n".join(parts)


def generate(definitions):
    """Return {relative path: bytes-as-text} for every generated artifact."""
    _validate(definitions)
    metadata = build_metadata(definitions)
    body = dump(metadata)
    return {
        "bindings/model-metadata/generated/model_metadata.json": body,
        "bindings/model-metadata/generated/model_metadata.py":
            "# Generated by generators.model_metadata; do not edit.\n"
            f"# {GENERATED_FROM}\n# {SPDX_IDENTIFIER}\n# {SPDX_COPYRIGHT}\n"
            "METADATA = "
            + py_dump(metadata) + "\n",
        "bindings/model-metadata/generated/model_metadata.mjs":
            "// Generated by generators.model_metadata; do not edit.\n"
            f"// {GENERATED_FROM}\n// {SPDX_IDENTIFIER}\n// {SPDX_COPYRIGHT}\n"
            "export const METADATA = " + body.rstrip() + ";\n",
        "bindings/c/include/oaif/model_metadata/model_metadata.h": _c_header(metadata),
        "bindings/c/model_metadata.c": _c_source(metadata),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify committed artifacts match regeneration")
    parser.add_argument("--out-dir", default=None,
                        help="write artifacts under this directory instead of the repo root")
    args = parser.parse_args()
    outputs = generate(load_definitions())
    if args.check:
        for name, value in outputs.items():
            path = ROOT / name
            if not path.is_file() or path.read_bytes() != value.encode("ascii"):
                parser.exit(1, f"generated file differs: {name}\n")
        print(f"Generated review model metadata artifacts verified: {len(outputs)}")
        return 0
    target = Path(args.out_dir) if args.out_dir else ROOT
    for name, value in outputs.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value.encode("ascii"))
    print(f"Generated review model metadata artifacts: {len(outputs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())