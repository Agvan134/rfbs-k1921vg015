#include "tilt.h"
#include "mpu9250.h"
#include "sequence.h"
int _fltused=0;
void *memset(void *p,int v,size_t n) {
    volatile unsigned char *s=p;while(n--) *s++=(unsigned char)v;return p;
}
static float (*host_sqrt)(float),(*host_acos)(float);
void set_math(float (*a)(float),float (*b)(float)) {host_sqrt=a;host_acos=b;}
float sqrtf(float x) {return host_sqrt(x);}
float acosf(float x) {return host_acos(x);}
int filter_update(TiltFilter *s,float x,float y,float z,float a,float *angle) {
    return tilt_update(s,x,y,z,a,angle);
}
int sensor_init(const MpuBus *b) {return mpu_init(b);}
int sensor_read(const MpuBus *b,float *xyz) {return mpu_accel(b,xyz);}
int decode_signed(unsigned hi,unsigned lo) {return mpu_signed16((uint8_t)hi,(uint8_t)lo);}
int sequence_begin(Sequence *s,const uint8_t *a,const uint8_t *b,size_t n) {
    return sequence_init(s,a,b,n);
}
void sequence_step(Sequence *s,unsigned *a,unsigned *b) {sequence_next(s,a,b);}
