#include <K1921VG015.h>
#include <system_k1921vg015.h>
#include <mtimer.h>
#include <stdint.h>
#include "tilt.h"
#include "mpu9250.h"
/* Proposed pinout. External pull-ups to compatible logic supply required. */
#define SDA 4u
#define SCL 5u
#define DIO 3u
#define CLK 2u
#define MPU_ADDR 0x68u
#define ALPHA 0.1f
#define SAMPLE_US 10000u
volatile unsigned sensor_errors,display_errors;
volatile float angle_degrees;
static const uint8_t digits[]={0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f};
static void od(unsigned pin,unsigned release) {
    if(release) GPIOA->OUTENCLR=1u<<pin;
    else {GPIOA->DATAOUTCLR=1u<<pin;GPIOA->OUTENSET=1u<<pin;}
}
static unsigned input(unsigned pin) {return (GPIOA->DATA>>pin)&1u;}
static void pause_bus(void) {mtimer_usleep(5);}
static int scl_high(void) {
    od(SCL,1);
    uint64_t limit=mtimer_get_raw_time()+MTIMER_USEC_TO_CLOCKS(1000);
    while(!input(SCL)) if(mtimer_get_raw_time()>=limit) return 0;
    pause_bus(); return 1;
}
static int start(void) {
    od(SDA,1); pause_bus();
    if(!scl_high() || !input(SDA)) return 0;
    od(SDA,0);pause_bus();od(SCL,0);pause_bus();return 1;
}
static void stop(void) {
    od(SCL,0);od(SDA,0);pause_bus();
    (void)scl_high();od(SDA,1);pause_bus();
}
static int send(uint8_t v) {
    for(unsigned bit=0;bit<8;++bit) {
        od(SDA,(v&0x80)!=0);pause_bus();
        if(!scl_high()) return 0;
        od(SCL,0);pause_bus();v<<=1;
    }
    od(SDA,1);pause_bus();if(!scl_high()) return 0;
    int ok=!input(SDA);od(SCL,0);pause_bus();return ok;
}
static int receive(uint8_t *v,int last) {
    *v=0;od(SDA,1);
    for(unsigned i=0;i<8;++i) {
        pause_bus();if(!scl_high()) return 0;
        *v=(uint8_t)((*v<<1)|input(SDA));od(SCL,0);pause_bus();
    }
    od(SDA,last?1:0);pause_bus();if(!scl_high()) return 0;
    od(SCL,0);pause_bus();od(SDA,1);return 1;
}
static int reg_write(uint8_t reg,uint8_t value) {
    int ok=start() && send(MPU_ADDR<<1) && send(reg) && send(value);
    stop();return ok;
}
static int reg_read(uint8_t reg,uint8_t *buf,unsigned n) {
    int ok=start() && send(MPU_ADDR<<1) && send(reg) && start() && send((MPU_ADDR<<1)|1);
    for(unsigned i=0;ok && i<n;++i) ok=receive(buf+i,i==n-1);
    stop();return ok;
}
static const MpuBus sensor_bus={reg_read,reg_write,mtimer_sleep};
static int tm_frame(const uint8_t *data,unsigned n) {
    od(DIO,1);od(CLK,1);pause_bus();od(DIO,0);pause_bus();od(CLK,0);
    int ok=1;
    for(unsigned i=0;i<n;++i) {
        for(unsigned b=0;b<8;++b) {
            od(DIO,(data[i]>>b)&1);pause_bus();od(CLK,1);pause_bus();od(CLK,0);pause_bus();
        }
        od(DIO,1);pause_bus();od(CLK,1);pause_bus();
        if(input(DIO)) ok=0;
        od(CLK,0);pause_bus();
    }
    od(DIO,0);pause_bus();od(CLK,1);pause_bus();od(DIO,1);pause_bus();return ok;
}
static void display(float angle,int valid) {
    uint8_t cmd=0x40,buf[5]={0xc0,0x40,0x40,0x40,0x40};
    if(valid) {
        unsigned a=(unsigned)(angle+0.5f);
        if(a>180) a=180;
        /* Integer degrees, right aligned; avoids module-specific decimal dots. */
        buf[1]=0;buf[2]=a>=100?digits[a/100]:0;
        buf[3]=a>=10?digits[a/10%10]:0;buf[4]=digits[a%10];
    }
    int ok=tm_frame(&cmd,1);
    if(!tm_frame(buf,5)) ok=0;
    cmd=0x8a;if(!tm_frame(&cmd,1)) ok=0;
    if(!ok) ++display_errors;
}
int main(void) {
    SystemInit();SystemCoreClockUpdate();
    RCU->CGCFGAHB_bit.GPIOAEN=1;RCU->RSTDISAHB_bit.GPIOAEN=1;
    uint32_t mask=(1u<<SDA)|(1u<<SCL)|(1u<<DIO)|(1u<<CLK);
    GPIOA->ALTFUNCCLR=mask;GPIOA->OUTENCLR=mask;
    TiltFilter filter={0};unsigned count=0;int initialized=0;
    mtimer_sleep(100);
    for(;;) {
        if(!initialized) {
            initialized=mpu_init(&sensor_bus);filter.ready=0;
            if(!initialized) {++sensor_errors;display(0,0);mtimer_sleep(1000);continue;}
        }
        uint64_t deadline=mtimer_get_raw_time()+MTIMER_USEC_TO_CLOCKS(SAMPLE_US);
        float xyz[3],angle=0;
        if(!mpu_accel(&sensor_bus,xyz)) {
            ++sensor_errors;initialized=0;display(0,0);continue;
        }
        int valid=tilt_update(&filter,xyz[0],xyz[1],xyz[2],ALPHA,&angle);
        if(valid) angle_degrees=angle;
        if(!valid || ++count>=10) {display(angle,valid);count=0;}
        while(mtimer_get_raw_time()<deadline) {}
    }
}
