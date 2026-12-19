/* Original offline frame fixture. Never opens a socket or addresses a vehicle. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <linux/can.h>
#include <linux/if_ether.h>
#include <arpa/inet.h>

static void little(uint8_t *p, uint32_t v) {
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(v>>(i*8));
}
static void big(uint8_t *p, uint32_t v) {
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(v>>((3-i)*8));
}
/* Profile 1: native Linux CAN FD user-space struct (not bus bitstream).
 * Profile 2: native Linux CAN XL header plus 64-byte synthetic data.
 * Profile 3: Ethernet local experimental header/data; no preamble/FCS.
 */
size_t oaif_frame(unsigned profile, uint32_t value, uint8_t *dst, size_t capacity) {
    if (profile==1) {
        struct canfd_frame f={0};
        f.can_id=0x100; f.len=12; f.flags=CANFD_FDF;
        little(f.data,value);
        if (capacity<sizeof(f)) return 0;
        memcpy(dst,&f,sizeof(f)); return sizeof(f);
    }
    if (profile==2) {
        struct canxl_frame f={0};
        f.prio=0x100; f.flags=CANXL_XLF; f.len=64;
        little(f.data,value);
        size_t used=offsetof(struct canxl_frame,data)+f.len;
        if (capacity<used) return 0;
        memcpy(dst,&f,used); return used;
    }
    if (profile==3) {
        uint8_t f[ETH_ZLEN]={0};
        struct ethhdr h={0};
        const uint8_t destination[6]={2,0,0,0,0,1};
        const uint8_t source[6]={2,0,0,0,0,2};
        memcpy(h.h_dest,destination,6);memcpy(h.h_source,source,6);
        h.h_proto=htons(0x88b5);
        memcpy(f,&h,sizeof(h));big(f+sizeof(h),value);
        if (capacity<sizeof(f)) return 0;
        memcpy(dst,f,sizeof(f));return sizeof(f);
    }
    return 0;
}
