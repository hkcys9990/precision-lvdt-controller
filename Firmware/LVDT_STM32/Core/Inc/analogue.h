/*
 * analogue.h
 *
 *  Created on: Dec 4, 2026
 *      Author: kwong
 */

#ifndef INC_ANALOGUE_H_
#define INC_ANALOGUE_H_

#include "main.h"
#include "math.h"

#define ADC_SAMPLE_RATE     250000U
#define DAC_SAMPLE_RATE    1000000U
#define CARRIER_FREQ         10000U

#define ADC_POINTS  (ADC_SAMPLE_RATE / CARRIER_FREQ)
#define DAC_POINTS  (DAC_SAMPLE_RATE / CARRIER_FREQ)

#define ADC_BUFFER_LEN      (ADC_POINTS * 2U)
#define ADC3_BUFFER_LEN    2U

#define DAC_BUFFER_LEN      DAC_POINTS
#define DAC_MID_CODE        2048U
#define DAC_AMPLITUDE        100U

extern uint16_t adc1_buffer[ADC_BUFFER_LEN];
extern uint16_t adc2_buffer[ADC_BUFFER_LEN];
extern uint16_t adc3_buffer[ADC3_BUFFER_LEN];

extern uint16_t dac1_buffer[DAC_BUFFER_LEN];
extern volatile uint16_t dac2_value;

void analogue_Init(void);
void analogue_Callback(void);


#endif /* INC_ANALOGUE_H_ */
