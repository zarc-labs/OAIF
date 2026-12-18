// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/* model-metadata native semantic-consistency test for the generated C model metadata.
 * Every asserted value is derived from the committed review IDLs under idl/
 * at base commit 8b700b6; this test proves the generated C binding carries
 * the same CONTENT as the source IDLs, not merely that it compiles.
 * Review-only; no ABI or normative admission claim. */
#include "oaif/model_metadata/model_metadata.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int checks = 0;

static void expect_str(const char *label, const char *actual, const char *expected) {
    checks++;
    if (actual == NULL || strcmp(actual, expected) != 0) {
        printf("model-metadata native semantic mismatch %s: %s\n", label, actual ? actual : "(null)");
        exit(1);
    }
}

static void expect_uint(const char *label, unsigned actual, unsigned expected) {
    checks++;
    if (actual != expected) {
        printf("model-metadata native semantic mismatch %s: %u != %u\n", label, actual, expected);
        exit(1);
    }
}

struct unit_row { const char *id; const char *quantity; const char *numerator; const char *denominator; };

/* Full physical-quantity unit table from idl/draft-physical-quantity-model-v1.json. */
static const struct unit_row UNITS[46] = {
    {"m", "length", "1", "1"},
    {"cm", "length", "1", "100"},
    {"mm", "length", "1", "1000"},
    {"km", "length", "1000", "1"},
    {"kg", "mass", "1", "1"},
    {"g", "mass", "1", "1000"},
    {"s", "duration", "1", "1"},
    {"ms", "duration", "1", "1000"},
    {"us", "duration", "1", "1000000"},
    {"ns", "duration", "1", "1000000000"},
    {"min", "duration", "60", "1"},
    {"h", "duration", "3600", "1"},
    {"A", "electric-current", "1", "1"},
    {"mA", "electric-current", "1", "1000"},
    {"K", "absolute-temperature", "1", "1"},
    {"degC", "absolute-temperature", "1", "1"},
    {"degF", "absolute-temperature", "5", "9"},
    {"delta-K", "temperature-difference", "1", "1"},
    {"delta-degC", "temperature-difference", "1", "1"},
    {"delta-degF", "temperature-difference", "5", "9"},
    {"mol", "amount", "1", "1"},
    {"cd", "luminous-intensity", "1", "1"},
    {"m-per-s", "speed", "1", "1"},
    {"km-per-h", "speed", "5", "18"},
    {"m-per-s2", "acceleration", "1", "1"},
    {"N", "force", "1", "1"},
    {"kN", "force", "1000", "1"},
    {"J", "energy", "1", "1"},
    {"kJ", "energy", "1000", "1"},
    {"Wh", "energy", "3600", "1"},
    {"kWh", "energy", "3600000", "1"},
    {"N-m", "torque", "1", "1"},
    {"W", "power", "1", "1"},
    {"kW", "power", "1000", "1"},
    {"Pa", "pressure", "1", "1"},
    {"kPa", "pressure", "1000", "1"},
    {"bar", "pressure", "100000", "1"},
    {"V", "voltage", "1", "1"},
    {"mV", "voltage", "1", "1000"},
    {"ohm", "resistance", "1", "1"},
    {"milliohm", "resistance", "1", "1000"},
    {"Hz", "frequency", "1", "1"},
    {"kHz", "frequency", "1000", "1"},
    {"one", "ratio", "1", "1"},
    {"percent", "ratio", "1", "100"},
    {"ppm", "ratio", "1", "1000000"}
};

/* Quantity ids from the same IDL, in declared order. */
static const char *const QUANTITIES[19] = {
    "length", "mass", "duration", "electric-current", "absolute-temperature",
    "temperature-difference", "amount", "luminous-intensity", "speed",
    "acceleration", "force", "energy", "torque", "power", "pressure",
    "voltage", "resistance", "frequency", "ratio"
};

/* Dimension order from the same IDL. */
static const char *const DIMENSIONS[7] = {
    "length", "mass", "time", "electric_current", "temperature", "amount",
    "luminous_intensity"
};

/* Rounding modes from idl/draft-floating-point-model-v1.json. */
static const char *const ROUNDING[6] = {
    "exact", "nearest-even", "nearest-away", "toward-zero", "toward-positive",
    "toward-negative"
};

/* Portable type ids/kinds, model 0 = portable-types-review/1 (9 types). */
static const char *const V1_IDS[9] = {
    "flag", "int32", "uint64", "ratio", "identity", "quality", "sample",
    "samples", "availability"
};
static const char *const V1_KINDS[9] = {
    "boolean", "integer", "integer", "rational", "identifier", "enum",
    "record", "sequence", "union"
};

/* Portable type ids/kinds, model 1 = portable-types-review/2 (17 types). */
static const char *const V2_IDS[17] = {
    "flag", "int32", "uint64", "ratio", "identity", "quality", "sample",
    "samples", "availability", "label", "payload", "nullable-int", "row",
    "matrix", "measurements", "flags", "frame"
};
static const char *const V2_KINDS[17] = {
    "boolean", "integer", "integer", "rational", "identifier", "enum",
    "record", "sequence", "union", "text", "bytes", "nullable", "array",
    "array", "map", "bitfield", "record"
};

/* Operation ids from idl/draft-common-outcome-model-v1.json, declared order. */
static const char *const OPERATIONS[24] = {
    "numeric.scale", "numeric.q16", "binary32.convert", "clock.project",
    "sequence.observe", "service.transition", "compatibility.negotiate",
    "governed-service.request", "negotiated.negotiate",
    "negotiated.admit-record", "negotiated.admit-encoded", "envelope.freshness",
    "envelope.register", "envelope.replace-epoch", "envelope.consume",
    "measurement.counter-delta", "diagnostic.correlate", "quantity.convert",
    "float.inspect", "float.from-rational", "float.convert", "float.to-integer",
    "types.admit", "types.assess-compatibility"
};

/* Contract ids from idl/draft-dependency-model-v1.json, declared order. */
static const char *const CONTRACTS[6] = {
    "app", "core", "telemetry", "cycle-a", "cycle-b", "leaf"
};

/* Model keys in sorted order (generator contract). */
static const char *const MODEL_KEYS[6] = {
    "common-outcomes", "dependency", "floating-point", "physical-quantity",
    "portable-types-1", "portable-types-2"
};

/* Cross-binding contract dump: "<unit-id> <numerator> <denominator>" per line,
 * every scale rendered as the decimal string the C API exposes. Run by
 * tests/test_model_metadata_bindings_semantics.py, which compares these exact
 * strings against the Python int tuple and the JavaScript BigInt tuple for all
 * 46 units. The C form is the wire form; no numeric conversion happens here. */
static int dump_scales(void) {
    unsigned count = oaif_model_metadata_unit_count();
    unsigned index;
    for (index = 0u; index < count; index++) {
        const char *id = oaif_model_metadata_unit_id(index);
        const char *numerator = oaif_model_metadata_unit_scale_numerator(index);
        const char *denominator = oaif_model_metadata_unit_scale_denominator(index);
        if (id == NULL || numerator == NULL || denominator == NULL) {
            printf("model-metadata scale dump: NULL at index %u\n", index);
            return 1;
        }
        printf("%s %s %s\n", id, numerator, denominator);
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "--scales") == 0) {
        return dump_scales();
    }
    if (argc != 1) {
        printf("model-metadata native test: usage: %s [--scales]\n", argv[0]);
        return 2;
    }
    expect_str("generator", OAIF_D07_GENERATOR, "model-metadata/1");
    expect_str("status", OAIF_D07_STATUS, "REVIEW_ONLY");
    expect_uint("model_count", oaif_model_metadata_model_count(), 6u);
    unsigned i;
    for (i = 0u; i < 6u; i++) {
        expect_str("model_key", oaif_model_metadata_model_key(i), MODEL_KEYS[i]);
    }
    expect_uint("model_key_range", oaif_model_metadata_model_key(6u) == NULL, 1u);

    expect_str("format_common_outcomes", oaif_model_metadata_model_format("common-outcomes"),
               "oaif.common-outcomes-review/1");
    expect_str("format_dependency", oaif_model_metadata_model_format("dependency"),
               "oaif.dependency-review/1");
    expect_str("format_floating_point", oaif_model_metadata_model_format("floating-point"),
               "oaif.floating-point-review/1");
    expect_str("format_physical_quantity", oaif_model_metadata_model_format("physical-quantity"),
               "oaif.physical-quantity-review/1");
    expect_str("format_portable_types_1", oaif_model_metadata_model_format("portable-types-1"),
               "oaif.portable-types-review/1");
    expect_str("format_portable_types_2", oaif_model_metadata_model_format("portable-types-2"),
               "oaif.portable-types-review/2");
    expect_uint("format_null_refused", oaif_model_metadata_model_format(NULL) == NULL, 1u);
    expect_uint("format_unknown_refused", oaif_model_metadata_model_format("nope") == NULL, 1u);

    expect_uint("v1_count_macro", OAIF_D07_PORTABLE_TYPES_V1_TYPE_COUNT, 9u);
    expect_uint("v2_count_macro", OAIF_D07_PORTABLE_TYPES_V2_TYPE_COUNT, 17u);
    expect_uint("v1_count_api", oaif_model_metadata_portable_type_count(0u), 9u);
    expect_uint("v2_count_api", oaif_model_metadata_portable_type_count(1u), 17u);
    expect_uint("v_count_range", oaif_model_metadata_portable_type_count(2u), 0u);
    for (i = 0u; i < 9u; i++) {
        expect_str("v1_id", oaif_model_metadata_portable_type_id(0u, i), V1_IDS[i]);
        expect_str("v1_kind", oaif_model_metadata_portable_type_kind(0u, i), V1_KINDS[i]);
    }
    for (i = 0u; i < 17u; i++) {
        expect_str("v2_id", oaif_model_metadata_portable_type_id(1u, i), V2_IDS[i]);
        expect_str("v2_kind", oaif_model_metadata_portable_type_kind(1u, i), V2_KINDS[i]);
    }
    expect_uint("v1_id_range", oaif_model_metadata_portable_type_id(0u, 9u) == NULL, 1u);
    expect_uint("v2_kind_range", oaif_model_metadata_portable_type_kind(1u, 17u) == NULL, 1u);

    expect_uint("quality_count_macro", OAIF_D07_QUALITY_MEMBER_COUNT, 3u);
    expect_uint("quality_count_api", oaif_model_metadata_quality_member_count(), 3u);
    expect_str("quality_0", oaif_model_metadata_quality_member(0u), "valid");
    expect_str("quality_1", oaif_model_metadata_quality_member(1u), "degraded");
    expect_str("quality_2", oaif_model_metadata_quality_member(2u), "unknown");
    expect_uint("quality_range", oaif_model_metadata_quality_member(3u) == NULL, 1u);

    expect_uint("rounding_count_macro", OAIF_D07_ROUNDING_MODE_COUNT, 6u);
    expect_uint("rounding_count_api", oaif_model_metadata_rounding_mode_count(), 6u);
    for (i = 0u; i < 6u; i++) {
        expect_str("rounding", oaif_model_metadata_rounding_mode(i), ROUNDING[i]);
    }
    expect_uint("rounding_range", oaif_model_metadata_rounding_mode(6u) == NULL, 1u);

    expect_uint("format_count_macro", OAIF_D07_FLOATING_POINT_FORMAT_COUNT, 3u);
    expect_uint("binary32_exponent_macro", OAIF_D07_BINARY32_EXPONENT_BITS, 8u);
    expect_uint("binary32_fraction_macro", OAIF_D07_BINARY32_FRACTION_BITS, 23u);
    expect_uint("binary32_bias_macro", OAIF_D07_BINARY32_BIAS, 127u);
    unsigned exponent = 0u, fraction = 0u, bias = 0u;
    expect_uint("binary32_ok", (unsigned)oaif_model_metadata_binary32_fields(&exponent, &fraction, &bias), 1u);
    expect_uint("binary32_exponent", exponent, 8u);
    expect_uint("binary32_fraction", fraction, 23u);
    expect_uint("binary32_bias", bias, 127u);
    expect_uint("binary32_null_exponent", (unsigned)oaif_model_metadata_binary32_fields(NULL, &fraction, &bias), 0u);
    expect_uint("binary32_null_bias", (unsigned)oaif_model_metadata_binary32_fields(&exponent, &fraction, NULL), 0u);

    expect_uint("dimension_count_macro", OAIF_D07_DIMENSION_COUNT, 7u);
    expect_uint("dimension_count_api", oaif_model_metadata_dimension_count(), 7u);
    for (i = 0u; i < 7u; i++) {
        expect_str("dimension", oaif_model_metadata_dimension(i), DIMENSIONS[i]);
    }
    expect_uint("dimension_range", oaif_model_metadata_dimension(7u) == NULL, 1u);

    expect_uint("quantity_count_macro", OAIF_D07_QUANTITY_COUNT, 19u);
    expect_uint("quantity_count_api", oaif_model_metadata_quantity_count(), 19u);
    for (i = 0u; i < 19u; i++) {
        expect_str("quantity", oaif_model_metadata_quantity_id(i), QUANTITIES[i]);
    }
    expect_uint("quantity_range", oaif_model_metadata_quantity_id(19u) == NULL, 1u);

    expect_uint("unit_count_macro", OAIF_D07_UNIT_COUNT, 46u);
    expect_uint("unit_count_api", oaif_model_metadata_unit_count(), 46u);
    for (i = 0u; i < 46u; i++) {
        expect_str("unit_id", oaif_model_metadata_unit_id(i), UNITS[i].id);
        expect_str("unit_quantity", oaif_model_metadata_unit_quantity(i), UNITS[i].quantity);
        expect_str("unit_numerator", oaif_model_metadata_unit_scale_numerator(i), UNITS[i].numerator);
        expect_str("unit_denominator", oaif_model_metadata_unit_scale_denominator(i), UNITS[i].denominator);
    }
    expect_uint("unit_range", oaif_model_metadata_unit_id(46u) == NULL, 1u);
    /* Documented storage contract (bindings/c/include/oaif/model_metadata/
     * model_metadata.h): accessors hand back pointers into static process-
     * lifetime tables and allocate nothing, so repeated calls for the same
     * index return the same object and nothing is owned by the caller. This
     * asserts identity across calls, not a measured lifetime. */
    expect_uint("unit_id_static",
                oaif_model_metadata_unit_id(0u) == oaif_model_metadata_unit_id(0u), 1u);
    expect_uint("unit_scale_static",
                oaif_model_metadata_unit_scale_numerator(45u)
                    == oaif_model_metadata_unit_scale_numerator(45u), 1u);
    expect_uint("model_key_static",
                oaif_model_metadata_model_key(0u) == oaif_model_metadata_model_key(0u), 1u);

    expect_uint("operation_count_macro", OAIF_D07_COMMON_OUTCOME_OPERATION_COUNT, 24u);
    expect_uint("operation_count_api", oaif_model_metadata_operation_count(), 24u);
    for (i = 0u; i < 24u; i++) {
        expect_str("operation", oaif_model_metadata_operation_id(i), OPERATIONS[i]);
    }
    expect_uint("operation_range", oaif_model_metadata_operation_id(24u) == NULL, 1u);

    expect_uint("contract_count_macro", OAIF_D07_DEPENDENCY_CONTRACT_COUNT, 6u);
    expect_uint("contract_count_api", oaif_model_metadata_contract_count(), 6u);
    for (i = 0u; i < 6u; i++) {
        expect_str("contract", oaif_model_metadata_contract_id(i), CONTRACTS[i]);
    }
    expect_uint("contract_range", oaif_model_metadata_contract_id(6u) == NULL, 1u);

    printf("model-metadata native semantic consistency OK (%d checks)\n", checks);
    return 0;
}
