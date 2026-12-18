# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only Python runtime view over the generated model-metadata model metadata.

Loads bindings/model-metadata/generated/model_metadata.py (GENERATED) and exposes
typed lookup helpers for the six non-envelope review IDL models. Pure
stdlib; no normative admission, no release authorization.

Value contract (identical in bindings/js/model_metadata.mjs and the generated
C header, where each rule is stated once and cross-checked by
tests/test_model_metadata_bindings_semantics.py):
  * Unit scale numerator and denominator are exact decimal integers. The JSON
    wire form and the C accessors carry them as DECIMAL STRINGS; this view
    returns a ``(numerator, denominator)`` tuple of ``int``. ``int`` is
    arbitrary-precision, so no scale can overflow here and no value is ever
    routed through ``float``. A consumer that needs the wire form uses
    ``str(numerator)``/``str(denominator)``, never ``float(...)``: magnitudes
    above the IEEE-754 binary64 exact-integer range (2**53) must stay exact.
  * Every other lookup returns the stored JSON value unchanged (``str``,
    ``bool``, ``list`` or ``dict``); nothing is normalised or coerced.

Error contract (the single convention for this binding):
  * A lookup that misses returns ``None``. That covers an unknown model key, an
    unknown unit / format / type identifier and an absent optional member alike.
    No lookup raises ``KeyError``, ``TypeError`` or any other exception for a
    miss, and no miss carries a distinct cause: absence is one answer.
  * Callers therefore test ``is None`` and never wrap a lookup in ``try``.
  * This module raises only for a broken environment, never for a miss: an
    ``OSError``/``ImportError`` if the generated metadata module is not at the
    documented relative path (see _GENERATED below).

No value returned by a lookup needs releasing. Row-list getters
(portable_types, operations, contracts, floating_point_formats, quantities,
units) return the loaded rows themselves and are read-only by convention; the
shaping helpers (enum_members, record_fields, operation_ids, contract_ids,
rounding_modes, dimension_order, unit, floating_point_format) return fresh
containers. No thread, ABI or platform-support property is asserted.
"""
import importlib.util
from pathlib import Path

# Consumption contract: this view is not an installable package. It resolves the
# generated document relative to its own location, so it loads from any COPY of
# the subtree described in sdk/packaging-model-metadata.md ("Python and
# JavaScript consumption contract") and from nowhere else. The path is stated
# once here so a wrong copy layout fails with the layout named, not a traceback.
_GENERATED = Path(__file__).resolve().parents[1] / "model-metadata" / "generated" / "model_metadata.py"
_REQUIRED_LAYOUT = (
    "bindings/python/oaif_model_metadata.py and "
    "bindings/model-metadata/generated/model_metadata.py must be copied together, "
    "keeping their relative layout under bindings/")


def _load():
    if not _GENERATED.is_file():
        raise FileNotFoundError(
            f"generated model metadata not found at {_GENERATED}; {_REQUIRED_LAYOUT}")
    spec = importlib.util.spec_from_file_location("oaif_model_metadata_generated_metadata", _GENERATED)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.METADATA


METADATA = _load()

MODEL_KEYS = tuple(sorted(METADATA["models"]))


def metadata():
    """The complete generated metadata document."""
    return METADATA


def _model(model):
    """The model row, or None when the model key is unknown (miss => None)."""
    return METADATA["models"].get(model)


def model_format(model):
    """The review IDL format identifier for a model key, or None if unknown."""
    row = _model(model)
    return None if row is None else row["format"]


def _payload(model):
    row = _model(model)
    return None if row is None else row["payload"]


def portable_types(model):
    """Ordered portable type rows for 'portable-types-1' or 'portable-types-2',
    or None when the model key carries no portable-type payload."""
    payload = _payload(model)
    return None if payload is None else payload.get("types")


def type_kind(model, type_id):
    """Kind of one portable type, or None when absent."""
    rows = portable_types(model)
    if rows is None:
        return None
    for row in rows:
        if row["id"] == type_id:
            return row["kind"]
    return None


def enum_members(model, type_id):
    """Member list of an enum type, or None when absent/not an enum."""
    rows = portable_types(model)
    if rows is None:
        return None
    for row in rows:
        if row["id"] == type_id and row["kind"] == "enum":
            return list(row["members"])
    return None


def record_fields(model, type_id):
    """Ordered (name, type, required) field rows of a record type, or None."""
    rows = portable_types(model)
    if rows is None:
        return None
    for row in rows:
        if row["id"] == type_id and row["kind"] == "record":
            return [(f["name"], f["type"], bool(f["required"])) for f in row["fields"]]
    return None


def operations():
    """Common-outcome operation rows (id, source, rows), or None."""
    payload = _payload("common-outcomes")
    return None if payload is None else payload.get("operations")


def operation_ids():
    """Common-outcome operation identifiers in declared order, or None."""
    rows = operations()
    return None if rows is None else [row["id"] for row in rows]


def contracts():
    """Dependency contract rows, or None."""
    payload = _payload("dependency")
    return None if payload is None else payload.get("contracts")


def contract_ids():
    """Dependency contract identifiers in declared order, or None."""
    rows = contracts()
    return None if rows is None else [row["id"] for row in rows]


def floating_point_formats():
    """Floating-point format rows, or None."""
    payload = _payload("floating-point")
    return None if payload is None else payload.get("formats")


def floating_point_format(format_id):
    rows = floating_point_formats()
    if rows is None:
        return None
    for row in rows:
        if row["id"] == format_id:
            return dict(row)
    return None


def rounding_modes():
    """Rounding mode names in declared order, or None."""
    payload = _payload("floating-point")
    return None if payload is None else list(payload["rounding_modes"])


def dimension_order():
    """Dimension order of the physical-quantity model, or None."""
    payload = _payload("physical-quantity")
    return None if payload is None else list(payload["dimension_order"])


def quantities():
    """Physical-quantity rows, or None."""
    payload = _payload("physical-quantity")
    return None if payload is None else payload.get("quantities")


def units():
    """Physical-quantity unit rows in declared order, or None."""
    payload = _payload("physical-quantity")
    return None if payload is None else payload.get("units")


def unit(unit_id):
    rows = units()
    if rows is None:
        return None
    for row in rows:
        if row["id"] == unit_id:
            return dict(row)
    return None


def unit_scale(unit_id):
    """Exact ``(numerator, denominator)`` ``int`` tuple of a unit scale.

    Returns None for an unknown unit id. Both elements are ``int`` and stay
    exact at any magnitude: the decimal-string wire form is converted once here
    and never through ``float``.
    """
    row = unit(unit_id)
    if row is None:
        return None
    return int(row["scale"]["numerator"]), int(row["scale"]["denominator"])