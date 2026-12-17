# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only SDK consumer example: consume the generated D07 model metadata.

Runs from any copy of the tree (independent consumption). Exits non-zero on
any semantic disagreement with the source review IDL facts. No normative
admission or release authorization is claimed.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bindings" / "python"))

import oaif_d07  # noqa: E402

checks = []


def expect(label, actual, expected):
    checks.append((label, actual, expected))
    if actual != expected:
        raise SystemExit(f"D07 consumer mismatch {label}: {actual!r} != {expected!r}")


meta = oaif_d07.metadata()
expect("generator", meta["generator"], "model-metadata/1")
expect("status", meta["status"], "REVIEW_ONLY")
expect("normative_admission", meta["normative_admission"], False)
expect("model_count", len(oaif_d07.MODEL_KEYS), 6)
expect("model_keys", list(oaif_d07.MODEL_KEYS),
       ["common-outcomes", "dependency", "floating-point",
        "physical-quantity", "portable-types-1", "portable-types-2"])
expect("v1_format", oaif_d07.model_format("portable-types-1"),
       "oaif.portable-types-review/1")
expect("v2_format", oaif_d07.model_format("portable-types-2"),
       "oaif.portable-types-review/2")
expect("v1_type_count", len(oaif_d07.portable_types("portable-types-1")), 9)
expect("v2_type_count", len(oaif_d07.portable_types("portable-types-2")), 17)
expect("payload_kind", oaif_d07.type_kind("portable-types-2", "payload"), "bytes")
expect("quality_members", oaif_d07.enum_members("portable-types-1", "quality"),
       ["valid", "degraded", "unknown"])
expect("sample_fields", oaif_d07.record_fields("portable-types-1", "sample"),
       [("producer", "identity", True), ("value", "ratio", True),
        ("quality", "quality", False)])
expect("operation_count", len(oaif_d07.operation_ids()), 24)
expect("has_quantity_convert", "quantity.convert" in oaif_d07.operation_ids(), True)
expect("contract_count", len(oaif_d07.contract_ids()), 6)
expect("cycle_contracts", sorted(c for c in oaif_d07.contract_ids()
                                 if c.startswith("cycle-")), ["cycle-a", "cycle-b"])
binary32 = oaif_d07.floating_point_format("binary32")
expect("binary32", binary32,
       {"id": "binary32", "exponent_bits": 8, "fraction_bits": 23, "bias": 127})
modes = oaif_d07.rounding_modes()
expect("rounding_mode_count", len(modes), 6)
expect("rounding_first_last", (modes[0], modes[-1]), ("exact", "toward-negative"))
dims = oaif_d07.dimension_order()
expect("dimension_count", len(dims), 7)
expect("first_dimension", dims[0], "length")
expect("unit_count", len(oaif_d07.units()), 46)
expect("ppm_scale", oaif_d07.unit_scale("ppm"), (1, 1000000))
expect("degC_quantity", oaif_d07.unit("degC")["quantity"], "absolute-temperature")
expect("length_quantity", oaif_d07.unit("m")["quantity"], "length")

print(f"D07 Python consumer OK ({len(checks)} semantic checks)")
raise SystemExit(0)