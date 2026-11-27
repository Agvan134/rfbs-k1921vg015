#include <K1921VG015.h>
#include <system_k1921vg015.h>
#include <mtimer.h>
#include "sequence.h"
#include "tm_wave.h"
/* LED_PREVIEW=1: slow external LEDs, PA0/PA1. Default: TM1637 PA2/PA3. */
#ifndef LED_PREVIEW
#define LED_PREVIEW 0
#endif
#if LED_PREVIEW
#define CLK_PIN 0u
#define DIO_PIN 1u
#define PERIOD_US 250000u
#else
#define CLK_PIN 2u
#define DIO_PIN 3u
#define PERIOD_US 10u
#endif
volatile unsigned tm_ack_errors;
static void output(unsigned pin,unsigned value) {
    uint32_t mask=1u<<pin;
#if LED_PREVIEW
    if(value) GPIOA->DATAOUTSET=mask; else GPIOA->DATAOUTCLR=mask;
    GPIOA->OUTENSET=mask;
#else
    /* Never drive DIO high against the controller's ACK. External pull-ups. */
    if(value) GPIOA->OUTENCLR=mask;
    else { GPIOA->DATAOUTCLR=mask; GPIOA->OUTENSET=mask; }
#endif
}
int main(void) {
    SystemInit(); SystemCoreClockUpdate();
    RCU->CGCFGAHB_bit.GPIOAEN=1; RCU->RSTDISAHB_bit.GPIOAEN=1;
    GPIOA->ALTFUNCCLR=(1u<<CLK_PIN)|(1u<<DIO_PIN);
    output(CLK_PIN,1); output(DIO_PIN,1);
    for(;;) {
        Sequence s; unsigned c,d,ack=0;
        sequence_init(&s,tm_clk,tm_dio,sizeof tm_clk);
        for(unsigned i=0;i<sizeof tm_clk*8u;++i) {
            sequence_next(&s,&c,&d);
            output(CLK_PIN,c); output(DIO_PIN,d);
            mtimer_usleep(PERIOD_US);
#if !LED_PREVIEW
            if(ack<sizeof tm_ack/sizeof tm_ack[0] && i==tm_ack[ack]) {
                if(GPIOA->DATA & (1u<<DIO_PIN)) ++tm_ack_errors;
                ++ack;
            }
#else
            (void)ack;
#endif
        }
        mtimer_sleep(1000);
    }
}
