#include "app/mlr_vhf_converter.h"
#include "drivers/si473x/tuning.h"
#include <assert.h>
#include <stdio.h>

static void check(uint32_t rf, uint32_t expected_lo, uint32_t expected_image,
                  uint32_t expected_pll, uint8_t expected_divider,
                  mlr_vhf_segment_t segment) {
  mlr_vhf_plan_t plan;
  assert(mlr_vhf_make_plan(rf, &plan));
  assert(plan.rf_hz == rf);
  assert(plan.lo_hz == expected_lo);
  assert(plan.if_hz == 10700000UL);
  assert(plan.image_hz == expected_image);
  assert(plan.pll_hz == expected_pll);
  assert(plan.multisynth_divider == expected_divider);
  assert(plan.multisynth_integer_mode == (expected_divider == 6));
  assert(plan.segment == segment);
  assert(plan.lo_hz + plan.if_hz == plan.rf_hz);
  assert(plan.lo_hz * plan.multisynth_divider == plan.pll_hz);
  assert(plan.pll_hz >= 600000000UL && plan.pll_hz <= 900000000UL);
}

int main(void) {
  check(70000000UL, 59300000UL, 48600000UL, 711600000UL, 12, MLR_VHF_SEGMENT_70_80);
  check(75000000UL, 64300000UL, 53600000UL, 771600000UL, 12, MLR_VHF_SEGMENT_70_80);
  check(80000000UL, 69300000UL, 58600000UL, 831600000UL, 12, MLR_VHF_SEGMENT_70_80);
  check(144000000UL, 133300000UL, 122600000UL, 799800000UL, 6, MLR_VHF_SEGMENT_144_146);
  check(145000000UL, 134300000UL, 123600000UL, 805800000UL, 6, MLR_VHF_SEGMENT_144_146);
  check(146000000UL, 135300000UL, 124600000UL, 811800000UL, 6, MLR_VHF_SEGMENT_144_146);

  mlr_vhf_plan_t plan;
  assert(!mlr_vhf_make_plan(69999999UL, &plan));
  assert(!mlr_vhf_make_plan(80000001UL, &plan));
  assert(!mlr_vhf_make_plan(143999999UL, &plan));
  assert(!mlr_vhf_make_plan(146000001UL, &plan));
  assert(!mlr_vhf_make_plan(21400000UL, &plan));
  assert(!mlr_vhf_make_plan(145000000UL, NULL));
  assert(!mlr_vhf_nfm_available());

  /* The 10.7 MHz IF is inside the SI4732 AM/SSB tuning word range. */
  si473x_tune_word_t word;
  assert(si473x_encode_frequency(SI473X_USB, MLR_VHF_IF_HZ, &word));
  assert(word.carrier == 10700 && word.bfo == 0);
  assert(si473x_encode_frequency(SI473X_LSB, MLR_VHF_IF_HZ, &word));
  assert(word.carrier == 10700 && word.bfo == 0);

  puts("VHF plan: IF, image, Si5351 PLLA/MS0 and SI4732 SSB IF tuning passed");
  return 0;
}
