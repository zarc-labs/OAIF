// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/review_numeric.h"
#include <cstdint>
int main() {
    int32_t result = 42;
    if (oaif_review_scale_i32(1,1,2,&result) != OAIF_REVIEW_OK || result != 1) return 1;
    if (oaif_review_q16_multiply(INT32_MAX,131072,&result) != OAIF_REVIEW_OVERFLOW || result != 1) return 2;
    if (oaif_review_binary32_to_i32(UINT32_C(0xbf000000),&result) != OAIF_REVIEW_OK || result != -1) return 3;
    if (oaif_review_binary32_to_i32(UINT32_C(0x7f800000),&result) != OAIF_REVIEW_INVALID || result != -1) return 4;
    if (oaif_review_scale_i32(1,1,1,nullptr) != OAIF_REVIEW_INVALID) return 5;
    return 0;
}
