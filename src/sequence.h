#ifndef RFBS_SEQUENCE_H
#define RFBS_SEQUENCE_H
#include <stddef.h>
#include <stdint.h>
/* Both arrays have count bytes. One step emits their next MSB-first bits.
   After the last byte playback wraps. Caller supplies the timing and GPIO. */
typedef struct {
    const uint8_t *a, *b;
    size_t count, byte;
    unsigned bit;
} Sequence;
static inline int sequence_init(Sequence *s, const uint8_t *a,
                                const uint8_t *b, size_t count) {
    if (!s || !a || !b || !count) return 0;
    s->a=a; s->b=b; s->count=count; s->byte=0; s->bit=7;
    return 1;
}
static inline void sequence_next(Sequence *s, unsigned *a, unsigned *b) {
    *a=(s->a[s->byte] >> s->bit)&1u;
    *b=(s->b[s->byte] >> s->bit)&1u;
    if (s->bit) --s->bit;
    else { s->bit=7; if (++s->byte == s->count) s->byte=0; }
}
#endif
