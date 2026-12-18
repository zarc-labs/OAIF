# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only Python runtime view over the generated model-metadata model metadata.

Loads bindings/model-metadata/generated/model_metadata.py (GENERATED) and exposes
typed lookup helpers for the six non-envelope review IDL models. Pure
stdlib; no normative admission, no release authorization.
"""
import importlib.util
from pathlib import Path

_GENERATED = Path(__file__).resolve().parents[1] / "model-metadata" / "generated" / "model_metadata.py"


def _load():
    spec = importlib.util.spec_from_file_location("oaif_model_metadata_generated_metadata", _GENERATED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.METADATA


METADATA = _load()

MODEL_KEYS = tuple(sorted(METADATA["models"]))


def metadata():
    """The complete generated metadata document."""
    return METADATA


def model_format(model):
    """The review IDL format identifier for a model key."""
    return METADATA["models"][model]["format"]


def _payload(model):
    return METADATA["models"][model]["payload"]


def portable_types(model):
    """Ordered portable type rows for 'portable-types-1' or 'portable-types-2'."""
    return _payload(model)["types"]


def type_kind(model, type_id):
    """Kind of one portable type, or None when absent."""
    for row in portable_types(model):
        if row["id"] == type_id:
            return row["kind"]
    return None


def enum_members(model, type_id):
    """Member list of an enum type, or None when absent/not an enum."""
    for row in portable_types(model):
        if row["id"] == type_id and row["kind"] == "enum":
            return list(row["members"])
    return None


def record_fields(model, type_id):
    """Ordered (name, type, required) field rows of a record type, or None."""
    for row in portable_types(model):
        if row["id"] == type_id and row["kind"] == "record":
            return [(f["name"], f["type"], bool(f["required"])) for f in row["fields"]]
    return None


def operations():
    """Common-outcome operation rows (id, source, rows)."""
    return _payload("common-outcomes")["operations"]


def operation_ids():
    return [row["id"] for row in operations()]


def contracts():
    """Dependency contract rows."""
    return _payload("dependency")["contracts"]


def contract_ids():
    return [row["id"] for row in contracts()]


def floating_point_formats():
    return _payload("floating-point")["formats"]


def floating_point_format(format_id):
    for row in floating_point_formats():
        if row["id"] == format_id:
            return dict(row)
    return None


def rounding_modes():
    return list(_payload("floating-point")["rounding_modes"])


def dimension_order():
    return list(_payload("physical-quantity")["dimension_order"])


def quantities():
    return _payload("physical-quantity")["quantities"]


def units():
    return _payload("physical-quantity")["units"]


def unit(unit_id):
    for row in units():
        if row["id"] == unit_id:
            return dict(row)
    return None


def unit_scale(unit_id):
    """(numerator, denominator) integer pair of a unit scale, or None."""
    row = unit(unit_id)
    if row is None:
        return None
    return int(row["scale"]["numerator"]), int(row["scale"]["denominator"])