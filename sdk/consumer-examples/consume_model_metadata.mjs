// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only SDK consumer example: consume the generated model-metadata model metadata.
// Runs from any copy of the tree (independent consumption): it resolves every input
// relative to its own location and needs only this subtree, per the consumption
// contract in sdk/packaging-model-metadata.md. Node ESM.
// Exits non-zero on any semantic disagreement. No normative admission.
import * as modelMetadata from "../../bindings/js/model_metadata.mjs";

let checks = 0;
// BigInt renders as its exact decimal text, never as a Number, so an exact
// [BigInt, BigInt] comparison is asserted on the BigInt values themselves.
// (The decimal-string rendering is only for the diagnostic message.)
function render(value) {
  return JSON.stringify(value, (_key, item) =>
    typeof item === "bigint" ? item.toString() : item);
}
function expect(label, actual, expected) {
  checks += 1;
  const a = render(actual);
  const e = render(expected);
  if (a !== e) throw new Error(`model-metadata consumer mismatch ${label}: ${a} != ${e}`);
}

const meta = modelMetadata.metadata();
expect("generator", meta.generator, "model-metadata/1");
expect("status", meta.status, "REVIEW_ONLY");
expect("normative_admission", meta.normative_admission, false);
expect("model_count", modelMetadata.modelKeys.length, 6);
expect("model_keys", modelMetadata.modelKeys,
  ["common-outcomes", "dependency", "floating-point",
   "physical-quantity", "portable-types-1", "portable-types-2"]);
expect("v1_format", modelMetadata.modelFormat("portable-types-1"), "oaif.portable-types-review/1");
expect("v1_type_count", modelMetadata.portableTypes("portable-types-1").length, 9);
expect("v2_type_count", modelMetadata.portableTypes("portable-types-2").length, 17);
expect("payload_kind", modelMetadata.typeKind("portable-types-2", "payload"), "bytes");
expect("quality_members", modelMetadata.enumMembers("portable-types-1", "quality"),
  ["valid", "degraded", "unknown"]);
expect("sample_fields", modelMetadata.recordFields("portable-types-1", "sample"),
  [{ name: "producer", type: "identity", required: true },
   { name: "value", type: "ratio", required: true },
   { name: "quality", type: "quality", required: false }]);
expect("operation_count", modelMetadata.operationIds().length, 24);
expect("has_quantity_convert", modelMetadata.operationIds().includes("quantity.convert"), true);
expect("contract_count", modelMetadata.contractIds().length, 6);
expect("cycle_contracts", modelMetadata.contractIds().filter((c) => c.startsWith("cycle-")).sort(),
  ["cycle-a", "cycle-b"]);
const binary32 = modelMetadata.floatingPointFormat("binary32");
expect("binary32_id", binary32.id, "binary32");
expect("binary32_exponent_bits", binary32.exponent_bits, 8);
expect("binary32_fraction_bits", binary32.fraction_bits, 23);
expect("binary32_bias", binary32.bias, 127);
const modes = modelMetadata.roundingModes();
expect("rounding_mode_count", modes.length, 6);
expect("rounding_first_last", [modes[0], modes[modes.length - 1]],
  ["exact", "toward-negative"]);
const dims = modelMetadata.dimensionOrder();
expect("dimension_count", dims.length, 7);
expect("first_dimension", dims[0], "length");
expect("unit_count", modelMetadata.units().length, 46);
// Exact BigInt equality: no downcast to Number and no decimal-string downgrade is
// needed to assert the value (bindings/js/model_metadata.mjs, value contract).
expect("ppm_scale_exact_bigint", modelMetadata.unitScale("ppm"), [1n, 1000000n]);
expect("ppm_scale_bigint_type", modelMetadata.unitScale("ppm").every((v) => typeof v === "bigint"), true);
expect("ppm_scale_wire_form", modelMetadata.unitScale("ppm").map((v) => v.toString()), ["1", "1000000"]);
expect("degC_quantity", modelMetadata.unit("degC").quantity, "absolute-temperature");
expect("length_quantity", modelMetadata.unit("m").quantity, "length");
// Single error convention: every miss is null, and no miss throws.
for (const miss of [
  ["modelFormat", () => modelMetadata.modelFormat("no-such-model")],
  ["portableTypes", () => modelMetadata.portableTypes("dependency")],
  ["typeKind", () => modelMetadata.typeKind("portable-types-1", "no-such-type")],
  ["enumMembers", () => modelMetadata.enumMembers("portable-types-1", "flag")],
  ["recordFields", () => modelMetadata.recordFields("portable-types-1", "quality")],
  ["floatingPointFormat", () => modelMetadata.floatingPointFormat("binary128")],
  ["unit", () => modelMetadata.unit("furlongs")],
  ["unitScale", () => modelMetadata.unitScale("furlongs")],
  ["inheritedKey", () => modelMetadata.modelFormat("constructor")],
]) {
  checks += 1;
  let outcome;
  try {
    outcome = miss[1]();
  } catch (error) {
    throw new Error(`model-metadata consumer: ${miss[0]} threw ${error.name} on a miss`);
  }
  if (outcome !== null) {
    throw new Error(`model-metadata consumer mismatch miss ${miss[0]}: ${render(outcome)} != null`);
  }
}

console.log(`model-metadata JavaScript consumer OK (${checks} semantic checks)`);