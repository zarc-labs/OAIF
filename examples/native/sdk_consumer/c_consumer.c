// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/review_numeric.h"
#include "oaif/generated_envelope_metadata.h"
#include "oaif/counter_review.h"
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
    return 0;
}
