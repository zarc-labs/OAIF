/* Review-only native example; not a public ABI. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *scale(int32_t value, int32_t numerator, int32_t denominator,
                         int32_t *destination)
{
    if (denominator <= 0 || destination == NULL) return "INVALID";
    const int64_t product = (int64_t)value * (int64_t)numerator;
    const uint64_t magnitude = (uint64_t)(product < 0 ? -product : product);
    const uint64_t divisor = (uint64_t)denominator;
    uint64_t rounded = magnitude / divisor;
    if (magnitude % divisor >= (divisor + 1u) / 2u) ++rounded;
    const uint64_t bound = product < 0 ? UINT64_C(2147483648) : UINT64_C(2147483647);
    if (rounded > bound) return "OVERFLOW";
    const int64_t signed_result = product < 0 ? -(int64_t)rounded : (int64_t)rounded;
    *destination = (int32_t)signed_result;
    return "OK";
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

int main(int argc, char **argv)
{
    int32_t destination = INT32_C(123456789);
    int32_t a, b, d = 65536;
    const char *status = "INVALID";
    if (argc == 5 && strcmp(argv[1], "scale") == 0 &&
        parse(argv[2], &a) && parse(argv[3], &b) && parse(argv[4], &d)) {
        status = scale(a, b, d, &destination);
    } else if (argc == 4 && strcmp(argv[1], "q16") == 0 &&
               parse(argv[2], &a) && parse(argv[3], &b)) {
        status = scale(a, b, d, &destination);
    }
    printf("%s %" PRId32 "\n", status, destination);
    return 0;
}
