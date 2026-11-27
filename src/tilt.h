#ifndef RFBS_TILT_H
#define RFBS_TILT_H
#include <math.h>
typedef struct { float x,y,z; int ready; } TiltFilter;
/* Reference vertical is +Z of a calibrated sensor at rest. */
static inline int tilt_update(TiltFilter *s,float x,float y,float z,
                              float alpha,float *degrees) {
    if(!s || !degrees || !isfinite(x) || !isfinite(y) || !isfinite(z) ||
       !isfinite(alpha) || alpha<=0 || alpha>1) return 0;
    float n=sqrtf(x*x+y*y+z*z);
    if(!isfinite(n) || n<0.05f) return 0;
    if(!s->ready) {s->x=x;s->y=y;s->z=z;s->ready=1;}
    else {s->x+=alpha*(x-s->x);s->y+=alpha*(y-s->y);s->z+=alpha*(z-s->z);}
    n=sqrtf(s->x*s->x+s->y*s->y+s->z*s->z);
    if(!isfinite(n) || n<0.05f) return 0;
    float c=s->z/n;
    if(c>1) c=1;
    if(c< -1) c=-1;
    *degrees=acosf(c)*57.2957795131f;
    return 1;
}
#endif
