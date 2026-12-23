/* Original offline frame fixture. Never opens a socket or addresses a vehicle.
 *
 * Layout policy: every size and offset this file relies on across the language
 * boundary is pinned by a _Static_assert measured from the pinned kernel uapi
 * headers, so a header generation that moves a field fails the build instead of
 * silently changing the frame (NATC-01, NATC-03). Profile 2 is assembled into an
 * explicit fixed buffer field by field: no write goes through, and no copy reads
 * past, a declared object, whichever generation of struct canxl_frame the header
 * carries. Bounds are enforced as bounds (NATC-05, PERF-08): the exact frame size
 * is accepted, one byte below it is refused, and the capacity ceiling mirrors the
 * Python publication bound in oaif/contract.py so the C and Python bounds agree.
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <linux/can.h>
#include <linux/if_ether.h>

/* Mirror of the Python publication bound (oaif/contract.py MAX_BYTES = 1_048_576).
 * The C peer refuses a capacity above the same bound the Python layer enforces on
 * artifacts, so the enforced bound is one bound, not two (PERF-08). */
#define OAIF_FRAME_MAX_CAPACITY ((size_t)1048576)

/* The named refusal: no bytes were produced. Zero is the only value the ctypes
 * caller in tools/native.py can treat as "no frame", so every refusal path --
 * unknown profile, null destination, capacity below the frame, capacity above the
 * ceiling -- returns this (NATC-05). */
#define OAIF_FRAME_REFUSED ((size_t)0)

/* Compile-time pins for every cross-language layout assumption (NATC-01, NATC-03).
 * The values are the kernel uapi layout that tools/native.py's expected-frame
 * constants mirror byte for byte. */
_Static_assert(sizeof(struct canfd_frame) == 72, "canfd_frame must stay 72 bytes");
_Static_assert(offsetof(struct canfd_frame, data) == 8, "canfd_frame.data must stay at offset 8");
_Static_assert(offsetof(struct canxl_frame, prio) == 0, "canxl_frame.prio must stay at offset 0");
_Static_assert(offsetof(struct canxl_frame, flags) == 4, "canxl_frame.flags must stay at offset 4");
_Static_assert(offsetof(struct canxl_frame, sdt) == 5, "canxl_frame.sdt must stay at offset 5");
_Static_assert(offsetof(struct canxl_frame, len) == 6, "canxl_frame.len must stay at offset 6");
_Static_assert(offsetof(struct canxl_frame, af) == 8, "canxl_frame.af must stay at offset 8");
_Static_assert(offsetof(struct canxl_frame, data) == 12, "canxl_frame.data must stay at offset 12");
_Static_assert(sizeof(struct canxl_frame) >= offsetof(struct canxl_frame, data) + 64,
               "canxl_frame must declare at least the 64-byte payload this fixture copies");
_Static_assert(sizeof(struct ethhdr) == 14, "ethhdr must stay 14 bytes");
_Static_assert(offsetof(struct ethhdr, h_proto) == 12, "ethhdr.h_proto must stay at offset 12");
_Static_assert(ETH_ZLEN == 60, "ETH_ZLEN must stay 60");

static void little(uint8_t *p, uint32_t v) {
    for (size_t i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (i * 8));
}
static void little16(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8);
}
static void big(uint8_t *p, uint32_t v) {
    for (size_t i = 0; i < 4; i++) p[i] = (uint8_t)(v >> ((3 - i) * 8));
}
static void big16(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v >> 8); p[1] = (uint8_t)v;
}
/* Profile 1: native Linux CAN FD user-space struct (not bus bitstream).
 * Profile 2: native Linux CAN XL header plus 64-byte synthetic data.
 * Profile 3: Ethernet local experimental header/data; no preamble/FCS.
 */
size_t oaif_frame(unsigned profile, uint32_t value, uint8_t *dst, size_t capacity) {
    /* size_t throughout the boundary; the ceiling refusal is the explicit overflow
     * guard, and no arithmetic below can overflow because every extent is a
     * compile-time constant (NATC-05). */
    if (!dst || capacity > OAIF_FRAME_MAX_CAPACITY) return OAIF_FRAME_REFUSED;
    if (profile == 1) {
        struct canfd_frame f = {0};
        f.can_id = 0x100; f.len = 12; f.flags = CANFD_FDF;
        little(f.data, value);
        if (capacity < sizeof(f)) return OAIF_FRAME_REFUSED;
        memcpy(dst, &f, sizeof(f)); return sizeof(f);
    }
    if (profile == 2) {
        /* Explicit fixed buffer assembled field by field at the offsets pinned
         * above. struct canxl_frame's payload member is never written through or
         * copied past, so the fixture stays inside a declared object whichever
         * generation of the uapi header is pinned (NATC-01). */
        size_t used = offsetof(struct canxl_frame, data) + 64;
        uint8_t f[offsetof(struct canxl_frame, data) + 64] = {0};
        little(f + offsetof(struct canxl_frame, prio), 0x100);
        f[offsetof(struct canxl_frame, flags)] = (uint8_t)CANXL_XLF;
        f[offsetof(struct canxl_frame, sdt)] = 0;
        little16(f + offsetof(struct canxl_frame, len), 64);
        /* af stays zero; the payload tail stays zero. */
        little(f + offsetof(struct canxl_frame, data), value);
        if (capacity < used) return OAIF_FRAME_REFUSED;
        memcpy(dst, f, used); return used;
    }
    if (profile == 3) {
        /* Assembled field by field into the fixed buffer; the wire byte order is
         * written explicitly, so no host-endianness or feature-macro assumption
         * enters the frame. */
        uint8_t f[ETH_ZLEN] = {0};
        const uint8_t destination[6] = {2, 0, 0, 0, 0, 1};
        const uint8_t source[6] = {2, 0, 0, 0, 0, 2};
        memcpy(f, destination, 6);
        memcpy(f + 6, source, 6);
        big16(f + offsetof(struct ethhdr, h_proto), 0x88b5);
        big(f + sizeof(struct ethhdr), value);
        if (capacity < sizeof(f)) return OAIF_FRAME_REFUSED;
        memcpy(dst, f, sizeof(f)); return sizeof(f);
    }
    return OAIF_FRAME_REFUSED;
}

/* Observed layout report for the Python-side assertion (NATC-03). The caller passes
 * an array of at least 7 size_t; the values are the measured sizes and offsets the
 * static asserts above pin, so a reader can see what the peer actually observed
 * rather than trusting the constants. */
void oaif_frame_layout(size_t out[7]) {
    out[0] = sizeof(struct canfd_frame);
    out[1] = offsetof(struct canfd_frame, data);
    out[2] = sizeof(struct canxl_frame);
    out[3] = offsetof(struct canxl_frame, len);
    out[4] = offsetof(struct canxl_frame, data);
    out[5] = sizeof(struct ethhdr);
    out[6] = (size_t)ETH_ZLEN;
}

/* Boundary-vector runner (NATC-05, PERF-08). Build and run against the pinned
 * kernel headers:
 *   cc -std=c17 -Wpedantic -Wall -Wextra -Werror -DOAIF_PEERS_BOUNDARY_SELFTEST \
 *      tests/peers/automotive_abi.c -o automotive-selftest
 * Every enforced bound is exercised as a bound: the exact frame size is accepted,
 * one byte below it is refused with the named refusal, the MAX_BYTES mirror is
 * accepted, one byte above it is refused, a null destination is refused, and an
 * unknown profile is refused. Exit status is 0 only when every vector holds. */
#ifdef OAIF_PEERS_BOUNDARY_SELFTEST
#include <stdio.h>
static uint8_t boundary_buf[OAIF_FRAME_MAX_CAPACITY + 1];
static int boundary_failures;
static void expect(size_t got, size_t want, const char *what) {
    if (got != want) {
        printf("FAIL %s: got %zu, want %zu\n", what, got, want);
        boundary_failures = 1;
    } else {
        printf("ok   %s\n", what);
    }
}
int main(void) {
    const unsigned profiles[] = {1, 2, 3};
    for (size_t k = 0; k < sizeof(profiles) / sizeof(profiles[0]); k++) {
        unsigned profile = profiles[k];
        char name[16];
        snprintf(name, sizeof(name), "profile%u", profile);
        size_t frame = oaif_frame(profile, 1, boundary_buf, OAIF_FRAME_MAX_CAPACITY);
        if (frame == OAIF_FRAME_REFUSED) {
            printf("FAIL %s: no frame at the MAX_BYTES mirror capacity\n", name);
            return 1;
        }
        expect(oaif_frame(profile, 1, boundary_buf, frame), frame, "exact frame size accepted");
        expect(oaif_frame(profile, 1, boundary_buf, frame - 1), OAIF_FRAME_REFUSED,
               "one byte below the frame refused");
        expect(oaif_frame(profile, 1, boundary_buf, OAIF_FRAME_MAX_CAPACITY), frame,
               "MAX_BYTES mirror capacity accepted");
        expect(oaif_frame(profile, 1, boundary_buf, OAIF_FRAME_MAX_CAPACITY + 1),
               OAIF_FRAME_REFUSED, "one byte above the MAX_BYTES mirror refused");
        expect(oaif_frame(profile, 1, NULL, OAIF_FRAME_MAX_CAPACITY), OAIF_FRAME_REFUSED,
               "null destination refused");
    }
    expect(oaif_frame(0, 1, boundary_buf, OAIF_FRAME_MAX_CAPACITY), OAIF_FRAME_REFUSED,
           "unknown profile 0 refused");
    expect(oaif_frame(4, 1, boundary_buf, OAIF_FRAME_MAX_CAPACITY), OAIF_FRAME_REFUSED,
           "unknown profile 4 refused");
    printf(boundary_failures ? "BOUNDARY: FAILURES\n" : "BOUNDARY: ALL-OK\n");
    return boundary_failures;
}
#endif