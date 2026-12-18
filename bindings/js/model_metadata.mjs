// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only JavaScript runtime view over the generated model-metadata model metadata.
// Pure ESM; no normative admission, no release authorization.
import { METADATA } from "../model-metadata/generated/model_metadata.mjs";

const models = METADATA.models;

export function metadata() {
  return METADATA;
}

export const modelKeys = Object.keys(models).sort();

export function modelFormat(model) {
  return models[model].format;
}

function payload(model) {
  return models[model].payload;
}

export function portableTypes(model) {
  return payload(model).types;
}

export function typeKind(model, typeId) {
  const row = payload(model).types.find((t) => t.id === typeId);
  return row ? row.kind : null;
}

export function enumMembers(model, typeId) {
  const row = payload(model).types.find((t) => t.id === typeId && t.kind === "enum");
  return row ? [...row.members] : null;
}

export function recordFields(model, typeId) {
  const row = payload(model).types.find((t) => t.id === typeId && t.kind === "record");
  return row ? row.fields.map((f) => ({ name: f.name, type: f.type, required: f.required })) : null;
}

export function operations() {
  return payload("common-outcomes").operations;
}

export function operationIds() {
  return operations().map((row) => row.id);
}

export function contracts() {
  return payload("dependency").contracts;
}

export function contractIds() {
  return contracts().map((row) => row.id);
}

export function floatingPointFormats() {
  return payload("floating-point").formats;
}

export function floatingPointFormat(formatId) {
  const row = floatingPointFormats().find((f) => f.id === formatId);
  return row ? { ...row } : null;
}

export function roundingModes() {
  return [...payload("floating-point").rounding_modes];
}

export function dimensionOrder() {
  return [...payload("physical-quantity").dimension_order];
}

export function quantities() {
  return payload("physical-quantity").quantities;
}

export function units() {
  return payload("physical-quantity").units;
}

export function unit(unitId) {
  const row = units().find((u) => u.id === unitId);
  return row ? { ...row } : null;
}

export function unitScale(unitId) {
  const row = unit(unitId);
  if (!row) return null;
  return [BigInt(row.scale.numerator), BigInt(row.scale.denominator)];
}