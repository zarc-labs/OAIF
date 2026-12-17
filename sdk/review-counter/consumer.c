// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
#include "oaif/counter_review.h"
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failure line %d\n", __LINE__); return 1; } } while (0)
typedef struct { uint64_t sequence; int64_t value; int available; size_t size; uint8_t bytes[17]; } fixture;
static const fixture cases[] = {
    {UINT64_C(0), INT64_C(0), 1, 17, {0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00}},
    {UINT64_C(0), 0, 0, 9, {0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00}},
    {UINT64_C(18446744073709551615), INT64_C(9223372036854775807), 1, 17, {0x01,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0x7f,0xff,0xff,0xff,0xff,0xff,0xff,0xff}},
    {UINT64_C(1), INT64_MIN, 1, 17, {0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x80,0x00,0x00,0x00,0x00,0x00,0x00,0x00}},
    {UINT64_C(2), -INT64_C(1), 1, 17, {0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x02,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff}},
    {UINT64_C(9007199254740993), INT64_C(9007199254740993), 1, 17, {0x01,0x00,0x20,0x00,0x00,0x00,0x00,0x00,0x01,0x00,0x20,0x00,0x00,0x00,0x00,0x00,0x01}},
    {UINT64_C(72623859790382856), INT64_C(72623859790382856), 1, 17, {0x01,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08}},
    {UINT64_C(18446744073709551615), 0, 0, 9, {0x00,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff}},
};
int main(void) {
    for (size_t i = 0; i < sizeof(cases)/sizeof(cases[0]); ++i) {
        const fixture *f = &cases[i];
        uint8_t bytes[17];
        memset(bytes, 0xA5, sizeof(bytes));
        size_t written = 99;
        const int64_t *value = f->available ? &f->value : NULL;
        CHECK(oaif_counter_review_encode(f->sequence, value, bytes, f->size, &written) == OAIF_COUNTER_OK);
        CHECK(written == f->size && memcmp(bytes, f->bytes, written) == 0);
        if (!f->available) CHECK(bytes[9] == 0xA5);
        oaif_counter_review_sample result = {0, 0, 0};
        CHECK(oaif_counter_review_decode(bytes, written, &result) == OAIF_COUNTER_OK);
        CHECK(result.sequence == f->sequence && result.available == f->available &&
              result.value == (f->available ? f->value : 0));
        memset(bytes, 0xA5, sizeof(bytes));
        written = 99;
        CHECK(oaif_counter_review_encode(f->sequence, value, bytes, f->size-1, &written) == OAIF_COUNTER_REFUSED);
        CHECK(written == 99);
        for (size_t j = 0; j < sizeof(bytes); ++j) CHECK(bytes[j] == 0xA5);
        result.sequence = 42; result.available = 1; result.value = -7;
        CHECK(oaif_counter_review_decode(f->bytes, f->size-1, &result) == OAIF_COUNTER_REFUSED);
        CHECK(result.sequence == 42 && result.available == 1 && result.value == -7);
    }
    uint8_t invalid[9] = {2};
    oaif_counter_review_sample result = {42, 1, -7};
    CHECK(oaif_counter_review_decode(invalid, sizeof(invalid), &result) == OAIF_COUNTER_REFUSED);
    CHECK(result.sequence == 42 && result.available == 1 && result.value == -7);
    size_t written = 99;
    CHECK(oaif_counter_review_encode(0, NULL, NULL, 9, &written) == OAIF_COUNTER_REFUSED && written == 99);
    CHECK(oaif_counter_review_decode(NULL, 9, &result) == OAIF_COUNTER_REFUSED);
    puts("8 binary fixtures plus refusal preservation passed");
    return 0;
}
