// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only SDK consumer example: consume the generated model-metadata model metadata.
// Runs from any copy of the tree (independent consumption). Node ESM.
// Exits non-zero on any semantic disagreement. No normative admission.
import * as modelMetadata from "../../bindings/js/model_metadata.mjs";

let checks = 0;
function expect(label, actual, expected) {
  checks += 1;
  const a = JSON.stringify(actual);
  const e = JSON.stringify(expected);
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
expect("ppm_scale", modelMetadata.unitScale("ppm").map(String), ["1", "1000000"]);
expect("degC_quantity", modelMetadata.unit("degC").quantity, "absolute-temperature");
expect("length_quantity", modelMetadata.unit("m").quantity, "length");

console.log(`model-metadata JavaScript consumer OK (${checks} semantic checks)`);