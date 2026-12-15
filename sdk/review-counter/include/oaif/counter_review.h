/* Source-level review binding for fixed big-endian counter sample 0.1.0. */
#ifndef OAIF_REVIEW_COUNTER_H
#define OAIF_REVIEW_COUNTER_H
#include <stddef.h>
#include <stdint.h>
#include "counter_metadata.h"
#ifdef __cplusplus
extern "C" {
#endif
#define OAIF_COUNTER_OK 0
#define OAIF_COUNTER_REFUSED 1
typedef struct {
    uint64_t sequence;
    uint8_t available;
    int64_t value;
} oaif_counter_review_sample;
/* NULL value means unavailable. Buffers and output objects must be valid,
 * writable where applicable, and mutually disjoint. Refusal preserves outputs.
 * No allocation; caller owns all storage. Struct layout is NOT wire format.
 * An absent decoded value is a zero placeholder and must not be consumed. */
int oaif_counter_review_encode(uint64_t sequence, const int64_t *value,
                               uint8_t *out, size_t capacity, size_t *written);
int oaif_counter_review_decode(const uint8_t *data, size_t size,
                               oaif_counter_review_sample *out);
#ifdef __cplusplus
}
#endif
#endif
