#pragma once
#include <stdbool.h>
#include <stdint.h>

/* Receive-only planning helper for the existing V5A SA602/Si5351 -> 10.7 MHz IF path.
   It computes a low-side local oscillator; it does not program the radio hardware. */
#define MLR_VHF_IF_HZ 10700000UL

typedef enum {
  MLR_VHF_SEGMENT_70_80 = 0,
  MLR_VHF_SEGMENT_144_146 = 1
} mlr_vhf_segment_t;

typedef struct {
  uint32_t rf_hz;
  uint32_t lo_hz;
  uint32_t if_hz;
  mlr_vhf_segment_t segment;
} mlr_vhf_plan_t;

/* Valid receive-planning ranges: 70-80 MHz and 144-146 MHz.
   Low-side injection: LO = RF - 10.7 MHz, desired signal = LO + IF. */
bool mlr_vhf_make_plan(uint32_t rf_hz, mlr_vhf_plan_t* plan);

/* NFM is deliberately not reported as supported: the SI4732 AM/SSB audio
   output is already demodulated and cannot provide an FM discriminator input. */
bool mlr_vhf_nfm_available(void);
