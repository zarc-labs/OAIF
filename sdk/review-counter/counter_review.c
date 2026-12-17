// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/counter_review.h"
#include <limits.h>
#if CHAR_BIT != 8
#error "Review codec requires eight-bit bytes"
#endif
static void put64(uint8_t *out, uint64_t value) {
    for (unsigned i = 0; i < 8; ++i)
        out[i] = (uint8_t)(value >> (56u - 8u*i));
}
static uint64_t get64(const uint8_t *data) {
    uint64_t result = 0;
    for (unsigned i = 0; i < 8; ++i)
        result = (result << 8) | data[i];
    return result;
}
int oaif_counter_review_encode(uint64_t sequence, const int64_t *value,
                               uint8_t *out, size_t capacity, size_t *written) {
    size_t size = value ? OAIF_COUNTER_REVIEW_PRESENT_SIZE : OAIF_COUNTER_REVIEW_ABSENT_SIZE;
    if (!out || !written || capacity < size) return OAIF_COUNTER_REFUSED;
    out[0] = (uint8_t)(value ? OAIF_COUNTER_REVIEW_PRESENT_TAG : OAIF_COUNTER_REVIEW_ABSENT_TAG);
    put64(out + 1, sequence);
    if (value) put64(out + 9, (uint64_t)*value);
    *written = size;
    return OAIF_COUNTER_OK;
}
int oaif_counter_review_decode(const uint8_t *data, size_t size,
                               oaif_counter_review_sample *out) {
    if (!data || !out || (size != OAIF_COUNTER_REVIEW_ABSENT_SIZE &&
                          size != OAIF_COUNTER_REVIEW_PRESENT_SIZE)) return OAIF_COUNTER_REFUSED;
    if (!((data[0] == OAIF_COUNTER_REVIEW_ABSENT_TAG && size == OAIF_COUNTER_REVIEW_ABSENT_SIZE) ||
          (data[0] == OAIF_COUNTER_REVIEW_PRESENT_TAG && size == OAIF_COUNTER_REVIEW_PRESENT_SIZE)))
        return OAIF_COUNTER_REFUSED;
    oaif_counter_review_sample sample;
    sample.sequence = get64(data + 1);
    sample.available = (uint8_t)(data[0] == OAIF_COUNTER_REVIEW_PRESENT_TAG);
    sample.value = 0;
    if (sample.available) {
        uint64_t bits = get64(data + 9);
        sample.value = bits <= (uint64_t)INT64_MAX ? (int64_t)bits :
                       -INT64_C(1) - (int64_t)(UINT64_MAX - bits);
    }
    *out = sample;
    return OAIF_COUNTER_OK;
}
