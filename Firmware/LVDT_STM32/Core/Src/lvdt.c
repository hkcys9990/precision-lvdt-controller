/*
 * lvdt.c
 *
 *  Created on: Dec 6, 2026
 *      Author: kwong
 */

#include "lvdt.h"

void lvdt_Init(void)
{
	analogue_Init();
	timer_Init();
	timer_Start();

}
void lvdt_ProcessBlock(
    const uint16_t *adc1,
    const uint16_t *adc2,
    uint32_t count
)
{
    /* I/Q demodulation */

    /* Position calculation */

    /* Digital filtering */

    /* Output update */
}
