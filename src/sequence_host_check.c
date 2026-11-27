#include "sequence.h"
void *memset(void *p,int v,size_t n) {
    volatile unsigned char *s=p;
    while(n--) *s++=(unsigned char)v;
    return p;
}
/* Freestanding Windows executable: zero exit code means all checks passed. */
int main(void) {
    const uint8_t a[]={0x81,0x42}, b[]={0x7e,0xbd};
    const unsigned expected[]={1,0,0,0,0,0,0,1,0,1,0,0,0,0,1,0};
    Sequence s;unsigned x,y;
    if(sequence_init(&s,a,b,0)) return 1;
    if(!sequence_init(&s,a,b,2)) return 2;
    for(unsigned i=0;i<48;++i) {
        sequence_next(&s,&x,&y);
        if(x!=expected[i%16] || y!=1u-x) return 3;
    }
    return 0;
}
