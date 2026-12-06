#include "mlr_vhf_converter.h"

bool mlr_vhf_make_plan(uint32_t rf_hz, mlr_vhf_plan_t* plan) {
  if (!plan || rf_hz <= MLR_VHF_IF_HZ) return false;

  mlr_vhf_segment_t segment;
  if (rf_hz >= 70000000UL && rf_hz <= 80000000UL) {
    segment = MLR_VHF_SEGMENT_70_80;
  } else if (rf_hz >= 144000000UL && rf_hz <= 146000000UL) {
    segment = MLR_VHF_SEGMENT_144_146;
  } else {
    return false;
  }

  plan->rf_hz = rf_hz;
  plan->lo_hz = rf_hz - MLR_VHF_IF_HZ;
  plan->if_hz = MLR_VHF_IF_HZ;
  plan->segment = segment;
  return true;
}

bool mlr_vhf_nfm_available(void) {
  return false;
}
