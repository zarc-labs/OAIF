/* Original local review fixture. A pure unsigned observation transfer, no hardware
 * connection, device control, scheduling or shared-address assumptions. */
#include <stdint.h>
uint32_t oaif_observation(uint32_t source_value) {
    return source_value;
}
