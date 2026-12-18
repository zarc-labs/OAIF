// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only JavaScript runtime view over the generated model-metadata model metadata.
// Pure ESM; no normative admission, no release authorization.
//
// Consumption contract: this module is not an installable package. It imports the
// generated document by relative path, so it runs from any COPY of the subtree
// described in sdk/packaging-model-metadata.md ("Python and JavaScript consumption
// contract") and from nowhere else: bindings/js/model_metadata.mjs and
// bindings/model-metadata/generated/model_metadata.mjs must be copied together with
// their relative layout intact.
//
// Value contract (stated identically in bindings/python/oaif_model_metadata.py and
// in the generated C header, and cross-checked by
// tests/test_model_metadata_bindings_semantics.py):
//   * Unit scale numerator and denominator are exact decimal integers. The JSON wire
//     form and the C accessors carry them as DECIMAL STRINGS; this view returns a
//     two-element [BigInt, BigInt] tuple. BigInt is arbitrary-precision, so no scale
//     can overflow here and no value is routed through Number. Consumers that need
//     the wire form use String(value); converting to Number is FORBIDDEN for
//     magnitudes above the IEEE-754 binary64 exact-integer range (2**53), because it
//     silently loses digits.
//   * Every other lookup returns the stored JSON value unchanged. Row-list getters
//     (portableTypes, operations, contracts, floatingPointFormats, quantities, units)
//     return the loaded rows themselves and are read-only by convention; the shaping
//     helpers (enumMembers, recordFields, *Ids, roundingModes, dimensionOrder, unit,
//     floatingPointFormat) return fresh containers, so mutating those cannot corrupt
//     the loaded document.
//
// Error contract (the single convention for this binding):
//   * A lookup that misses returns null. That covers an unknown model key, an unknown
//     unit / format / type identifier and an absent optional member alike. Nothing
//     here throws TypeError (or any other error) for a miss, and no miss carries a
//     distinct cause: absence is one answer. A miss never returns undefined.
//   * Callers therefore test === null and never wrap a lookup in try/catch.
//
// No thread, ABI, platform-support or module-resolution guarantee is asserted.
import { METADATA } from "../model-metadata/generated/model_metadata.mjs";

const models = METADATA.models;

export function metadata() {
  return METADATA;
}

export const modelKeys = Object.keys(models).sort();

// Own-property lookup only: an inherited key such as "constructor" or
// "__proto__" is a miss, not a hit, so no key can escape the null convention.
function modelRow(model) {
  return Object.prototype.hasOwnProperty.call(models, model) ? models[model] : null;
}

function payload(model) {
  const row = modelRow(model);
  return row && row.payload ? row.payload : null;
}

function rows(model, key) {
  const data = payload(model);
  if (!data) return null;
  const list = data[key];
  // A miss is null here too: an unknown model never yields undefined.
  return list === undefined ? null : list;
}

export function modelFormat(model) {
  const row = modelRow(model);
  return row ? row.format : null;
}

export function portableTypes(model) {
  return rows(model, "types");
}

export function typeKind(model, typeId) {
  const list = portableTypes(model);
  const row = list ? list.find((t) => t.id === typeId) : null;
  return row ? row.kind : null;
}

export function enumMembers(model, typeId) {
  const list = portableTypes(model);
  const row = list ? list.find((t) => t.id === typeId && t.kind === "enum") : null;
  return row ? [...row.members] : null;
}

export function recordFields(model, typeId) {
  const list = portableTypes(model);
  const row = list ? list.find((t) => t.id === typeId && t.kind === "record") : null;
  return row ? row.fields.map((f) => ({ name: f.name, type: f.type, required: f.required })) : null;
}

export function operations() {
  return rows("common-outcomes", "operations");
}

export function operationIds() {
  const list = operations();
  return list ? list.map((row) => row.id) : null;
}

export function contracts() {
  return rows("dependency", "contracts");
}

export function contractIds() {
  const list = contracts();
  return list ? list.map((row) => row.id) : null;
}

export function floatingPointFormats() {
  return rows("floating-point", "formats");
}

export function floatingPointFormat(formatId) {
  const list = floatingPointFormats();
  const row = list ? list.find((f) => f.id === formatId) : null;
  return row ? { ...row } : null;
}

export function roundingModes() {
  const data = payload("floating-point");
  return data ? [...data.rounding_modes] : null;
}

export function dimensionOrder() {
  const data = payload("physical-quantity");
  return data ? [...data.dimension_order] : null;
}

export function quantities() {
  return rows("physical-quantity", "quantities");
}

export function units() {
  return rows("physical-quantity", "units");
}

export function unit(unitId) {
  const list = units();
  const row = list ? list.find((u) => u.id === unitId) : null;
  return row ? { ...row } : null;
}

export function unitScale(unitId) {
  const row = unit(unitId);
  if (!row) return null;
  return [BigInt(row.scale.numerator), BigInt(row.scale.denominator)];
}
