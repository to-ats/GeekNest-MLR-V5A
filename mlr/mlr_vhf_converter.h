#pragma once
#include <stdbool.h>
#include <stdint.h>

/* Receive-only planning helper for the existing V5A SA602/Si5351 -> 10.7 MHz IF path.
   It computes a low-side local oscillator; it does not switch the radio hardware. */
#define MLR_VHF_IF_HZ 10700000UL

typedef enum {
  MLR_VHF_SEGMENT_70_80 = 0,
  MLR_VHF_SEGMENT_144_146 = 1
} mlr_vhf_segment_t;

typedef struct {
  uint32_t rf_hz;
  uint32_t lo_hz;
  uint32_t if_hz;
  uint32_t image_hz;
  uint32_t pll_hz;
  uint8_t multisynth_divider;
  bool multisynth_integer_mode;
  mlr_vhf_segment_t segment;
} mlr_vhf_plan_t;

/* Valid receive-planning ranges: 70-80 MHz and 144-146 MHz.
   Low-side injection: LO = RF - 10.7 MHz, desired signal = LO + IF.
   The PLL/divider plan keeps Si5351 PLLA within 600-900 MHz:
   divide-by-12 for the lower LO range, divide-by-6 for the upper range. */
bool mlr_vhf_make_plan(uint32_t rf_hz, mlr_vhf_plan_t* plan);

/* NFM needs a dedicated IF discriminator or a separate IF/IQ capture path. */
bool mlr_vhf_nfm_available(void);
