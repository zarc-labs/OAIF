// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/* Review-only SDK consumer example: consume the generated model-metadata C metadata API.
 * Compile with: cc -std=c11 -I <root>/bindings/c/include this_file <root>/bindings/c/model_metadata.c
 * Exits non-zero on any semantic disagreement. No normative admission or ABI claim. */
#include "oaif/model_metadata/model_metadata.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int checks = 0;

static void expect_str(const char *label, const char *actual, const char *expected) {
    checks++;
    if (actual == NULL || strcmp(actual, expected) != 0) {
        printf("model-metadata C consumer mismatch %s: %s\n", label, actual ? actual : "(null)");
        exit(1);
    }
}

static void expect_uint(const char *label, unsigned actual, unsigned expected) {
    checks++;
    if (actual != expected) {
        printf("model-metadata C consumer mismatch %s: %u != %u\n", label, actual, expected);
        exit(1);
    }
}

int main(void) {
    expect_str("generator", OAIF_D07_GENERATOR, "model-metadata/1");
    expect_str("status", OAIF_D07_STATUS, "REVIEW_ONLY");
    expect_uint("model_count", oaif_model_metadata_model_count(), 6u);
    expect_str("model_key_0", oaif_model_metadata_model_key(0u), "common-outcomes");
    expect_str("model_key_5", oaif_model_metadata_model_key(5u), "portable-types-2");
    expect_uint("model_key_out_of_range", oaif_model_metadata_model_key(6u) == NULL, 1u);
    expect_str("format_v1", oaif_model_metadata_model_format("portable-types-1"),
               "oaif.portable-types-review/1");
    expect_str("format_unknown", oaif_model_metadata_model_format("nope") == NULL ? "(null)" : "set",
               "(null)");
    expect_uint("v1_type_count", oaif_model_metadata_portable_type_count(0u), 9u);
    expect_uint("v2_type_count", oaif_model_metadata_portable_type_count(1u), 17u);
    expect_str("v1_type_0_id", oaif_model_metadata_portable_type_id(0u, 0u), "flag");
    expect_str("v1_type_0_kind", oaif_model_metadata_portable_type_kind(0u, 0u), "boolean");
    expect_str("v2_last_id", oaif_model_metadata_portable_type_id(1u, 16u), "frame");
    expect_str("v2_last_kind", oaif_model_metadata_portable_type_kind(1u, 16u), "record");
    expect_uint("rounding_mode_count", oaif_model_metadata_rounding_mode_count(), 6u);
    expect_str("rounding_first", oaif_model_metadata_rounding_mode(0u), "exact");
    expect_str("rounding_last", oaif_model_metadata_rounding_mode(5u), "toward-negative");
    expect_uint("quality_member_count", oaif_model_metadata_quality_member_count(), 3u);
    expect_str("quality_1", oaif_model_metadata_quality_member(1u), "degraded");
    expect_uint("dimension_count", oaif_model_metadata_dimension_count(), 7u);
    expect_str("dimension_first", oaif_model_metadata_dimension(0u), "length");
    expect_uint("quantity_count", oaif_model_metadata_quantity_count(), 19u);
    expect_uint("unit_count", oaif_model_metadata_unit_count(), 46u);
    /* Locate ppm by scan, then verify its declared scale content. */
    unsigned ppm = 0u;
    int found = 0;
    for (unsigned i = 0u; i < oaif_model_metadata_unit_count(); i++) {
        if (strcmp(oaif_model_metadata_unit_id(i), "ppm") == 0) { ppm = i; found = 1; break; }
    }
    expect_uint("ppm_found", (unsigned)found, 1u);
    expect_str("ppm_quantity", oaif_model_metadata_unit_quantity(ppm), "ratio");
    expect_str("ppm_scale", oaif_model_metadata_unit_scale_numerator(ppm), "1");
    expect_str("ppm_denominator", oaif_model_metadata_unit_scale_denominator(ppm), "1000000");
    expect_uint("operation_count", oaif_model_metadata_operation_count(), 24u);
    expect_str("operation_first", oaif_model_metadata_operation_id(0u), "numeric.scale");
    expect_uint("contract_count", oaif_model_metadata_contract_count(), 6u);
    unsigned exponent = 0u, fraction = 0u, bias = 0u;
    expect_uint("binary32_ok", (unsigned)oaif_model_metadata_binary32_fields(&exponent, &fraction, &bias), 1u);
    expect_uint("binary32_exponent", exponent, 8u);
    expect_uint("binary32_fraction", fraction, 23u);
    expect_uint("binary32_bias", bias, 127u);
    expect_uint("binary32_null_refused", (unsigned)oaif_model_metadata_binary32_fields(NULL, &fraction, &bias), 0u);
    printf("model-metadata C consumer OK (%d semantic checks)\n", checks);
    return 0;
}