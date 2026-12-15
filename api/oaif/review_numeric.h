/* Draft source-level C binding. No approved API, ABI or normative admission. */
#ifndef OAIF_REVIEW_NUMERIC_H
#define OAIF_REVIEW_NUMERIC_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define OAIF_REVIEW_OK INT32_C(0)
#define OAIF_REVIEW_INVALID INT32_C(1)
#define OAIF_REVIEW_OVERFLOW INT32_C(2)

int32_t oaif_review_scale_i32(int32_t value, int32_t numerator,
                              int32_t denominator, int32_t *destination);
int32_t oaif_review_q16_multiply(int32_t a, int32_t b, int32_t *destination);
int32_t oaif_review_binary32_to_i32(uint32_t bits, int32_t *destination);
#ifdef __cplusplus
}
#endif
#endif
