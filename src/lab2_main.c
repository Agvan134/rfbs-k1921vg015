#include <K1921VG015.h>
#include <system_k1921vg015.h>
#include <mtimer.h>
#include "sequence.h"

/* Proposed external LEDs, active high. Pin assignment is not board-verified. */
#define LED1_PIN 0u
#define LED2_PIN 1u
#define PERIOD_US 250000u
static const uint8_t first[] = {0x81, 0x42, 0x24, 0x18};
static const uint8_t second[] = {0x7e, 0xbd, 0xdb, 0xe7};
_Static_assert(sizeof first == sizeof second, "Arrays must be equally long");
_Static_assert(LED1_PIN != LED2_PIN && LED1_PIN < 16 && LED2_PIN < 16, "Pins");
int main(void) {
    Sequence sequence;
    unsigned a,b;
    SystemInit(); SystemCoreClockUpdate();
    RCU->CGCFGAHB_bit.GPIOAEN=1;
    RCU->RSTDISAHB_bit.GPIOAEN=1;
    uint32_t mask=(1u<<LED1_PIN)|(1u<<LED2_PIN);
    GPIOA->ALTFUNCCLR=mask;
    GPIOA->DATAOUTCLR=mask;
    GPIOA->OUTENSET=mask;
    sequence_init(&sequence,first,second,sizeof first);
    uint64_t next=mtimer_get_raw_time();
    for (;;) {
        sequence_next(&sequence,&a,&b);
        /* Single register write updates both channels together. */
        GPIOA->DATAOUT=(GPIOA->DATAOUT & ~mask)|(a<<LED1_PIN)|(b<<LED2_PIN);
        next+=MTIMER_USEC_TO_CLOCKS(PERIOD_US);
        while (mtimer_get_raw_time()<next) {}
    }
}
