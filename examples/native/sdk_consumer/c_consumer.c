// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/review_numeric.h"
#include "oaif/generated_envelope_metadata.h"
#include "oaif/counter_review.h"
#include "oaif/model_metadata/model_metadata.h"
#include <string.h>
int main(void)
{
    int32_t value = 42;
    if (OAIF_REVIEW_ENVELOPE_VALUE_MAX != UINT32_C(1000000)) return 1;
    if (oaif_review_scale_i32(-1, 1, 2, &value) != OAIF_REVIEW_OK || value != -1) return 2;
    if (oaif_review_scale_i32(1, 1, 0, &value) != OAIF_REVIEW_INVALID || value != -1) return 3;
    uint8_t bytes[17];
    size_t written = 0;
    int64_t counter = INT64_MIN;
    oaif_counter_review_sample decoded = {0, 0, 0};
    if (oaif_counter_review_encode(UINT64_MAX, &counter, bytes, sizeof(bytes), &written)
            != OAIF_COUNTER_OK || written != 17) return 4;
    if (oaif_counter_review_decode(bytes, written, &decoded) != OAIF_COUNTER_OK ||
            decoded.sequence != UINT64_MAX || decoded.available != 1 || decoded.value != counter) return 5;
    if (oaif_counter_review_decode(bytes, written - 1, &decoded) != OAIF_COUNTER_REFUSED ||
            decoded.sequence != UINT64_MAX || decoded.available != 1 || decoded.value != counter) return 6;
    /* Installed model_metadata component (OAIF-B01): the imported target linked, the
     * installed header resolved, and the generated tables are reachable. */
    if (oaif_model_metadata_model_count() != 6u) return 7;
    if (strcmp(oaif_model_metadata_model_format("portable-types-2"),
               "oaif.portable-types-review/2") != 0) return 8;
    if (oaif_model_metadata_model_format("no-such-model") != NULL) return 9;
    if (oaif_model_metadata_model_key(6u) != NULL) return 10;
    /* Documented numeric contract (OAIF-B04): unit scales arrive as exact decimal
     * strings straight from the installed static tables, with no numeric conversion. */
    unsigned ppm = 45u;
    if (strcmp(oaif_model_metadata_unit_id(ppm), "ppm") != 0) return 11;
    if (strcmp(oaif_model_metadata_unit_scale_numerator(ppm), "1") != 0) return 12;
    if (strcmp(oaif_model_metadata_unit_scale_denominator(ppm), "1000000") != 0) return 13;
    if (oaif_model_metadata_unit_id(46u) != NULL) return 14;
    /* Output contract of the numeric review API: a refusal leaves *destination
     * exactly as the caller supplied it (api/oaif/review_numeric.h). */
    value = INT32_C(123456789);
    if (oaif_review_binary32_to_i32(UINT32_C(0x7f800000), &value) != OAIF_REVIEW_INVALID
            || value != INT32_C(123456789)) return 15;
    if (oaif_review_scale_i32(1, 1, 1, NULL) != OAIF_REVIEW_INVALID) return 16;
    return 0;
}
