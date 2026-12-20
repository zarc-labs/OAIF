/* Original fixture using the public Arrow C data interface. No third-party
 * header is copied into OAIF. The consumer owns the release calls. */
#include <arrow/c/abi.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>


struct storage { uint32_t value; const void *buffers[2]; };

/* NATC-03: report the observed Arrow C data interface layout so the Python
 * consumer can assert it instead of hardcoding unverifiable offsets here.
 * out[0]=sizeof(ArrowSchema) out[1]=sizeof(ArrowArray)
 * out[2]=offsetof(format) out[3]=offsetof(release)
 * out[4]=offsetof(length) out[5]=offsetof(n_buffers) out[6]=offsetof(buffers)
 * out[7]=offsetof(array release) out[8]=offsetof(private_data)
 * out[9]=sizeof(struct storage) */
void oaif_arrow_layout(size_t out[10]) {
    out[0]=sizeof(struct ArrowSchema);
    out[1]=sizeof(struct ArrowArray);
    out[2]=offsetof(struct ArrowSchema,format);
    out[3]=offsetof(struct ArrowSchema,release);
    out[4]=offsetof(struct ArrowArray,length);
    out[5]=offsetof(struct ArrowArray,n_buffers);
    out[6]=offsetof(struct ArrowArray,buffers);
    out[7]=offsetof(struct ArrowArray,release);
    out[8]=offsetof(struct ArrowArray,private_data);
    out[9]=sizeof(struct storage);
}
static void release_schema(struct ArrowSchema *s) {
    if (!s || !s->release) return;
    s->release=NULL;
}
static void release_array(struct ArrowArray *a) {
    if (!a || !a->release) return;
    free(a->private_data);
    a->private_data=NULL; a->buffers=NULL; a->release=NULL;
}
int oaif_arrow_observation(uint32_t value, struct ArrowSchema *s,
                          struct ArrowArray *a) {
    if (!s || !a) return 1;
    struct storage *p=calloc(1,sizeof(*p));
    if (!p) return 2;
    memset(s,0,sizeof(*s));memset(a,0,sizeof(*a));
    p->value=value;p->buffers[0]=NULL;p->buffers[1]=&p->value;
    s->format="I";s->name="observation";s->release=release_schema;
    a->length=1;a->null_count=0;a->offset=0;a->n_buffers=2;
    a->buffers=p->buffers;a->private_data=p;a->release=release_array;
    return 0;
}
