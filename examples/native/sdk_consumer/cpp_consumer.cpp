// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/review_numeric.h"
#include "oaif/counter_review.h"
#include <cstdint>
int main() {
    int32_t result = 42;
    if (oaif_review_scale_i32(1,1,2,&result) != OAIF_REVIEW_OK || result != 1) return 1;
    if (oaif_review_q16_multiply(INT32_MAX,131072,&result) != OAIF_REVIEW_OVERFLOW || result != 1) return 2;
    if (oaif_review_binary32_to_i32(UINT32_C(0xbf000000),&result) != OAIF_REVIEW_OK || result != -1) return 3;
    if (oaif_review_binary32_to_i32(UINT32_C(0x7f800000),&result) != OAIF_REVIEW_INVALID || result != -1) return 4;
    if (oaif_review_scale_i32(1,1,1,nullptr) != OAIF_REVIEW_INVALID) return 5;
    uint8_t bytes[9] = {};
    size_t written = 0;
    oaif_counter_review_sample decoded = {0, 1, -1};
    if (oaif_counter_review_encode(UINT64_C(9007199254740993), nullptr, bytes, sizeof(bytes), &written)
            != OAIF_COUNTER_OK || written != 9) return 6;
    if (oaif_counter_review_decode(bytes, written, &decoded) != OAIF_COUNTER_OK ||
            decoded.sequence != UINT64_C(9007199254740993) || decoded.available != 0 || decoded.value != 0) return 7;
    written = 99;
    if (oaif_counter_review_encode(0, nullptr, bytes, 8, &written) != OAIF_COUNTER_REFUSED || written != 99) return 8;
    return 0;
}
