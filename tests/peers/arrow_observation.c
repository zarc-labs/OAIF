/* Original fixture using the public Arrow C data interface. No third-party
 * header is copied into OAIF. The consumer owns the release calls. */
#include <arrow/c/abi.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct storage { uint32_t value; const void *buffers[2]; };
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
