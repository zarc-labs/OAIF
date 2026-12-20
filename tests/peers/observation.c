/* Original local review fixture. A pure unsigned observation transfer, no hardware
 * connection, device control, scheduling or shared-address assumptions. */
#include <stddef.h>
#include <stdint.h>

/* NATC-03: the Python side treats the observation as a 4-byte unsigned
 * word, so pin that here at compile time instead of trusting the ABI. */
_Static_assert(sizeof(uint32_t) == 4,
               "oaif_observation transfers a 4-byte unsigned word");

uint32_t oaif_observation(uint32_t source_value) {
    return source_value;
}
