#ifndef RFBS_MPU9250_H
#define RFBS_MPU9250_H
#include <stdint.h>
/* Register-level driver; transport functions return 1 on success, 0 on failure.
 * Source: InvenSense RM-MPU-9250A-00 rev 1.4, sections 4.4, 4.7, 4.8,
 * 4.22, 4.34, 4.35, 4.38. Register read is one contiguous I2C burst.
 */
typedef struct {
    int (*read)(uint8_t reg,uint8_t *data,unsigned count);
    int (*write)(uint8_t reg,uint8_t data);
    void (*sleep_ms)(uint32_t ms);
} MpuBus;
enum { MPU_WHO_AM_I=0x75, MPU_ACCEL_XOUT_H=0x3b };
static inline int mpu_init(const MpuBus *b) {
    uint8_t id;
    if(!b->read(MPU_WHO_AM_I,&id,1) || id!=0x71) return 0;
    if(!b->write(0x6b,0x80)) return 0;
    b->sleep_ms(100);
    if(!b->write(0x6b,0x01) || !b->write(0x6c,0x00)) return 0;
    b->sleep_ms(20);
    /* Explicitly enable gyro DLPF path required by SMPLRT_DIV. */
    return b->write(0x1b,0x00) && b->write(0x1c,0x00) &&
           b->write(0x1d,0x03) && b->write(0x1a,0x03) && b->write(0x19,9);
}
static inline int mpu_signed16(uint8_t hi,uint8_t lo) {
    unsigned v=((unsigned)hi<<8)|lo;
    return v>=32768u?(int)v-65536:(int)v;
}
static inline int mpu_accel(const MpuBus *b,float xyz[3]) {
    uint8_t raw[6];
    if(!b->read(MPU_ACCEL_XOUT_H,raw,6)) return 0;
    for(unsigned i=0;i<3;++i) xyz[i]=mpu_signed16(raw[2*i],raw[2*i+1])/16384.0f;
    return 1;
}
#endif
