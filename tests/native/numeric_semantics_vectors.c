// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/* numeric-semantics numerical and quantity semantics C11 evaluator (review only).
 *
 * C implementation of the draft.oaif.d03-numeric-semantics/1
 * vector protocol shared with conformance/numeric_semantics_vectors.py,
 * conformance/check-numeric-semantics-vectors.mjs and
 * tests/native/numeric_semantics_vectors.cpp. One normative vector set, four
 * evaluators authored in one campaign; each vector carries ONE
 * specification-derived expectation replicated per language, so agreement is a
 * consistency check rather than independent verification. The exact agreement is
 * asserted by tests/test_numeric_semantics_vectors.py.
 * No normative admission and no IEEE-754 conformance claim beyond what the
 * executed vectors prove.
 *
 * Usage: d03_numeric_vectors <flattened-vector-file>
 *
 * Each input line is "<id> <op> <argument>..." (space separated; comment
 * lines start with '#'). Each output line is "<id> <STATUS> <value>" where
 * <value> is a decimal integer (integer operations), 16 lowercase hex digits
 * of the big-endian IEEE 754 binary64 bits (binary64 operations), or "null".
 *
 * Build: gcc -std=c11 -Wall -Wextra -Werror -pedantic
 *        tests/native/numeric_semantics_vectors.c -o d03_numeric_vectors
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define D03_TOKEN_LIMIT 8
#define D03_LINE_LIMIT 512

static int parse_int32(const char *text, int32_t *out)
{
    char *end = NULL;
    long long parsed = strtoll(text, &end, 10);
    if (end == text || *end != '\0' || parsed < INT32_MIN || parsed > INT32_MAX)
        return 0;
    *out = (int32_t)parsed;
    return 1;
}

static int parse_int64(const char *text, int64_t *out)
{
    char *end = NULL;
    long long parsed = strtoll(text, &end, 10);
    if (end == text || *end != '\0')
        return 0;
    *out = (int64_t)parsed;
    return 1;
}

static int mode_known(const char *mode)
{
    return strcmp(mode, "half_away") == 0 || strcmp(mode, "half_even") == 0 ||
           strcmp(mode, "floor") == 0 || strcmp(mode, "ceil") == 0;
}

/* Round the exact rational p/d (d > 0) to an integer; floor quotient q with
 * remainder r satisfies 0 <= r < d. Mirrors the Python/JS reference rules. */
static int64_t round_exact(int64_t p, int64_t d, const char *mode)
{
    int64_t q = p / d;
    int64_t r = p % d;
    if (r != 0 && r < 0) {
        q -= 1;
        r = p - q * d; /* floor remainder: 0 <= r < d */
    }
    if (strcmp(mode, "floor") == 0)
        return q;
    if (strcmp(mode, "ceil") == 0)
        return r == 0 ? q : q + 1;
    int64_t twice = 2 * r;
    if (twice < d)
        return q;
    if (twice > d)
        return q + 1;
    if (strcmp(mode, "half_even") == 0)
        return (q % 2 == 0) ? q : q + 1;
    return p >= 0 ? q + 1 : q; /* half_away */
}

static void print_integer(const char *id, const char *status, int64_t value, int has_value)
{
    if (has_value)
        printf("%s %s %lld\n", id, status, (long long)value);
    else
        printf("%s %s null\n", id, status);
}

static void print_bits(const char *id, double value)
{
    uint64_t raw;
    memcpy(&raw, &value, sizeof raw); /* canonical bits on either endianness */
    printf("%s OK ", id);
    for (int i = 0; i < 8; ++i)
        printf("%02x", (unsigned)((raw >> (56 - 8 * i)) & 0xFFu));
    printf("\n");
}

static void evaluate(const char *id, const char *op, char **args, int count)
{
    int32_t a = 0, b = 0, d = 0;
    if (strcmp(op, "fixed_scale") == 0 && count == 4 &&
        parse_int32(args[0], &a) && parse_int32(args[1], &b) &&
        parse_int32(args[2], &d) && mode_known(args[3])) {
        if (d <= 0) {
            print_integer(id, "INVALID", 0, 0);
            return;
        }
        int64_t result = round_exact((int64_t)a * (int64_t)b, (int64_t)d, args[3]);
        if (result < INT32_MIN || result > INT32_MAX)
            print_integer(id, "OVERFLOW", 0, 0);
        else
            print_integer(id, "OK", result, 1);
        return;
    }
    if (strcmp(op, "fixed_scale") == 0 && count == 4) {
        print_integer(id, "INVALID", 0, 0);
        return;
    }
    if (strcmp(op, "q16_mul") == 0 && count == 2 &&
        parse_int32(args[0], &a) && parse_int32(args[1], &b)) {
        int64_t result = round_exact((int64_t)a * (int64_t)b, 65536, "half_away");
        if (result < INT32_MIN || result > INT32_MAX)
            print_integer(id, "OVERFLOW", 0, 0);
        else
            print_integer(id, "OK", result, 1);
        return;
    }
    if ((strcmp(op, "sat_add") == 0 || strcmp(op, "sat_mul") == 0) && count == 2 &&
        parse_int32(args[0], &a) && parse_int32(args[1], &b)) {
        int64_t total = strcmp(op, "sat_add") == 0
                            ? (int64_t)a + (int64_t)b
                            : (int64_t)a * (int64_t)b;
        if (total < INT32_MIN)
            print_integer(id, "SATURATED", INT32_MIN, 1);
        else if (total > INT32_MAX)
            print_integer(id, "SATURATED", INT32_MAX, 1);
        else
            print_integer(id, "OK", total, 1);
        return;
    }
    if ((strcmp(op, "sat_add") == 0 || strcmp(op, "sat_mul") == 0) && count == 2) {
        print_integer(id, "INVALID", 0, 0);
        return;
    }
    if (strcmp(op, "f64_exact") == 0 && count == 1) {
        int64_t n = 0;
        if (!parse_int64(args[0], &n)) {
            print_integer(id, "INVALID", 0, 0);
            return;
        }
        uint64_t magnitude = n < 0 ? (uint64_t)(-(n + 1)) + 1u : (uint64_t)n;
        if (magnitude <= UINT64_C(9007199254740992)) /* 2^53 */
            print_bits(id, (double)n);
        else
            printf("%s NOT_EXACT null\n", id);
        return;
    }
    if ((strcmp(op, "celsius_to_fahrenheit") == 0 || strcmp(op, "km_to_miles") == 0) &&
        count == 1) {
        char *end = NULL;
        double x = strtod(args[0], &end); /* C99 hexadecimal float form */
        if (end == args[0] || *end != '\0') {
            print_integer(id, "INVALID", 0, 0);
            return;
        }
        if (strcmp(op, "celsius_to_fahrenheit") == 0)
            print_bits(id, x * 9.0 / 5.0 + 32.0);
        else
            /* The international mile is exactly 1.609344 km, so kilometres to
             * miles divides by that factor (multiplying converts the other way). */
            print_bits(id, x / 1.609344);
        return;
    }
    fprintf(stderr, "numeric-semantics: unsupported vector line: %s %s\n", id, op);
    exit(2);
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: d03_numeric_vectors <flattened-vector-file>\n");
        return 2;
    }
    FILE *stream = fopen(argv[1], "r");
    if (stream == NULL) {
        fprintf(stderr, "numeric-semantics: cannot open %s\n", argv[1]);
        return 2;
    }
    char line[D03_LINE_LIMIT];
    int evaluated = 0;
    while (fgets(line, sizeof line, stream) != NULL) {
        char *save = line;
        char *fields[D03_TOKEN_LIMIT];
        int count = 0;
        char *token = strtok(save, " \r\n");
        while (token != NULL && count < D03_TOKEN_LIMIT) {
            fields[count++] = token;
            token = strtok(NULL, " \r\n");
        }
        if (count == 0 || fields[0][0] == '#')
            continue;
        if (count < 2) {
            fprintf(stderr, "numeric-semantics: malformed vector line\n");
            fclose(stream);
            return 2;
        }
        evaluate(fields[0], fields[1], fields + 2, count - 2);
        evaluated += 1;
    }
    fclose(stream);
    printf("# numeric-semantics C vectors evaluated: %d\n", evaluated);
    return 0;
}
