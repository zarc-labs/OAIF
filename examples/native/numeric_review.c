// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/* Review-only native example; not a public ABI. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "oaif/review_numeric.h"

static const char *label(int32_t status)
{
    return status == OAIF_REVIEW_OK ? "OK" :
           status == OAIF_REVIEW_OVERFLOW ? "OVERFLOW" : "INVALID";
}

static int parse(const char *text, int32_t *out)
{
    char *end = NULL;
    errno = 0;
    intmax_t n = strtoimax(text, &end, 10);
    if (errno || end == text || *end != '\0' || n < INT32_MIN || n > INT32_MAX)
        return 0;
    *out = (int32_t)n;
    return 1;
}

static int parse_bits(const char *text, uint32_t *out)
{
    char *end = NULL;
    errno = 0;
    if (*text == '-') return 0;
    uintmax_t value = strtoumax(text, &end, 10);
    if (errno || end == text || *end != '\0' || value > UINT32_MAX) return 0;
    *out = (uint32_t)value;
    return 1;
}

int main(int argc, char **argv)
{
    int32_t destination = INT32_C(123456789);
    int32_t a, b, d = 65536;
    const char *status = "INVALID";
    if (argc == 5 && strcmp(argv[1], "scale") == 0 &&
        parse(argv[2], &a) && parse(argv[3], &b) && parse(argv[4], &d)) {
        status = label(oaif_review_scale_i32(a, b, d, &destination));
    } else if (argc == 4 && strcmp(argv[1], "q16") == 0 &&
               parse(argv[2], &a) && parse(argv[3], &b)) {
        status = label(oaif_review_q16_multiply(a, b, &destination));
    }
    else if (argc == 3 && strcmp(argv[1], "binary32") == 0) {
        uint32_t bits;
        if (parse_bits(argv[2], &bits))
            status = label(oaif_review_binary32_to_i32(bits, &destination));
    }
    printf("%s %" PRId32 "\n", status, destination);
    return 0;
}
