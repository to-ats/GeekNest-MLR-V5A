#include "app/mlr_vhf_converter.h"
#include <assert.h>
#include <stdio.h>

static void check(uint32_t rf, uint32_t expected_lo, mlr_vhf_segment_t segment) {
  mlr_vhf_plan_t plan;
  assert(mlr_vhf_make_plan(rf, &plan));
  assert(plan.rf_hz == rf);
  assert(plan.lo_hz == expected_lo);
  assert(plan.if_hz == 10700000UL);
  assert(plan.segment == segment);
  assert(plan.lo_hz + plan.if_hz == plan.rf_hz);
}

int main(void) {
  check(70000000UL, 59300000UL, MLR_VHF_SEGMENT_70_80);
  check(75000000UL, 64300000UL, MLR_VHF_SEGMENT_70_80);
  check(80000000UL, 69300000UL, MLR_VHF_SEGMENT_70_80);
  check(144000000UL, 133300000UL, MLR_VHF_SEGMENT_144_146);
  check(145000000UL, 134300000UL, MLR_VHF_SEGMENT_144_146);
  check(146000000UL, 135300000UL, MLR_VHF_SEGMENT_144_146);

  mlr_vhf_plan_t plan;
  assert(!mlr_vhf_make_plan(69999999UL, &plan));
  assert(!mlr_vhf_make_plan(80000001UL, &plan));
  assert(!mlr_vhf_make_plan(143999999UL, &plan));
  assert(!mlr_vhf_make_plan(146000001UL, &plan));
  assert(!mlr_vhf_make_plan(10700000UL, &plan));
  assert(!mlr_vhf_make_plan(145000000UL, NULL));
  assert(!mlr_vhf_nfm_available());

  puts("VHF 10.7 MHz conversion planning tests passed");
  return 0;
}
