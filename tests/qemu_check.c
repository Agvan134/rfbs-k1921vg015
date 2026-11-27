#include "sequence.h"
#include "tilt.h"
#include "mpu9250.h"
#define CHECK(x) do {if(!(x)) return __LINE__;}while(0)
static int near(float a,float b) {float d=a-b;return d<0.02f && d> -0.02f;}
static unsigned calls,fail,identity=0x71;
static int rd(uint8_t reg,uint8_t *data,unsigned n) {
    ++calls;if(calls==fail)return 0;
    if(reg==0x75 && n==1) {*data=(uint8_t)identity;return 1;}
    if(reg==0x3b && n==6) {
        const uint8_t raw[]={0x40,0,0xc0,0,0x20,0};
        for(unsigned i=0;i<6;++i) data[i]=raw[i];
        return 1;
    }
    return 0;
}
static int wr(uint8_t reg,uint8_t value) {(void)reg;(void)value;return ++calls!=fail;}
static void delay(uint32_t ms) {(void)ms;}
int main(void) {
    const float cases[][4]={{0,0,1,0},{.5f,0,.8660254f,30},{.70710678f,0,.70710678f,45},
        {.8660254f,0,.5f,60},{1,0,0,90},{.8660254f,0,-.5f,120},{0,0,-1,180}};
    for(unsigned i=0;i<7;++i) {
        TiltFilter s={0};float a=-1;
        CHECK(tilt_update(&s,cases[i][0],cases[i][1],cases[i][2],.1f,&a));
        CHECK(near(a,cases[i][3]));
    }
    TiltFilter s={0};float a=-123;
    CHECK(!tilt_update(&s,0,0,0,.1f,&a));CHECK(a==-123 && !s.ready);
    CHECK(!tilt_update(&s,0,0,1,0,&a));
    CHECK(!tilt_update(&s,NAN,0,1,.1f,&a));
    CHECK(!tilt_update(&s,INFINITY,0,1,.1f,&a));
    CHECK(tilt_update(&s,0,0,1,.1f,&a));
    CHECK(tilt_update(&s,1,0,0,.1f,&a));CHECK(near(a,6.3401917f));
    CHECK(tilt_update(&s,1,0,0,1,&a));CHECK(near(a,90));
    const uint8_t aa[]={0x81,0x42},bb[]={0x7e,0xbd};
    const unsigned expected[]={1,0,0,0,0,0,0,1,0,1,0,0,0,0,1,0};
    Sequence seq;unsigned x,y;
    CHECK(!sequence_init(&seq,aa,bb,0));CHECK(sequence_init(&seq,aa,bb,2));
    for(unsigned i=0;i<48;++i) {sequence_next(&seq,&x,&y);CHECK(x==expected[i%16] && y==1-x);}
    MpuBus bus={rd,wr,delay};CHECK(mpu_init(&bus));
    for(unsigned f=1;f<=9;++f) {calls=0;fail=f;CHECK(!mpu_init(&bus));CHECK(calls==f);}
    calls=0;fail=0;identity=0x68;CHECK(!mpu_init(&bus) && calls==1);
    float xyz[3];CHECK(mpu_accel(&bus,xyz));CHECK(xyz[0]==1 && xyz[1]== -1 && xyz[2]==.5f);
    CHECK(mpu_signed16(0x80,0)== -32768);CHECK(mpu_signed16(0xff,0xff)== -1);
    return 0;
}
