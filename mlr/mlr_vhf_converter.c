#include "mlr_vhf_converter.h"

bool mlr_vhf_make_plan(uint32_t rf_hz, mlr_vhf_plan_t* plan) {
  if (!plan || rf_hz <= 2UL * MLR_VHF_IF_HZ) return false;

  mlr_vhf_segment_t segment;
  uint8_t divider;
  if (rf_hz >= 70000000UL && rf_hz <= 80000000UL) {
    segment = MLR_VHF_SEGMENT_70_80;
    divider = 12;
  } else if (rf_hz >= 144000000UL && rf_hz <= 146000000UL) {
    segment = MLR_VHF_SEGMENT_144_146;
    divider = 6;
  } else {
    return false;
  }

  const uint32_t lo_hz = rf_hz - MLR_VHF_IF_HZ;
  const uint64_t pll_hz = (uint64_t)lo_hz * divider;
  if (pll_hz < 600000000ULL || pll_hz > 900000000ULL) return false;

  plan->rf_hz = rf_hz;
  plan->lo_hz = lo_hz;
  plan->if_hz = MLR_VHF_IF_HZ;
  plan->image_hz = rf_hz - 2UL * MLR_VHF_IF_HZ;
  plan->pll_hz = (uint32_t)pll_hz;
  plan->multisynth_divider = divider;
  plan->multisynth_integer_mode = divider == 6;
  plan->segment = segment;
  return true;
}

bool mlr_vhf_nfm_available(void) {
  return false;
}
