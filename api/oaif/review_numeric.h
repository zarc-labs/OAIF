/* Draft source-level C binding. No approved API, ABI or normative admission. */
#ifndef OAIF_REVIEW_NUMERIC_H
#define OAIF_REVIEW_NUMERIC_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Outcome codes. Every function below returns one of these three values; 0 is
 * the only success. A caller must treat any non-zero return as "no result". */
#define OAIF_REVIEW_OK INT32_C(0)
#define OAIF_REVIEW_INVALID INT32_C(1)
#define OAIF_REVIEW_OVERFLOW INT32_C(2)

/* Ownership and error-state contract for this header (same style as
 * sdk/review-counter/include/oaif/counter_review.h):
 *   - The caller owns every object passed in, including *destination. Nothing
 *     here allocates, frees, retains or repoints any storage, so no pointer
 *     written by these functions needs to be released. Scalar arguments are
 *     taken by value, so *destination is the only object a call can write.
 *   - *destination is written ONLY on OAIF_REVIEW_OK. On OAIF_REVIEW_INVALID or
 *     OAIF_REVIEW_OVERFLOW it is left exactly as the caller supplied it, so a
 *     caller can distinguish a refused call from a result by the return code
 *     alone and never has to discard a poisoned value. A NULL destination is
 *     refused as OAIF_REVIEW_INVALID; it is never dereferenced.
 *   - These functions are pure: no global or thread-local state, no static
 *     mutable data, no errno use, no I/O. They are therefore safe to call
 *     concurrently from several threads on distinct arguments. No _Atomic type
 *     appears in this header and no atomicity, ordering or lock-free property
 *     is asserted for caller-owned storage.
 *   - Alignment: arguments are ordinary int32_t/uint32_t objects with no
 *     representation beyond their C type. No packed, bitfield or wire layout is
 *     declared or implied; struct layouts elsewhere in this SDK are NOT wire
 *     format either.
 *   - ABI: source-level review binding only. No binary ABI, platform support or
 *     production qualification is asserted here (see the disclaimer in
 *     CMakeLists.txt).
 *
 * Rounding is half-away-from-zero on the exact rational product; the intermediate
 * product is computed in int64_t so no rounding or overflow happens before the
 * final range check against int32_t. */
int32_t oaif_review_scale_i32(int32_t value, int32_t numerator,
                              int32_t denominator, int32_t *destination);
/* Equivalent to oaif_review_scale_i32(a, b, 65536, destination); the same
 * destination-preservation and ownership contract applies. */
int32_t oaif_review_q16_multiply(int32_t a, int32_t b, int32_t *destination);
/* Convert IEEE 754 binary32 bit patterns to int32_t with half-away-from-zero
 * rounding. NaN payloads are not inspected: any pattern with an all-ones biased
 * exponent (infinity or NaN) is refused as OAIF_REVIEW_INVALID, a zero or
 * subnormal magnitude converts to 0 as OAIF_REVIEW_OK, and a finite magnitude
 * outside int32_t is refused as OAIF_REVIEW_OVERFLOW. *destination is written
 * only on OAIF_REVIEW_OK. No floating-point environment is read or modified and
 * no FPU is required: the argument is an integer bit pattern. */
int32_t oaif_review_binary32_to_i32(uint32_t bits, int32_t *destination);
#ifdef __cplusplus
}
#endif
#endif
