#include "sequence.h"
#include <assert.h>
int main(void) {
    const uint8_t a[]={0x81,0x42}, b[]={0x7e,0xbd};
    const unsigned expected[]={1,0,0,0,0,0,0,1,0,1,0,0,0,0,1,0};
    Sequence s; unsigned x,y;
    assert(!sequence_init(&s,a,b,0));
    assert(sequence_init(&s,a,b,2));
    for(unsigned i=0;i<48;++i) {
        sequence_next(&s,&x,&y);
        assert(x==expected[i%16]); assert(y==1u-x);
    }
    return 0;
}
