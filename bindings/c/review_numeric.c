/* Draft C binding implementation. */
#include "oaif/review_numeric.h"
#include <stddef.h>

int32_t oaif_review_scale_i32(int32_t value, int32_t numerator, int32_t denominator,
                         int32_t *destination)
{
    if (denominator <= 0 || destination == NULL) return OAIF_REVIEW_INVALID;
    const int64_t product = (int64_t)value * (int64_t)numerator;
    const uint64_t magnitude = (uint64_t)(product < 0 ? -product : product);
    const uint64_t divisor = (uint64_t)denominator;
    uint64_t rounded = magnitude / divisor;
    if (magnitude % divisor >= (divisor + 1u) / 2u) ++rounded;
    const uint64_t bound = product < 0 ? UINT64_C(2147483648) : UINT64_C(2147483647);
    if (rounded > bound) return OAIF_REVIEW_OVERFLOW;
    const int64_t signed_result = product < 0 ? -(int64_t)rounded : (int64_t)rounded;
    *destination = (int32_t)signed_result;
    return OAIF_REVIEW_OK;
}

int32_t oaif_review_q16_multiply(int32_t a, int32_t b, int32_t *destination)
{
    return oaif_review_scale_i32(a, b, INT32_C(65536), destination);
}

int32_t oaif_review_binary32_to_i32(uint32_t bits, int32_t *destination)
{
    if (destination == NULL) return OAIF_REVIEW_INVALID;
    const uint32_t exp = (bits >> 23) & UINT32_C(255);
    const int negative = (bits >> 31) != 0;
    uint64_t magnitude = (uint64_t)(bits & UINT32_C(0x7fffff));
    if (exp == 255u) return OAIF_REVIEW_INVALID;
    if (exp < 126u) {
        *destination = 0;
        return OAIF_REVIEW_OK;
    }
    magnitude += UINT64_C(0x800000);
    if (exp > 158u) return OAIF_REVIEW_OVERFLOW;
    if (exp >= 150u) {
        magnitude <<= (exp - 150u);
    } else {
        const uint32_t shift = 150u - exp;
        const uint64_t divisor = UINT64_C(1) << shift;
        const uint64_t remainder = magnitude % divisor;
        magnitude = magnitude / divisor + (remainder >= divisor / 2u);
    }
    if (magnitude > (negative ? UINT64_C(2147483648) : UINT64_C(2147483647)))
        return OAIF_REVIEW_OVERFLOW;
    *destination = (int32_t)(negative ? -(int64_t)magnitude : (int64_t)magnitude);
    return OAIF_REVIEW_OK;
}
